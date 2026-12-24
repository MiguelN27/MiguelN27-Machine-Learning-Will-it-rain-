# PLAN — Weathery (Will it rain tomorrow?)

> **Status:** Phase 1 done; P2-S1 (boosting tried, app keeps the forest), P2-S2 ("What Weathery looks at") and P2-S4 (redesign) done, waiting for Miguel's review · Next step: P2-S3, after Miguel's go · **Updated:** 2026-12-24 · **In progress**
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
- **MVP:** 18 cities × 10 years of daily data → SQLite → tuned classifier → Streamlit app that fetches today's weather for a city and predicts tomorrow.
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
│   ├── cities.csv      # the 18 cities (name, country, lat, lon, climate zone)
│   ├── raw/            # one CSV per city, straight from the API
│   └── weather.db      # SQLite database
├── src/
│   ├── config.py       # shared paths, API addresses, the 20 daily variables
│   ├── fetch_data.py   # API → CSV
│   ├── load_db.py      # CSV → SQLite (INSERT)
│   ├── features.py     # ONE place that builds features (used by notebook AND app)
│   ├── explain.py      # P2-S2: today vs a normal day for the city and month ("Why 66%?")
│   ├── viz.py          # chart style for the notebooks
│   ├── app.py          # Streamlit page 1: Forecast
│   └── pages/how_it_works.py  # Streamlit page 2: data + model story
├── notebooks/
│   ├── 00_api_check.ipynb       # P0-S2: what the API returns
│   ├── 01_stats.ipynb
│   ├── 02_eda.ipynb
│   ├── 03_model.ipynb
│   └── 04_boosting.ipynb        # P2-S1: gradient boosting vs the tuned forest
├── models/
│   ├── model.pkl       # the whole pipeline (scaler + encoder + tuned forest), 12.3 MB
│   ├── metrics.json    # test scores for the app's "How sure is this?" + the top signals
│   └── typical.csv     # usual weather per city and month (2015-2022 medians), from explain.py
├── requirements.txt            # what the app needs (the cloud host installs this)
└── requirements-dev.txt        # + notebook and chart tools (local only)
```

**Data model**
| Entity | Key fields | Relations |
|---|---|---|
| cities | city_id, name, country, latitude, longitude, climate_zone | 1 city → many days |
| daily_weather | city_id, date, 20 Open-Meteo daily vars, + derived: month, season, lags, `rain_tomorrow` (label) | FK city_id → cities |

**Label:** `rain_tomorrow` = 1 if next day's `precipitation_sum` ≥ 1 mm, else 0.
**Predictors (28, built in `src/features.py`):** 23 numeric = 17 API daily vars as they are (all except weather_code, wind direction and rain_sum) + yesterday's precipitation, 3-day rain total, temp change vs yesterday, pressure change vs yesterday, wind direction as sine + cosine · 5 categorical = city, climate_zone, season (hemisphere-aware), month, weather_code. `rain_sum` is left out (a copy of precipitation_sum, r = 0.997).
**The 20 daily variables** (confirmed in P0-S2, same names and units in the archive and forecast APIs):
`weather_code, temperature_2m_max, temperature_2m_min, temperature_2m_mean, apparent_temperature_mean, daylight_duration, sunshine_duration, precipitation_sum, rain_sum, snowfall_sum, precipitation_hours, wind_speed_10m_max, wind_gusts_10m_max, wind_direction_10m_dominant, shortwave_radiation_sum, et0_fao_evapotranspiration, relative_humidity_2m_mean, dew_point_2m_mean, pressure_msl_mean, cloud_cover_mean`
**Request settings:** `timezone=auto` (city's local days), default units (°C, km/h, mm; durations in seconds, snowfall in cm).

## 5. Decision Log
| ID | Decision | Options | Chosen | Why | Date |
|---|---|---|---|---|---|
| D1 | Problem | Rain tomorrow / Crash injuries / NYC 311 | Rain tomorrow | Clean free API, instantly relatable | 2026-12-20 |
| D2 | Team | Team / Solo | Solo | Miguel's choice | 2026-12-20 |
| D3 | Database | SQLite / PostgreSQL | SQLite | No server, file in repo, same SQL | 2026-12-20 |
| D4 | Train/test split | Random / By time | By time: train 2015–2022, test 2023–2024 | Random split leaks the future into training | 2026-12-20 |
| D5 | App + hosting | Streamlit+Community Cloud / Flask+Render / FastAPI+React | Streamlit + Community Cloud (proposed) | Fastest solo path; React adds no ML value | 2026-12-20 |
| D6 | Main metric | Accuracy / F1 + ROC-AUC | F1 + ROC-AUC | Rainy days are the minority; accuracy flatters | 2026-12-20 |
| D7 | App name | — | Weathery | Miguel's choice | 2026-12-20 |
| D8 | Context files | One big plan / Separate files | Separate files in `contexts/` | Load only what each session needs | 2026-12-20 |
| D9 | App pages | 1 page / 2 pages | 2 pages: Forecast + How it works (proposed) | Page 2 doubles as the demo for the presentation | 2026-12-20 |
| D10 | Python setup | System 3.9 / python.org 3.12 / uv / Codespaces | python.org 3.12 + `.venv` | 3.9 is out of support; 3.12 is Streamlit Cloud's default | 2026-12-23 |
| D11 | Daily variables | Original 18 / 20 picked / all 26 | 20 picked (list in §4) | Adds humidity, dew point, pressure, cloud cover (strongest rain signals); drops near-duplicates | 2026-12-23 |
| D12 | Timezone | UTC / city local | `timezone=auto`, dates stored as local dates per city | "Tomorrow" must mean tomorrow in that city | 2026-12-23 |
| D13 | Requirements | One file / app + dev files | `requirements.txt` (app) + `requirements-dev.txt` (notebooks) | Cloud host installs only what the app needs | 2026-12-23 |
| D14 | Number of cities | 20 (2 days of downloads) / 18 (one run) | 18 cities, 65,736 labelled rows | Open-Meteo's free tier allows 10,000 calls a day; one city × 10 years × 20 variables ≈ 522 calls | 2026-12-23 |
| D15 | Climate zones | Köppen subtypes / 4 main groups | 4 groups: Tropical, Dry, Temperate, Continental (Köppen A, B, C, D) | Enough cities per group to learn from; Madrid counts as Dry (Köppen BSk, semi-arid) | 2026-12-23 |
| D16 | Final model | Untuned RF (0.855, 27.7 MB) / tuned RF (0.854, 12.3 MB) / re-tune | Tuned Random Forest: 271 trees, depth 14, 30% of predictors per split, 57% of days per tree, ≥ 11 days per leaf. Test (2023–2024): ROC-AUC 0.854, F1 0.658, precision 0.713, recall 0.611 (rule: 0.716 / 0.624) | Forest has plateaued (every setting 0.853–0.856); same score within the test score's wobble, under half the size. Miguel's choice | 2026-12-23 |
| D17 | Honest probabilities | class_weight="balanced" / none + check calibration | No class weights; calibration checked (≤ 3 points off; ≥ 70% days rained 84%). scikit-learn pinned to 1.10.0 in `requirements.txt` | The app shows the % itself, so it must mean what it says; a saved model must load with the version that saved it | 2026-12-23 |
| D18 | Today's partial row | Predict from today as-is / from yesterday | Today as-is (the forecast fills the rest of the day), with a caption saying so; falls back to yesterday only if today's data is incomplete | Keeps the promise "check tonight, know tomorrow"; all 20 variables arrive complete for today in practice | 2026-12-23 |
| D19 | Gauge rendering | SVG via `st.html` / SVG via `st.markdown(unsafe_allow_html=True)` / Altair | `st.markdown(unsafe_allow_html=True)`; the styles stay in `st.html` | Streamlit 1.69 cleans `st.html` with an HTML-only filter that removes SVG; the gauge HTML is built only from our own numbers + an escaped city name from the fixed list | 2026-12-23 |
| D20 | Forecast page look | Polish the "after the rain" look / full redesign | Full redesign, "tomorrow's sky": the page is the sky for the % (clear + sun → clouds → storm with rain and lightning), a 3D glass gauge fills to the %, large text on the sky, small text on a solid ground band; Archivo replaces IBM Plex Sans | Miguel asked for something more eye-catching, using the impeccable, taste-skill and frontend-design plugins; P2-S4 pulled forward | 2026-12-23 |
| D21 | Sky + 3D gauge tech | CSS only / JavaScript in the page + Three.js | Sky: WebGL + canvas script injected with `st.html(unsafe_allow_javascript=True)`, kept on `window` so it morphs between cities. Gauge: Three.js 0.188.0 pinned from jsDelivr inside `st.iframe`. Fallbacks: flat sky colour without WebGL, the SVG gauge (D19) if 3D or the CDN fails | Real 3D and a live sky need JavaScript; pinned versions and fallbacks keep it safe. The SVG gauge is now only the fallback | 2026-12-23 |
| D22 | Streamlit version | Any ≥ 1.40 / pin 1.69.x | `streamlit>=1.69,<1.70` | The new styling hooks into Streamlit's own class names, which can change in any release | 2026-12-23 |
| D23 | Boosting library (P2-S1) | XGBoost / LightGBM / scikit-learn HistGradientBoosting | `HistGradientBoostingClassifier` (scikit-learn 1.10.0), categories read natively | Same method as LightGBM, no new package for the app. LightGBM can't run on this Mac without Homebrew + OpenMP. XGBoost scored the same in a quick test (0.866 vs 0.865) but would add a package (the 6 MB `xgboost-cpu` on the cloud host). Miguel's choice | 2026-12-24 |
| D24 | Swap the app's model? (P2-S1) | Swap if it wins / notebook only; after the result: keep the rule / raise the limit / re-tune | Rule set before the run: swap only if (1) the gain beats chance in a bootstrap, (2) every calibration group is within 3 points, (3) the file is under 25 MB. Result: (1) ✓ +0.011 ROC-AUC (+0.009 to +0.014), (3) ✓ 0.6 MB, (2) ✗ 3.5 points (forest 2.6). **The app keeps the tuned forest (D16)** | A check changed after seeing the result means nothing. The app shows the % itself, so honest probabilities come first. Miguel's choice | 2026-12-24 |
| D25 | "Why" panel (P2-S2) | General top-features chart / per-prediction "why" / SHAP | Miguel's mix: the 8 signals the model relies on most (permutation importance, same for every city) as bars, each row with today's value vs the usual value for this city and month; today's main reasons in blue with "pushed it up / pulled it down"; then "Why 66%?": the model asked again with each group of signals set to usual (one batched call, ~20 ms) and with all of them (a normal day), in one plain sentence. Usual values = 2015-2022 medians, saved in `models/typical.csv` (the deployed app has no database) | Explains tonight's number in plain words with no new package (SHAP would add a heavy dependency and split credit between near-duplicate columns). Limit: groups are tested one at a time, so their effects don't add up exactly; only the biggest are named, and only when a value visibly differs from usual |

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
- [x] **P1-S1 · Collect 10 years × 18 cities** · ~1–2 h
  - **Goal:** All raw data saved as CSV.
  - **Done when:** `data/raw/` has 18 CSVs; total 65,754 rows; script can be re-run safely. → `src/fetch_data.py`, city list in `data/cities.csv`
  - **Claude Code brief:** "Write `fetch_data.py`: loop over a city list (name, country, lat, lon, climate zone), call the archive API for 2015–2024, save one CSV per city. Pause between calls and skip cities already downloaded."
  - **Review checklist:** Pauses between calls · no hard-coded single city · row count per city = 3,653.
- [x] **P1-S2 · Load into SQLite + label** · ~1–2 h
  - **Goal:** Data lives in a database with two related tables.
  - **Done when:** `weather.db` has `cities` and `daily_weather`; 3 queries run from Python: a SELECT, a JOIN (rainy-day % per climate zone), an INSERT. → `src/load_db.py`: 65,736 labelled rows
  - **Claude Code brief:** "Write `load_db.py`: create both tables from the data model, INSERT the CSVs, add `rain_tomorrow` per city by looking at the next day. Then show me 3 example queries."
  - **Review checklist:** Label is computed **per city** (not across city borders) · last day of each city dropped (no tomorrow) · foreign key used.
- [x] **P1-S3 · Descriptive statistics** · ~1–2 h
  - **Goal:** Know every predictor's mean, spread and shape.
  - **Done when:** `01_stats.ipynb` has a stats table, a histogram per numeric variable, a one-line guess of each distribution, and 1 hypothesis test (e.g. "humidity differs before rainy days"). → `notebooks/01_stats.ipynb` (2 tests: Mann–Whitney U on humidity, chi-square on climate zone)
  - **Claude Code brief:** "Help me build a descriptive stats notebook reading from SQLite. One section per variable group. Explain how to read each test result."
  - **Review checklist:** Data read via SQL, not CSV · p-value explained in words.
- [x] **P1-S4 · EDA + features + time split** · ~2 h
  - **Goal:** A clean feature table with no leaks.
  - **Done when:** `features.py` builds all ~28 predictors; `02_eda.ipynb` shows correlations, class balance, rain % by city/month; train = 2015–2022, test = 2023–2024. → `src/features.py` (28 predictors, 65,700 rows), `notebooks/02_eda.ipynb` (4 leakage checks ✓)
  - **Claude Code brief:** "Put all feature logic in `features.py` (season, month, lags, 3-day rain, pressure change, wind direction as sin/cos, weather_code as a category). Use it in the EDA notebook. Split by date, not randomly."
  - **Review checklist:** No feature uses tomorrow's data · same function will work for the app · class balance printed.
- [x] **P1-S5 · Baselines** · ~1–2 h
  - **Goal:** Know the score to beat.
  - **Done when:** Table with F1 + ROC-AUC for: "rain tomorrow = rain today" rule, Logistic Regression, Random Forest. → `notebooks/03_model.ipynb`: ROC-AUC 0.716 / 0.840 / 0.855
  - **Claude Code brief:** "In `03_model.ipynb`, train these 3 on the train set, score on test, show a comparison table and confusion matrices."
  - **Review checklist:** Categoricals encoded inside a pipeline · test set never used for fitting.
- [x] **P1-S6 · Tune + save model** · ~1–2 h
  - **Goal:** Best version of the best model, saved.
  - **Done when:** RandomizedSearchCV (with TimeSeriesSplit) beats untuned score; `models/model.pkl` saved with its pipeline. → Tuned 0.854 vs untuned 0.855: the forest has plateaued, so tuning didn't beat the defaults. The tuned model was kept for its size (D16); `model.pkl` 12.3 MB + `metrics.json` saved
  - **Claude Code brief:** "Tune the best model with a time-aware CV. Save the full pipeline (encoding + model) to one file."
  - **Review checklist:** Search space is small enough to run in minutes · final score still measured on 2023–2024.
- [x] **P1-S7 · Streamlit app (local)** · ~2 h
  - **Goal:** End-to-end prediction from a real city.
  - **Done when:** Locally: pick city → app fetches today + last 3 days → shows % chance + today's key numbers. → `src/app.py` + `.streamlit/config.toml`; run with `streamlit run src/app.py`; all 18 cities predict live
  - **Claude Code brief:** "Read contexts/DESIGN-weathery.md. Build `app.py` (Forecast page only, theme from the design file): city dropdown from the DB, call the Open-Meteo forecast API, build features with `features.py`, load model.pkl, show probability. Handle API errors."
  - **Review checklist:** App reuses `features.py` (no copied logic) · error message if API fails · loads model once.

### Phase 2 — Improve
- [x] **P2-S1 · Try XGBoost or LightGBM** vs tuned RF → `notebooks/04_boosting.ipynb`: tuned HistGradientBoosting (D23) scores ROC-AUC 0.865 vs 0.854, F1 0.683 vs 0.658, Brier 0.140 vs 0.145; the gain is real (bootstrap +0.009 to +0.014). But above 40% it overstates by up to 3.5 points (limit 3) and calibration steps didn't fix it, so the app keeps the forest (D24)
- [x] **P2-S2 · "Why" panel:** top features chart in the app → "What Weathery looks at" on the ground (D25): 8 bars from `metrics.json`, today vs usual on each row (`models/typical.csv`, made by `src/explain.py`), main reasons in blue, rows open to say why the signal matters, then "Why 66%?" (normal-day vs today marker + one sentence). Over 2,000 test days: 60% name 1-2 reasons, 33% say "close to a normal day", 7% "the weather as a whole". AppTest 4/4 (new: panel shown on a result, hidden on an error, bars only without usual values); taste-skill lint 0/0, impeccable detect clean; checked at 1440, 1024 (reduced motion) and 390 px
- [ ] **P2-S3 · How it works page:** data, key EDA charts, model score (see DESIGN)
- [x] **P2-S4 · Design polish → redesign (pulled forward, D20):** "tomorrow's sky" Forecast page with the impeccable, taste-skill and frontend-design plugins (see DESIGN)

### Phase 3 — Ship
- [ ] **P3-S1 · Deploy** on Streamlit Community Cloud (live link works from another device)
- [ ] **P3-S2 · README** (what, why, how to run, screenshots, key decisions)
- [ ] **P3-S3 · 5-min presentation** (problem, data, patterns, model + metric, live demo, next steps)
- [ ] **P3-S4 · Portfolio card + LinkedIn post**
- [ ] **P3-S5 · Interview prep** (fill in the LEARN section)

## 7. Risks & Open Questions
- **Risk:** Data leakage (using tomorrow's info). Guard: label per city, date-based split, review checklist in P1-S4.
- **Risk:** App features ≠ training features (train/serve skew). Guard: one `features.py` used by both.
- **Risk:** Open-Meteo data is modelled (ERA5 reanalysis), not station readings. Mention it as a limitation. Seen in P1-S3: Singapore has rain ≥ 1 mm on 80% of days, probably too many (these models over-produce light tropical rain).
- **Risk:** The live app's numbers come from the forecast API, which uses a different grid point and weather model than the archive (Lisbon: 38.75, -9.18 vs 38.70, -9.20). Expect small differences; mention as a limitation.
- **Decided (D18):** the forecast API's "today" row is partly a forecast until midnight. The app uses it as-is and says so in a caption.
- **Risk (P1-S1):** Open-Meteo counts big requests (many days × many variables) as several calls against its free limits. Guard: pause between cities, handle 429, skip cities already downloaded.
- **Answered (P1-S1):** the deployed app reads the city list from `data/cities.csv`, which is committed. The database stays out of Git.
- **Limitation (P1-S6, P2-S1):** Random Forest plateaus at ROC-AUC ≈ 0.855 whatever its settings. Gradient boosting reaches ≈ 0.865, but its percentages are slightly too confident above 40% (D24). Both families level off, so bigger gains would need new information (for example the forecast models' own rain predictions), not another model.
- **Cities (decided, D14/D15):** 18 cities in `data/cities.csv`, 4 climate zones: Tropical (Singapore, Mumbai, Miami, Lagos) · Dry (Cairo, Phoenix, Madrid) · Temperate (Lisbon, London, Seattle, Tokyo, Sydney, Buenos Aires, Bogotá, Cape Town) · Continental (Chicago, Moscow, Beijing).

## 8. Changelog
| Date | Change | Why |
|---|---|---|
| 2026-12-20 | Plan drafted | Problem chosen: rain tomorrow, solo |
| 2026-12-20 | Named Weathery; split context into 4 files; 2-page app | Miguel's request |
| 2026-12-23 | P0-S1 done: CLAUDE.md, README stub, folders, `.venv` (Python 3.12), split requirements, template leftovers removed; fixed WEATHERY-WEB-FUNDAMENTALS file name | Finish setup |
| 2026-12-23 | P0-S2 done: API checked by hand; 18 → 20 daily variables (D11); D10, D12, D13 added; new risks from the API check | Archive API now offers humidity, pressure, cloud cover |
| 2026-12-23 | P1-S1 done: `fetch_data.py` downloaded 18 cities × 3,653 days (65,754 rows, 0 missing); 20 → 18 cities (D14), 4 climate zones (D15); `config.py` holds shared settings | Free API limit of 10,000 calls a day |
| 2026-12-23 | P1-S2 done: `load_db.py` builds `weather.db` (2 tables, foreign key, INSERT + SELECT + JOIN), label per city, 65,736 rows; D3 SQLite chosen | Brief requires a database |
| 2026-12-23 | P1-S3 done: `01_stats.ipynb` (stats + histograms per variable, 2 hypothesis tests); `viz.py` chart style; Singapore caveat added to risks | Know the data before modelling |
| 2026-12-23 | P1-S4 done: `features.py` (28 predictors, `build_features`, `time_split`), `02_eda.ipynb` (leakage checks, balance, city × month heatmap, correlations, duplicates, season check); `rain_sum` dropped; D4 chosen | Clean, leak-free feature table |
| 2026-12-23 | P1-S5 done: rule / Logistic Regression / Random Forest compared in `03_model.ipynb`; D6 chosen | Know the score to beat |
| 2026-12-23 | P1-S6 done: tuned RF saved (`model.pkl` 12.3 MB, `metrics.json`); tuning plateaued (fair checks + wider search in notebook); calibration checked; D16, D17 added; scikit-learn pinned | Best model for the app, with honest probabilities |
| 2026-12-23 | P1-S7 done: Forecast page (`src/app.py`) with theme from the design tokens, rain-gauge SVG, verdicts, today's numbers, "How sure is this?" from `metrics.json`, empty/loading/error/missing-data states; D18, D19 added. **Phase 1 done** | MVP end to end |
| 2026-12-24 | P2-S4 done (pulled forward): "tomorrow's sky" redesign. Live WebGL sky follows the % (sun → clouds → storm bodies, rain, capped lightning, real wind), 3D Three.js gauge with SVG fallback, Archivo, sky + ground layout; impeccable finish review applied (storm clouds, sun, label width, phone timing, wraps); text turns white at 58% where the sky is measured mid-grey; `PRODUCT.md` added; D20–D22; Streamlit pinned | Miguel asked for a more eye-catching app |
| 2026-12-24 | P2-S1 done: `04_boosting.ipynb` compares a tuned HistGradientBoosting (D23) with the tuned forest. Better ranking (0.865 vs 0.854, real gain) but 3.5 points over-confident above 40%, so it fails the honesty check agreed before the run; the app keeps the forest (D24). No new package | Try a stronger model family |
| 2026-12-24 | P2-S2 done: "What Weathery looks at" panel (D25): `src/explain.py` + `models/typical.csv`, bars of the top 8 signals with today vs usual, main reasons in blue, "Why 66%?" marker and sentence; DESIGN updated first, then reconciled | Miguel asked for the general chart plus a simple "why this %", interactive and eye-catching |
