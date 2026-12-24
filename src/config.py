"""Shared settings for Weathery: file paths, API addresses and the 20 daily variables.

Every script, notebook and the app import from here, so training and the live app
always ask the API for exactly the same columns.
"""
import unicodedata
from pathlib import Path

# --- Paths (built from this file's location, so they work from any folder) ---
ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "data"
RAW_DIR = DATA_DIR / "raw"
CITIES_CSV = DATA_DIR / "cities.csv"
DB_PATH = DATA_DIR / "weather.db"
MODELS_DIR = ROOT / "models"

# --- Open-Meteo ---
ARCHIVE_URL = "https://archive-api.open-meteo.com/v1/archive"  # history (training data)
FORECAST_URL = "https://api.open-meteo.com/v1/forecast"        # live (the app)

START_DATE = "2015-01-01"
END_DATE = "2024-12-31"

# The 20 daily variables (PLAN decision D11). Same names and units in both APIs.
DAILY_VARS = [
    "weather_code",
    "temperature_2m_max", "temperature_2m_min", "temperature_2m_mean",
    "apparent_temperature_mean",
    "daylight_duration", "sunshine_duration",
    "precipitation_sum", "rain_sum", "snowfall_sum", "precipitation_hours",
    "wind_speed_10m_max", "wind_gusts_10m_max", "wind_direction_10m_dominant",
    "shortwave_radiation_sum", "et0_fao_evapotranspiration",
    "relative_humidity_2m_mean", "dew_point_2m_mean",
    "pressure_msl_mean", "cloud_cover_mean",
]

# A day is "rainy" from this much precipitation (mm).
RAIN_THRESHOLD_MM = 1.0


def city_slug(name: str) -> str:
    """'Bogotá' -> 'bogota', 'Buenos Aires' -> 'buenos_aires' (safe file names)."""
    ascii_name = unicodedata.normalize("NFKD", name).encode("ascii", "ignore").decode()
    return ascii_name.lower().replace(" ", "_")
