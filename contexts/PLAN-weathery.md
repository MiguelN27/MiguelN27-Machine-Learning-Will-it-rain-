# PLAN — Weathery (Will it rain tomorrow?)

> **Status:** Phase 1 · Next step: P1-S1 · **Updated:** 2026-12-23 · **In progress**
> **Context files:** `contexts/APP-CONTEXT-weathery.md` · `contexts/DESIGN-weathery.md` · `contexts/WEATHERY-WEB-FUNDAMENTALS.md`
> **Repo:** https://github.com/MiguelN27/MiguelN27-Machine-Learning-Will-it-rain- · **Live:** _tbd_

## 1. Goal
- **What:** Weathery, a web app where anyone picks a city and gets the probability that it rains tomorrow, from a model trained on 10 years of weather history.
- **Portfolio value:** Proves the full ML pipeline solo: API data collection → SQL database → stats + EDA → tuned model → deployed app.
- **Done means:**
  - [ ] Pick a city → live "rain tomorrow" probability works end to end
  - [ ] Model beats the "same as today" baseline on 2023–2024 data
  - [ ] Deployed + README + 5-min presentation

## 2. Requirements
| # | Requirement | Source | MVP? |
|---|---|---|---|
| R1 | ≥ 60,000 rows | Brief | Yes |
| R2 | ≥ 20 predictors, ≥ 1 categorical | Brief | Yes |
| R3 | Data acquired via API (not a downloaded CSV), saved to CSV, loaded with pandas | Brief | Yes |
| R4 | Data stored in a database; Python queries using SELECT, JOIN, INSERT | Brief | Yes |
| R5 | Descriptive stats per predictor (+ hypothesis test if useful) | Brief | Yes |
| R6 | Full EDA + train/test split | Brief | Yes |
| R7 | Compare models + hyperparameter tuning | Brief | Yes |
| R8 | Deployed web app (Flask/Streamlit/other) | Brief | Yes |
| R9 | 5-min non-technical presentation | Brief | Yes |
| R10 | Solo project (brief says teams of 2–3) | Mine | Yes |

## 3. Scope
- **MVP:** 20 cities × 10 years of daily data → SQLite → tuned classifier → Streamlit app that fetches today's weather for a city and predicts tomorrow.
- **Later:** gradient boosting (XGBoost/LightGBM), "why" chart (top features), map view, any-city search by name.
- **Out of scope:** hourly forecasts, rain amount (mm), forecasting more than 1 day ahead, React frontend.

## 4. Architecture

**Stack**
| Layer | Choice | Why (1 line) |
|---|---|---|
| Frontend | Streamlit | Python only, the brief allows it, ships in hours |
| Backend | Same Streamlit app (loads model, calls API) | No separate server needed for MVP |
| Data | Open-Meteo Historical API → CSV → SQLite | Free, no key; SQLite is a file, real SQL, zero setup |
| AI/ML | scikit-learn (LogReg baseline → Random Forest, tuned) | Taught in the bootcamp, easy to explain |
| Hosting | Streamlit Community Cloud | Free, deploys from GitHub in minutes |

**Flow (training):** Open-Meteo archive API → `data/raw/*.csv` → SQLite (`cities` + `daily_weather`) → notebook (stats, EDA, features) → model.pkl
**Flow (app):** User picks city → app calls Open-Meteo forecast API for today (+ yesterday) → builds the same features → model.pkl → "72% chance of rain tomorrow"

**Folder structure** (on top of the 4Geeks ML template)
```
weathery/
├── contexts/
│   ├── PLAN-weathery.md          # this file (source of truth)
│   ├── APP-CONTEXT-weathery.md   # what Weathery is
│   ├── DESIGN-weathery.md        # pages + visual design
│   └── WEATHERY-WEB-FUNDAMENTALS.md  # web concepts used here
├── .streamlit/config.toml       # theme (colors, font)
├── CLAUDE.md
├── README.md
├── data/
│   ├── raw/            # one CSV per city, straight from the API
│   └── weather.db      # SQLite database
├── src/
│   ├── fetch_data.py   # API → CSV
│   ├── load_db.py      # CSV → SQLite (INSERT)
│   ├── features.py     # ONE place that builds features (used by notebook AND app)
│   ├── app.py          # Streamlit page 1: Forecast
│   └── pages/how_it_works.py  # Streamlit page 2: data + model story
├── notebooks/
│   ├── 00_api_check.ipynb       # P0-S2: what the API returns
│   ├── 01_stats.ipynb
│   ├── 02_eda.ipynb
│   └── 03_model.ipynb
├── models/model.pkl
├── requirements.txt            # what the app needs (the cloud host installs this)
└── requirements-dev.txt        # + notebook and chart tools (local only)
```

**Data model**
| Entity | Key fields | Relations |
|---|---|---|
| cities | city_id, name, country, latitude, longitude, climate_zone | 1 city → many days |
| daily_weather | city_id, date, 20 Open-Meteo daily vars, + derived: month, season, lags, `rain_tomorrow` (label) | FK city_id → cities |

**Label:** `rain_tomorrow` = 1 if next day's `precipitation_sum` ≥ 1 mm, else 0.
**Predictors (~28):** 20 API daily vars + city, climate_zone, season, month, weather_code (categoricals) + yesterday's precipitation, 3-day rain total, temp change vs yesterday, pressure change vs yesterday.
**The 20 daily variables** (confirmed in P0-S2, same names and units in the archive and forecast APIs):
`weather_code, temperature_2m_max, temperature_2m_min, temperature_2m_mean, apparent_temperature_mean, daylight_duration, sunshine_duration, precipitation_sum, rain_sum, snowfall_sum, precipitation_hours, wind_speed_10m_max, wind_gusts_10m_max, wind_direction_10m_dominant, shortwave_radiation_sum, et0_fao_evapotranspiration, relative_humidity_2m_mean, dew_point_2m_mean, pressure_msl_mean, cloud_cover_mean`
**Request settings:** `timezone=auto` (city's local days), default units (°C, km/h, mm; durations in seconds, snowfall in cm).

## 5. Decision Log
| ID | Decision | Options | Chosen | Why | Date |
|---|---|---|---|---|---|
| D1 | Problem | Rain tomorrow / Crash injuries / NYC 311 | Rain tomorrow | Clean free API, instantly relatable | 2026-12-20 |
| D2 | Team | Team / Solo | Solo | Miguel's choice | 2026-12-20 |
| D3 | Database | SQLite / PostgreSQL | SQLite (proposed) | No server, file in repo, same SQL | 2026-12-20 |
| D4 | Train/test split | Random / By time | By time (proposed): train 2015–2022, test 2023–2024 | Random split leaks the future into training | 2026-12-20 |
| D5 | App + hosting | Streamlit+Community Cloud / Flask+Render / FastAPI+React | Streamlit + Community Cloud (proposed) | Fastest solo path; React adds no ML value | 2026-12-20 |
| D6 | Main metric | Accuracy / F1 + ROC-AUC | F1 + ROC-AUC (proposed) | Rainy days are the minority; accuracy flatters | 2026-12-20 |
| D7 | App name | — | Weathery | Miguel's choice | 2026-12-20 |
| D8 | Context files | One big plan / Separate files | Separate files in `contexts/` | Load only what each session needs | 2026-12-20 |
| D9 | App pages | 1 page / 2 pages | 2 pages: Forecast + How it works (proposed) | Page 2 doubles as the demo for the presentation | 2026-12-20 |
| D10 | Python setup | System 3.9 / python.org 3.12 / uv / Codespaces | python.org 3.12 + `.venv` | 3.9 is out of support; 3.12 is Streamlit Cloud's default | 2026-12-23 |
| D11 | Daily variables | Original 18 / 20 picked / all 26 | 20 picked (list in §4) | Adds humidity, dew point, pressure, cloud cover (strongest rain signals); drops near-duplicates | 2026-12-23 |
| D12 | Timezone | UTC / city local | `timezone=auto`, dates stored as local dates per city | "Tomorrow" must mean tomorrow in that city | 2026-12-23 |
| D13 | Requirements | One file / app + dev files | `requirements.txt` (app) + `requirements-dev.txt` (notebooks) | Cloud host installs only what the app needs | 2026-12-23 |

## 6. Action Plan

### Phase 0 — Setup
- [x] **P0-S1 · Repo + project brain** · ~1 h
  - **Goal:** Repo created from the 4Geeks ML template, with the plan inside.
  - **Done when:** Repo on GitHub has README stub, the 4 files in `contexts/`, `CLAUDE.md`, folder structure; venv installs `requirements.txt`.
  - **Claude Code brief:** "Create the folder structure from contexts/PLAN-weathery.md, a README stub, and a CLAUDE.md that says: read contexts/PLAN-weathery.md first, read the other context files only when the step needs them (design → DESIGN, app wording → APP-CONTEXT), work only on the step I name, explain every change in plain words."
  - **Review checklist:** Folders match the plan · `.gitignore` excludes venv and big files · CLAUDE.md rules are clear.
- [x] **P0-S2 · Test the API by hand** · ~1 h
  - **Goal:** Know exactly what the API returns before automating it.
  - **Done when:** In a scratch notebook, 1 city × 1 month of daily data is in a DataFrame with all 20 variables and no surprises. → `notebooks/00_api_check.ipynb`
  - **Claude Code brief:** "Show me how to call the Open-Meteo archive API for one city and one month with these daily variables, and load the JSON into pandas. Explain each URL parameter."
  - **Review checklist:** Timezone set · units understood (mm, km/h, seconds) · you can read the raw JSON shape.

### Phase 1 — MVP
- [ ] **P1-S1 · Collect 10 years × 20 cities** · ~1–2 h
  - **Goal:** All raw data saved as CSV.
  - **Done when:** `data/raw/` has 20 CSVs; total ≈ 73,000 rows; script can be re-run safely.
  - **Claude Code brief:** "Write `fetch_data.py`: loop over a city list (name, country, lat, lon, climate zone), call the archive API for 2015–2024, save one CSV per city. Pause between calls and skip cities already downloaded."
  - **Review checklist:** Pauses between calls · no hard-coded single city · row count per city ≈ 3,650.
- [ ] **P1-S2 · Load into SQLite + label** · ~1–2 h
  - **Goal:** Data lives in a database with two related tables.
  - **Done when:** `weather.db` has `cities` and `daily_weather`; 3 queries run from Python: a SELECT, a JOIN (rainy-day % per climate zone), an INSERT.
  - **Claude Code brief:** "Write `load_db.py`: create both tables from the data model, INSERT the CSVs, add `rain_tomorrow` per city by looking at the next day. Then show me 3 example queries."
  - **Review checklist:** Label is computed **per city** (not across city borders) · last day of each city dropped (no tomorrow) · foreign key used.
- [ ] **P1-S3 · Descriptive statistics** · ~1–2 h
  - **Goal:** Know every predictor's mean, spread and shape.
  - **Done when:** `01_stats.ipynb` has a stats table, a histogram per numeric variable, a one-line guess of each distribution, and 1 hypothesis test (e.g. "humidity differs before rainy days").
  - **Claude Code brief:** "Help me build a descriptive stats notebook reading from SQLite. One section per variable group. Explain how to read each test result."
  - **Review checklist:** Data read via SQL, not CSV · p-value explained in words.
- [ ] **P1-S4 · EDA + features + time split** · ~2 h
  - **Goal:** A clean feature table with no leaks.
  - **Done when:** `features.py` builds all ~28 predictors; `02_eda.ipynb` shows correlations, class balance, rain % by city/month; train = 2015–2022, test = 2023–2024.
  - **Claude Code brief:** "Put all feature logic in `features.py` (season, month, lags, 3-day rain, pressure change, wind direction as sin/cos, weather_code as a category). Use it in the EDA notebook. Split by date, not randomly."
  - **Review checklist:** No feature uses tomorrow's data · same function will work for the app · class balance printed.
- [ ] **P1-S5 · Baselines** · ~1–2 h
  - **Goal:** Know the score to beat.
  - **Done when:** Table with F1 + ROC-AUC for: "rain tomorrow = rain today" rule, Logistic Regression, Random Forest.
  - **Claude Code brief:** "In `03_model.ipynb`, train these 3 on the train set, score on test, show a comparison table and confusion matrices."
  - **Review checklist:** Categoricals encoded inside a pipeline · test set never used for fitting.
- [ ] **P1-S6 · Tune + save model** · ~1–2 h
  - **Goal:** Best version of the best model, saved.
  - **Done when:** RandomizedSearchCV (with TimeSeriesSplit) beats untuned score; `models/model.pkl` saved with its pipeline.
  - **Claude Code brief:** "Tune the best model with a time-aware CV. Save the full pipeline (encoding + model) to one file."
  - **Review checklist:** Search space is small enough to run in minutes · final score still measured on 2023–2024.
- [ ] **P1-S7 · Streamlit app (local)** · ~2 h
  - **Goal:** End-to-end prediction from a real city.
  - **Done when:** Locally: pick city → app fetches today + last 3 days → shows % chance + today's key numbers.
  - **Claude Code brief:** "Read contexts/DESIGN-weathery.md. Build `app.py` (Forecast page only, theme from the design file): city dropdown from the DB, call the Open-Meteo forecast API, build features with `features.py`, load model.pkl, show probability. Handle API errors."
  - **Review checklist:** App reuses `features.py` (no copied logic) · error message if API fails · loads model once.

### Phase 2 — Improve
- [ ] **P2-S1 · Try XGBoost or LightGBM** vs tuned RF
- [ ] **P2-S2 · "Why" panel:** top features chart in the app
- [ ] **P2-S3 · How it works page:** data, key EDA charts, model score (see DESIGN)
- [ ] **P2-S4 · Design polish:** run the design skills on the app (see DESIGN → Using Claude Code design skills)

### Phase 3 — Ship
- [ ] **P3-S1 · Deploy** on Streamlit Community Cloud (live link works from another device)
- [ ] **P3-S2 · README** (what, why, how to run, screenshots, key decisions)
- [ ] **P3-S3 · 5-min presentation** (problem, data, patterns, model + metric, live demo, next steps)
- [ ] **P3-S4 · Portfolio card + LinkedIn post**
- [ ] **P3-S5 · Interview prep** (fill in the LEARN section)

## 7. Risks & Open Questions
- **Risk:** Data leakage (using tomorrow's info). Guard: label per city, date-based split, review checklist in P1-S4.
- **Risk:** App features ≠ training features (train/serve skew). Guard: one `features.py` used by both.
- **Risk:** Open-Meteo data is modelled (ERA5 reanalysis), not station readings. Mention it as a limitation.
- **Risk:** The live app's numbers come from the forecast API, which uses a different grid point and weather model than the archive (Lisbon: 38.75, -9.18 vs 38.70, -9.20). Expect small differences; mention as a limitation.
- **Risk (P1-S7):** The forecast API's "today" row is partly a forecast until midnight. Decide whether the app uses today as-is or predicts from yesterday.
- **Risk (P1-S1):** Open-Meteo counts big requests (many days × many variables) as several calls against its free limits. Guard: pause between cities, handle 429, skip cities already downloaded.
- **Open question (P1-S7):** `data/*.db` is not committed, but the deployed app needs the city list. Options: a small committed cities file, or commit the database.
- **Open question:** Which 20 cities? Proposed: a mix of climates (rainy, dry, tropical, temperate), including cities you care about.

## 8. Changelog
| Date | Change | Why |
|---|---|---|
| 2026-12-20 | Plan drafted | Problem chosen: rain tomorrow, solo |
| 2026-12-20 | Named Weathery; split context into 4 files; 2-page app | Miguel's request |
| 2026-12-23 | P0-S1 done: CLAUDE.md, README stub, folders, `.venv` (Python 3.12), split requirements, template leftovers removed; fixed WEATHERY-WEB-FUNDAMENTALS file name | Finish setup |
| 2026-12-23 | P0-S2 done: API checked by hand; 18 → 20 daily variables (D11); D10, D12, D13 added; new risks from the API check | Archive API now offers humidity, pressure, cloud cover |
