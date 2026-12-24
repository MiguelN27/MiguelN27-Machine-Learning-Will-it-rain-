# APP CONTEXT — Weathery

> Read this first in any session that needs to know *what* Weathery is. The *how* lives in `PLAN-weathery.md`.
> **Updated:** 2026-12-23

## In one line
Weathery tells you if it will rain tomorrow in your city, as a simple yes/no with a probability.

## The problem
- People decide every evening: umbrella or not, laundry outside or not, bike or bus.
- Forecast apps show a wall of icons and numbers. Weathery answers one question.
- **ML framing:** binary classification. Input = today's (and the last few days') weather in a city. Output = probability that tomorrow has ≥ 1 mm of rain.

## Who it's for
| User | What they want | What they get |
|---|---|---|
| Everyday person | "Do I need an umbrella tomorrow?" | A clear verdict + % chance |
| 4Geeks reviewer | Full ML pipeline, deployed | Live app + "How it works" page |
| Recruiter | Proof I can ship ML end to end | Link, README, clean repo |

## What it does (MVP)
1. You pick a city from a list of 18.
2. Weathery fetches that city's weather for today and the last 3 days (Open-Meteo, live).
3. The model returns the chance of rain tomorrow.
4. You see a verdict ("Likely rain. Take an umbrella."), the %, and today's key numbers.
5. A second page explains the data, what we found, and how good the model is.

## What it does NOT do
- Hourly forecasts, rain amount in mm, more than 1 day ahead.
- Any city in the world (only the 18 trained cities in MVP).
- Replace a real forecast service. It's a learning project; say so in the app.

## Data
| Item | Value |
|---|---|
| Source (training) | [Open-Meteo Historical Weather API](https://open-meteo.com/en/docs/historical-weather-api), no key |
| Source (live app) | Open-Meteo Forecast API, no key |
| Coverage | 18 cities in 4 climate zones, 2015–2024, daily → 65,736 labelled rows |
| Predictors | 28 (17 API daily variables incl. humidity, pressure and cloud cover + lag and change features + city, climate zone, season, month, weather code) |
| Label | `rain_tomorrow`: 1 if next day's precipitation ≥ 1 mm |
| Storage | SQLite: `cities` + `daily_weather` |
| License | Free for non-commercial use; credit "Weather data by Open-Meteo.com" in the app footer |
| Caveat | Data is modelled (ERA5 reanalysis), not raw weather-station readings |

## Glossary (plain words)
| Term | Meaning here |
|---|---|
| Rainy day | ≥ 1 mm of precipitation. Less is "a few drops", counted as dry. |
| Probability | Model's confidence, 0–100%. Not a promise. |
| Baseline | Dumb rule to beat: "tomorrow = same as today". |
| Lag feature | A value from a previous day (e.g. yesterday's rain). |
| Leakage | Accidentally giving the model information from tomorrow. The #1 bug to avoid. |

## Voice and wording
- Plain, calm, a bit friendly. Like a neighbour who checks the sky.
- Verdicts by probability:
  - ≥ 70%: "Rain is likely tomorrow. Take an umbrella."
  - 40–69%: "It might rain tomorrow. Pack a light jacket."
  - < 40%: "Probably dry tomorrow."
- Never "Submit". Buttons say what they do: "Check tomorrow".
- Errors say what broke and what to do: "Can't reach the weather service right now. Try again in a minute."

## Status
- Phase 1 done: the MVP runs locally (`streamlit run src/app.py`). The Forecast page has been redesigned as "tomorrow's sky" (P2-S4, pulled forward) and explains each prediction in "What Weathery looks at" (P2-S2): the signals the model relies on, today vs a normal day for the city and month, and why the % is what it is. Next: the rest of Phase 2 (improve), then Phase 3 (deploy + presentation). Solo project. Brief: 4Geeks ML final project.
