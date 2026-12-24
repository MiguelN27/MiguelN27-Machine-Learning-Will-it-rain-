"""Weathery's "why" (P2-S2): what moved today's chance, compared with a normal day.

How it works, in plain words:
1. The usual weather for every city and month (the median day of the training years, 2015-2022)
   is saved in models/typical.csv. Rebuild it with `python src/explain.py` after retraining.
2. For a prediction, the model is asked again with one group of signals (all the rain numbers,
   say) set to their usual values. How much the chance changes is how much that group moved it.
3. With every group set to usual at once, the model gives the chance on a normal day for that
   city and month. The city and the calendar always stay as they are.

The groups are tested one at a time, so their effects don't add up exactly to the whole move;
the app only names the biggest ones. It is all one batched call to the model (about 20 ms).
"""
import math
from dataclasses import dataclass

import numpy as np
import pandas as pd

from features import FEATURES, NUMERIC_FEATURES

# Signals that belong together are swapped together (e.g. humidity and dew point say the same thing).
# Not swapped: city, climate_zone, season, month and daylight_duration (the place and the calendar).
GROUPS = {
    "Rain so far": ["precipitation_sum", "precipitation_hours", "rain_3day_total", "precip_yesterday",
                    "snowfall_sum", "weather_code"],
    "Clouds and sun": ["cloud_cover_mean", "sunshine_duration", "shortwave_radiation_sum",
                       "et0_fao_evapotranspiration"],
    "Air pressure": ["pressure_msl_mean", "pressure_change"],
    "Humidity": ["relative_humidity_2m_mean", "dew_point_2m_mean"],
    "Wind": ["wind_speed_10m_max", "wind_gusts_10m_max", "wind_dir_sin", "wind_dir_cos"],
    "Temperature": ["temperature_2m_max", "temperature_2m_min", "temperature_2m_mean",
                    "apparent_temperature_mean", "temp_change"],
}
TYPICAL_COLUMNS = [f for cols in GROUPS.values() for f in cols]
GROUP_OF = {f: g for g, cols in GROUPS.items() for f in cols}

CLOSE_TO_NORMAL = 5  # points: nearer than this to a normal day, today counts as "about normal"
MIN_EFFECT = 4       # points: a group must move the chance at least this much to be named
MAX_REASONS = 2      # name at most this many groups

NBSP = "\u00a0"  # keeps a number and its unit on one line ("14.9 mm" never splits)
COMPASS = ["north", "north-east", "east", "south-east", "south", "south-west", "west", "north-west"]


# ---------- The usual weather ----------

def typical_values(train: pd.DataFrame) -> pd.DataFrame:
    """One row per city and month: the median of every swapped signal over the training days.

    Wind direction is averaged as a point on the circle and scaled back to length 1, so it stays a
    real direction. The weather code (a category) takes its most common value.
    """
    keys = ["city", "month"]
    numeric = [f for f in TYPICAL_COLUMNS if f in NUMERIC_FEATURES and not f.startswith("wind_dir")]
    typical = train.groupby(keys)[numeric].median()
    wind = train.groupby(keys)[["wind_dir_sin", "wind_dir_cos"]].mean()
    wind = wind.div(np.hypot(wind["wind_dir_sin"], wind["wind_dir_cos"]), axis=0)
    code = train.groupby(keys)["weather_code"].agg(lambda s: s.mode().iloc[0])
    return typical.join(wind).join(code)[TYPICAL_COLUMNS]


def load_typical(path) -> pd.DataFrame:
    """Read models/typical.csv back with the same text categories the model was trained on."""
    typical = pd.read_csv(path, dtype={"city": str, "month": str, "weather_code": str})
    return typical.set_index(["city", "month"])


# ---------- Explaining one prediction ----------

@dataclass
class Why:
    chance: float     # today's chance of rain tomorrow, 0-1
    normal: float     # the chance on a normal day for this city and month, 0-1
    effects: dict     # group -> how many points it moved the chance (+ up, - down)
    today: pd.Series  # today's values
    usual: pd.Series  # the usual values for this city and month

    @property
    def move(self) -> float:
        """Points between today and a normal day."""
        return (self.chance - self.normal) * 100

    @property
    def reasons(self) -> list[str]:
        """The groups that moved the chance most, in the same direction as the whole move.

        A group is only named if one of its values visibly differs from usual, so the page never
        gives "rain so far (none, usually none)" as a reason.
        """
        if abs(self.move) < CLOSE_TO_NORMAL:
            return []
        same_way = [g for g, e in self.effects.items() if e * self.move > 0 and abs(e) >= MIN_EFFECT
                    and headline(g, self.today, self.usual) is not None]
        return sorted(same_way, key=lambda g: -abs(self.effects[g]))[:MAX_REASONS]


def explain(model, day: pd.Series, typical: pd.DataFrame) -> Why:
    """Compare `day` (one row from build_features) with a normal day for its city and month.

    Raises KeyError if typical.csv has no row for that city and month.
    """
    usual = typical.loc[(day["city"], day["month"])]
    today = day[FEATURES]
    rows, normal = [today], today.copy()
    for cols in GROUPS.values():
        swapped = today.copy()
        swapped[cols] = usual[cols].to_numpy()
        rows.append(swapped)
        normal[cols] = usual[cols].to_numpy()
    rows.append(normal)

    X = pd.DataFrame(rows)[FEATURES]
    X[NUMERIC_FEATURES] = X[NUMERIC_FEATURES].astype(float)
    p = model.predict_proba(X)[:, 1]
    effects = {g: float(p[0] - p[i + 1]) * 100 for i, g in enumerate(GROUPS)}
    return Why(chance=float(p[0]), normal=float(p[-1]), effects=effects, today=day, usual=usual)


# ---------- Words for the signals ----------

@dataclass(frozen=True)
class Signal:
    name: str  # "{day}" becomes "today" or "yesterday"
    why: str   # why it matters for rain, in one plain sentence


SIGNALS = {
    "cloud_cover_mean": Signal("Cloud cover", "Rain falls from clouds: the more of the sky is covered "
                               "today, the likelier rain is tomorrow."),
    "precipitation_sum": Signal("Rain {day}", "Rainy and dry spells last several days, so rain today "
                                "is a strong hint for tomorrow."),
    "pressure_msl_mean": Signal("Air pressure", "Low pressure comes with fronts and storms; high "
                                "pressure usually means settled, dry weather."),
    "precipitation_hours": Signal("Hours of rain {day}", "Many hours of rain usually mean a large "
                                  "weather system, which can last into tomorrow."),
    "wind_dir_cos": Signal("Wind direction", "Wind from the sea brings moist air, so which direction "
                           "brings rain depends on the city."),
    "wind_dir_sin": Signal("Wind direction", "Wind from the sea brings moist air, so which direction "
                           "brings rain depends on the city."),
    "rain_3day_total": Signal("Rain in the last 3 days", "Shows whether the city is in a wet spell "
                              "or a dry one."),
    "pressure_change": Signal("Pressure change", "Falling pressure often means a storm is on its way; "
                              "rising pressure means it's clearing."),
    "relative_humidity_2m_mean": Signal("Humidity", "Moist air is closer to forming clouds and rain."),
    "dew_point_2m_mean": Signal("Dew point", "The higher the dew point, the more water the air carries."),
    "sunshine_duration": Signal("Sunshine", "Hours of sun are the other side of cloud cover."),
    "precip_yesterday": Signal("Rain the day before", "One more day of the wet or dry spell."),
    "wind_speed_10m_max": Signal("Wind speed", "Strong wind often comes with a passing front."),
    "temperature_2m_max": Signal("Max temperature", "Warm air can hold more water, which can feed "
                                 "showers."),
}


def millimetres(v: float) -> str:
    return "none" if v < 0.05 else f"{v:.1f}{NBSP}mm"


def wind_from(sin: float, cos: float) -> str:
    degrees = math.degrees(math.atan2(sin, cos)) % 360
    return "from the " + COMPASS[round(degrees / 45) % 8]


def pressure_change(v: float) -> str:
    hpa = round(v)  # decide on the rounded number, so it never says "falling 0 hPa"
    if hpa < 0:
        return f"falling {-hpa}{NBSP}hPa"
    if hpa > 0:
        return f"rising {hpa}{NBSP}hPa"
    return "steady"


def show(feature: str, values: pd.Series) -> str:
    """One signal's value as people read it: '94%', '8.4 mm', 'from the south-west'..."""
    v = values[feature]
    if feature in ("wind_dir_sin", "wind_dir_cos"):
        return wind_from(float(values["wind_dir_sin"]), float(values["wind_dir_cos"]))
    if feature in ("precipitation_sum", "rain_3day_total", "precip_yesterday"):
        return millimetres(float(v))
    if feature == "pressure_change":
        return pressure_change(float(v))
    if feature in ("cloud_cover_mean", "relative_humidity_2m_mean"):
        return f"{v:.0f}%"
    if feature == "pressure_msl_mean":
        return f"{v:.0f}{NBSP}hPa"
    if feature == "precipitation_hours":
        return f"{v:.0f}{NBSP}h"
    if feature == "sunshine_duration":
        return f"{v / 3600:.0f}{NBSP}h"
    if feature == "wind_speed_10m_max":
        return f"{v:.0f}{NBSP}km/h"
    return f"{v:.0f}{NBSP}°C"  # dew point and temperatures


def differs(feature: str, today: pd.Series, usual: pd.Series) -> bool:
    """True if today's value reads differently from the usual one (as printed on the page)."""
    return show(feature, today) != show(feature, usual)


# How each group is named in the "Why" sentence: the first of its values that differs from usual.
HEADLINES = {
    "Rain so far": [("rain so far", "precipitation_sum"), ("rain over the last 3 days", "rain_3day_total"),
                    ("hours of rain", "precipitation_hours")],
    "Clouds and sun": [("clouds", "cloud_cover_mean"), ("sunshine", "sunshine_duration")],
    "Air pressure": [("air pressure", "pressure_msl_mean"), ("air pressure", "pressure_change")],
    "Humidity": [("humidity", "relative_humidity_2m_mean"), ("dew point", "dew_point_2m_mean")],
    "Wind": [("wind", "wind")],
    "Temperature": [("top temperature", "temperature_2m_max")],
}


def _headline_value(feature: str, values: pd.Series) -> str:
    if feature == "wind":
        return f"{show('wind_dir_sin', values)} at {values['wind_speed_10m_max']:.0f}{NBSP}km/h"
    return show(feature, values)


def headline(group: str, today: pd.Series, usual: pd.Series) -> str | None:
    """e.g. 'rain so far (8.4 mm, usually none)'; None if none of the group's values differ."""
    for label, feature in HEADLINES[group]:
        t, u = _headline_value(feature, today), _headline_value(feature, usual)
        if t != u:
            if feature == "cloud_cover_mean":
                t += " of the sky"
            return f"{label} ({t}, usually {u})"
    return None


def why_sentence(why: Why, day: pd.Series, city: str, day_word: str) -> str:
    """The closing sentence of the panel, in plain words (no HTML; the app escapes it).

    Past tense ("pushed it up") reads right for one reason or two, and matches the row tags.
    """
    today, normal = round(why.chance * 100), round(why.normal * 100)
    month = day["date"].strftime("%B")
    when = day_word.capitalize()
    opening = f"On a normal {month} day in {city}, Weathery would say {normal}%."
    if abs(why.move) < CLOSE_TO_NORMAL:
        return f"{opening} {when}'s weather is close to that, so it says {today}%."
    verb = "pushed it up" if why.move > 0 else "pulled it down"
    reasons = why.reasons
    if not reasons:
        return f"{opening} {when}'s weather as a whole {verb} to {today}%."
    parts = " and ".join(headline(g, why.today, why.usual) for g in reasons)
    return f"{opening} {when}'s {parts} {verb} to {today}%."


# ---------- Rebuild models/typical.csv ----------

if __name__ == "__main__":
    import sqlite3

    from config import DB_PATH, MODELS_DIR
    from features import build_features, time_split

    query = """
        SELECT c.name AS city, c.climate_zone, c.latitude, d.*
        FROM daily_weather AS d JOIN cities AS c ON c.city_id = d.city_id
    """
    with sqlite3.connect(DB_PATH) as conn:
        daily = pd.read_sql(query, conn, parse_dates=["date"])
    train, _ = time_split(build_features(daily))
    typical = typical_values(train)
    out = MODELS_DIR / "typical.csv"
    typical.round(4).to_csv(out)
    print(f"Saved the usual weather for {len(typical)} city-months "
          f"({typical.index.get_level_values('city').nunique()} cities x 12 months) to {out.name}")
