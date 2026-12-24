"""Weathery features: the ONE place that turns daily weather rows into model inputs.

The notebooks (training) and the app (live prediction) both call `build_features`,
so the model always sees columns built in exactly the same way.

The golden rule (no leakage): a feature for day D may only use day D or earlier.
Every "yesterday" value is looked up inside the same city, never across cities.
"""
import numpy as np
import pandas as pd

LABEL = "rain_tomorrow"
TRAIN_END_YEAR = 2022  # train = 2015-2022, test = 2023-2024 (PLAN decision D4)

# 17 of the 20 API variables go in as they are.
# Left out: weather_code (it's a category, see below), wind direction (replaced by
# sine/cosine) and rain_sum (a copy of precipitation_sum on 97% of days, see 01_stats).
RAW_NUMERIC = [
    "temperature_2m_max", "temperature_2m_min", "temperature_2m_mean",
    "apparent_temperature_mean",
    "daylight_duration", "sunshine_duration",
    "precipitation_sum", "snowfall_sum", "precipitation_hours",
    "wind_speed_10m_max", "wind_gusts_10m_max",
    "shortwave_radiation_sum", "et0_fao_evapotranspiration",
    "relative_humidity_2m_mean", "dew_point_2m_mean",
    "pressure_msl_mean", "cloud_cover_mean",
]

# 6 numbers we build ourselves, all from today and earlier days of the same city.
DERIVED_NUMERIC = [
    "precip_yesterday",   # yesterday's precipitation (mm)
    "rain_3day_total",    # today + the 2 days before (mm)
    "temp_change",        # today's mean temperature minus yesterday's (°C)
    "pressure_change",    # today's pressure minus yesterday's (hPa); falling often means storms
    "wind_dir_sin",       # wind direction as a point on a circle, so 359° and 1° end up close
    "wind_dir_cos",
]

NUMERIC_FEATURES = RAW_NUMERIC + DERIVED_NUMERIC                              # 23
CATEGORICAL_FEATURES = ["city", "climate_zone", "season", "month", "weather_code"]  # 5
FEATURES = NUMERIC_FEATURES + CATEGORICAL_FEATURES                            # 28

# Days of history each row needs: rain_3day_total looks 2 days back.
HISTORY_DAYS = 2

_NORTH_SEASON = {12: "winter", 1: "winter", 2: "winter",
                 3: "spring", 4: "spring", 5: "spring",
                 6: "summer", 7: "summer", 8: "summer",
                 9: "autumn", 10: "autumn", 11: "autumn"}
_OPPOSITE = {"winter": "summer", "summer": "winter", "spring": "autumn", "autumn": "spring"}


def season(month: pd.Series, latitude: pd.Series) -> pd.Series:
    """Meteorological season. South of the equator it's flipped: July is winter in Sydney."""
    north = month.map(_NORTH_SEASON)
    return north.where(latitude >= 0, north.map(_OPPOSITE))


def build_features(daily: pd.DataFrame) -> pd.DataFrame:
    """Add the derived features to daily weather rows.

    `daily` needs: city, climate_zone, latitude, date and the 20 API variables.
    A `rain_tomorrow` column is optional (training has it, the live app doesn't).
    The days of each city must be consecutive (no gaps), because "yesterday" means the row above.

    Returns a copy sorted by city and date, without each city's first 2 days
    (they have no history for the lags). Pick the model inputs with `df[FEATURES]`.
    """
    df = daily.copy()
    df["date"] = pd.to_datetime(df["date"])
    df = df.sort_values(["city", "date"]).reset_index(drop=True)
    by_city = df.groupby("city", sort=False)

    gaps = by_city["date"].diff().dropna().dt.days
    if (gaps != 1).any():
        raise ValueError("Each city's days must be consecutive: a 'yesterday' value would be wrong.")

    # Calendar
    df["month"] = df["date"].dt.month
    df["season"] = season(df["month"], df["latitude"])

    # History, always inside the same city: shift(1) = yesterday, rolling(3) = today + 2 days before
    df["precip_yesterday"] = by_city["precipitation_sum"].shift(1)
    df["rain_3day_total"] = by_city["precipitation_sum"].transform(lambda s: s.rolling(3).sum())
    df["temp_change"] = by_city["temperature_2m_mean"].diff()
    df["pressure_change"] = by_city["pressure_msl_mean"].diff()

    # Wind direction is a circle: 0° and 360° are both north
    radians = np.deg2rad(df["wind_direction_10m_dominant"])
    df["wind_dir_sin"] = np.sin(radians)
    df["wind_dir_cos"] = np.cos(radians)

    # Categories as text, so training and the app match exactly (the API can send 63 or 63.0)
    df["month"] = df["month"].astype(str)
    df["weather_code"] = df["weather_code"].astype("Int64").astype(str)

    # Drop each city's first days: they have no full history
    has_history = by_city.cumcount() >= HISTORY_DAYS
    return df[has_history].reset_index(drop=True)


def time_split(df: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Split by date, never at random: the model learns from the past and is tested on the future."""
    is_train = df["date"].dt.year <= TRAIN_END_YEAR
    return df[is_train].copy(), df[~is_train].copy()
