"""P1-S1 · Download 10 years of daily weather for every city in data/cities.csv.

Run from the project folder:
    .venv/bin/python -u src/fetch_data.py

- Saves one CSV per city in data/raw/ (columns: date + the 20 daily variables).
- Safe to re-run: cities that already have a complete CSV are skipped.
- Polite to the free API: Open-Meteo counts one city x 10 years x 20 variables as
  ~522 calls, and allows 600 a minute, 5,000 an hour and 10,000 a day. So the script
  waits 7 minutes between cities (at most 9 cities in any hour).
"""
import sys
import time

import pandas as pd
import requests

from config import ARCHIVE_URL, CITIES_CSV, DAILY_VARS, END_DATE, RAW_DIR, START_DATE, city_slug

EXPECTED_DATES = pd.date_range(START_DATE, END_DATE, freq="D")  # 3,653 days (3 leap years)

PAUSE_BETWEEN_CITIES = 420  # seconds: 9 cities x 522 calls = 4,698 < 5,000 per hour
RETRY_WAIT = 600            # seconds to wait after "too many requests" (429)
MAX_TRIES = 6


class DailyLimitReached(Exception):
    """The API's daily quota is used up: stop and try again tomorrow."""


def api_reason(response):
    """Open-Meteo explains errors in a 'reason' field; fall back to the raw text."""
    try:
        return response.json().get("reason", "")
    except ValueError:
        return response.text[:200]


def structure_problems(df):
    """Return a list of problems with the table's shape (empty list = all good)."""
    problems = []
    missing_cols = [c for c in ["date", *DAILY_VARS] if c not in df.columns]
    if missing_cols:
        problems.append(f"missing columns: {missing_cols}")
    if len(df) != len(EXPECTED_DATES):
        problems.append(f"{len(df)} rows, expected {len(EXPECTED_DATES)}")
    elif not (pd.to_datetime(df["date"]).values == EXPECTED_DATES.values).all():
        problems.append("dates are not one continuous run from start to end")
    return problems


def is_complete(path):
    """True if this city's CSV exists and has the right shape."""
    if not path.exists():
        return False
    return not structure_problems(pd.read_csv(path))


def fetch_city(city):
    """Ask the archive API for one city's 10 years. Returns a DataFrame."""
    params = {
        "latitude": city.latitude,
        "longitude": city.longitude,
        "start_date": START_DATE,
        "end_date": END_DATE,
        "daily": ",".join(DAILY_VARS),
        "timezone": "auto",
    }
    for attempt in range(1, MAX_TRIES + 1):
        try:
            response = requests.get(ARCHIVE_URL, params=params, timeout=120)
        except requests.RequestException as error:
            print(f"  network problem ({error}); retrying in 60 s", flush=True)
            time.sleep(60)
            continue

        if response.status_code == 200:
            data = response.json()
            return pd.DataFrame(data["daily"]).rename(columns={"time": "date"})

        reason = api_reason(response)
        if response.status_code == 429:  # too many requests
            if "daily" in reason.lower():
                raise DailyLimitReached(reason)
            print(f"  429 too many requests: {reason!r}. "
                  f"Waiting {RETRY_WAIT // 60} min (try {attempt}/{MAX_TRIES})", flush=True)
            time.sleep(RETRY_WAIT)
        elif response.status_code >= 500:  # their problem: wait and retry
            print(f"  server error {response.status_code}; retrying in 60 s", flush=True)
            time.sleep(60)
        else:  # 400 etc.: our request is wrong, retrying won't help
            raise RuntimeError(f"API error {response.status_code}: {reason}")
    raise RuntimeError(f"Gave up on {city.name} after {MAX_TRIES} tries")


def main():
    cities = pd.read_csv(CITIES_CSV)
    RAW_DIR.mkdir(parents=True, exist_ok=True)

    todo = [c for c in cities.itertuples() if not is_complete(RAW_DIR / f"{city_slug(c.name)}.csv")]
    print(f"{len(cities)} cities · {len(cities) - len(todo)} already downloaded · {len(todo)} to go", flush=True)
    if todo:
        minutes = (len(todo) - 1) * PAUSE_BETWEEN_CITIES / 60
        print(f"Estimated time: about {minutes:.0f} minutes\n", flush=True)

    for i, city in enumerate(todo):
        if i > 0:
            time.sleep(PAUSE_BETWEEN_CITIES)
        path = RAW_DIR / f"{city_slug(city.name)}.csv"
        print(f"[{i + 1}/{len(todo)}] {city.name} ({city.latitude}, {city.longitude}) ...", flush=True)

        try:
            df = fetch_city(city)
        except DailyLimitReached as error:
            print(f"\nDaily API limit reached ({error}). Run the script again tomorrow: "
                  f"finished cities are kept and skipped.", flush=True)
            sys.exit(1)

        problems = structure_problems(df)
        if problems:
            raise RuntimeError(f"{city.name}: {problems}. Not saved.")

        df.to_csv(path, index=False)
        nulls = int(df[DAILY_VARS].isna().sum().sum())
        rainy = (df["precipitation_sum"] >= 1).mean()
        print(f"  saved {path.name}: {len(df):,} days · {nulls} missing values · rainy days {rainy:.0%}", flush=True)

    files = sorted(RAW_DIR.glob("*.csv"))
    total = sum(len(pd.read_csv(f)) for f in files)
    print(f"\nDone: {len(files)} city files in data/raw/, {total:,} rows in total.", flush=True)


if __name__ == "__main__":
    main()
