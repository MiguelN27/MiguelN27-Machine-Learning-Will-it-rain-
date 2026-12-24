"""P1-S2 · Load the raw CSVs into a SQLite database with two related tables.

Run from the project folder:
    .venv/bin/python src/load_db.py

- Rebuilds data/weather.db from scratch every run (the CSVs in data/raw/ are the source).
- Table `cities`: one row per city (from data/cities.csv).
- Table `daily_weather`: one row per city per day, the 20 variables + the label
  `rain_tomorrow` (1 if the NEXT day in the SAME city had >= 1 mm of precipitation).
"""
import sqlite3

import numpy as np
import pandas as pd

from config import CITIES_CSV, DAILY_VARS, DB_PATH, RAIN_THRESHOLD_MM, RAW_DIR, city_slug

# sqlite3 understands Python int/float but not numpy's versions: teach it.
sqlite3.register_adapter(np.int64, int)
sqlite3.register_adapter(np.float64, float)

WEATHER_COLUMNS = ",\n    ".join(
    f"{var} {'INTEGER' if var == 'weather_code' else 'REAL'}" for var in DAILY_VARS
)

SCHEMA = f"""
CREATE TABLE cities (
    city_id      INTEGER PRIMARY KEY,
    name         TEXT NOT NULL UNIQUE,
    country      TEXT NOT NULL,
    latitude     REAL NOT NULL,
    longitude    REAL NOT NULL,
    climate_zone TEXT NOT NULL
);

CREATE TABLE daily_weather (
    city_id INTEGER NOT NULL REFERENCES cities(city_id),
    date    TEXT    NOT NULL,  -- the city's local date, YYYY-MM-DD
    {WEATHER_COLUMNS},
    rain_tomorrow INTEGER NOT NULL CHECK (rain_tomorrow IN (0, 1)),
    PRIMARY KEY (city_id, date)
);
"""


def add_label(city_days: pd.DataFrame) -> pd.DataFrame:
    """Add `rain_tomorrow` for ONE city's days and drop its last day (it has no tomorrow).

    Working one city at a time means a city's last day can never borrow
    the first day of the next city.
    """
    days = city_days.sort_values("date").copy()
    tomorrow_precip = days["precipitation_sum"].shift(-1)        # pull next day's value up one row
    days = days[tomorrow_precip.notna()].copy()                  # drop the last day (NaN tomorrow)
    days["rain_tomorrow"] = (tomorrow_precip[days.index] >= RAIN_THRESHOLD_MM).astype(int)
    return days


def main():
    DB_PATH.unlink(missing_ok=True)  # start fresh
    conn = sqlite3.connect(DB_PATH)
    conn.execute("PRAGMA foreign_keys = ON")
    conn.executescript(SCHEMA)

    # --- INSERT the cities ---
    cities = pd.read_csv(CITIES_CSV)
    conn.executemany(
        "INSERT INTO cities (city_id, name, country, latitude, longitude, climate_zone) "
        "VALUES (?, ?, ?, ?, ?, ?)",
        cities[["city_id", "name", "country", "latitude", "longitude", "climate_zone"]]
        .itertuples(index=False, name=None),
    )

    # --- INSERT each city's days, with the label ---
    insert_cols = ["city_id", "date", *DAILY_VARS, "rain_tomorrow"]
    insert_sql = (
        f"INSERT INTO daily_weather ({', '.join(insert_cols)}) "
        f"VALUES ({', '.join('?' * len(insert_cols))})"
    )
    loaded, missing = 0, []
    for city in cities.itertuples():
        csv_path = RAW_DIR / f"{city_slug(city.name)}.csv"
        if not csv_path.exists():
            missing.append(city.name)
            continue
        days = add_label(pd.read_csv(csv_path))
        days.insert(0, "city_id", city.city_id)
        conn.executemany(insert_sql, days[insert_cols].itertuples(index=False, name=None))
        loaded += 1
    conn.commit()

    print(f"Loaded {loaded} of {len(cities)} cities into {DB_PATH.name}")
    if missing:
        print(f"No CSV yet for: {', '.join(missing)} (run fetch_data.py, then this script again)")

    # --- Integrity checks ---
    fk_problems = conn.execute("PRAGMA foreign_key_check").fetchall()
    print(f"Foreign key check: {'OK' if not fk_problems else fk_problems}")

    # --- Example query 1: a plain SELECT ---
    print("\nQuery 1 (SELECT): days per city")
    print(pd.read_sql(
        """
        SELECT city_id, COUNT(*) AS days, MIN(date) AS first_day, MAX(date) AS last_day
        FROM daily_weather
        GROUP BY city_id
        ORDER BY city_id
        """, conn).to_string(index=False))

    # --- Example query 2: a JOIN ---
    print("\nQuery 2 (JOIN): how often it rains, per climate zone")
    print(pd.read_sql(
        """
        SELECT c.climate_zone,
               COUNT(DISTINCT c.city_id)                         AS cities,
               COUNT(*)                                          AS days,
               ROUND(100.0 * AVG(d.precipitation_sum >= ?), 1)  AS rainy_day_pct,
               ROUND(100.0 * AVG(d.rain_tomorrow), 1)            AS rain_tomorrow_pct
        FROM daily_weather AS d
        JOIN cities AS c ON c.city_id = d.city_id
        GROUP BY c.climate_zone
        ORDER BY rainy_day_pct DESC
        """, conn, params=(RAIN_THRESHOLD_MM,)).to_string(index=False))  # ? is filled safely by sqlite

    total = conn.execute("SELECT COUNT(*) FROM daily_weather").fetchone()[0]
    print(f"\nTotal labelled rows: {total:,}")
    conn.close()


if __name__ == "__main__":
    main()
