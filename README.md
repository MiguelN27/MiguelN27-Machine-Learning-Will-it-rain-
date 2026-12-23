# Weathery: will it rain tomorrow?

Pick a city and Weathery tells you the chance that it rains tomorrow. The prediction comes from a machine learning model trained on 10 years of daily weather history.

> **Status:** in progress (4Geeks Academy ML final project). Live app and full write-up coming soon.

## How it works (short version)
1. Daily weather for 20 cities (2015–2024) is downloaded from the Open-Meteo API.
2. The data goes into a SQLite database.
3. Notebooks explore the data and train a classifier: "rain tomorrow" means ≥ 1 mm of precipitation.
4. A Streamlit app fetches today's weather for your city and shows tomorrow's chance of rain.

## Run it locally
Requires Python 3.12.

```bash
python3.12 -m venv .venv
source .venv/bin/activate
pip install -r requirements-dev.txt
```

- `requirements.txt` lists what the live app needs.
- `requirements-dev.txt` adds the notebook and chart tools.

## Project folders
| Folder | What's inside |
|---|---|
| `contexts/` | Plan, app context, design and web notes (the project's "brain") |
| `notebooks/` | API check, statistics, EDA and model notebooks |
| `src/` | Data scripts, shared feature code and the Streamlit app |
| `data/` | Raw CSVs and the SQLite database (not committed; rebuilt by the scripts) |
| `models/` | The saved model |

## Credits
Weather data by [Open-Meteo.com](https://open-meteo.com/) (CC BY 4.0).
This is a learning project, not an official forecast.
