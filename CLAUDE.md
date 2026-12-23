# CLAUDE.md: Weathery

Weathery predicts whether it will rain tomorrow in a city (4Geeks ML final project, solo).

## Read first
- Always read `contexts/PLAN-weathery.md` first. It is the source of truth: status, steps, decisions.
- Read the other context files only when the step needs them:
  - `contexts/DESIGN-weathery.md`: anything about the app's look or layout
  - `contexts/APP-CONTEXT-weathery.md`: what the app is, user-facing wording
  - `contexts/WEATHERY-WEB-FUNDAMENTALS.md`: API calls, the Streamlit app, deploying

## How to work
- Work only on the step Miguel names (e.g. "P1-S2"). Don't start the next step on your own.
- Explain every change in plain words: what changed and why.
- Ask before decisions that aren't in the PLAN; log new decisions in its Decision Log.

## Project rules
- Python 3.12 in `.venv`. Install with `pip install -r requirements-dev.txt`.
- A new package goes into the right requirements file in the same change: `requirements.txt` if the app needs it, `requirements-dev.txt` if only notebooks do.
- No leakage: a feature for day D may only use data from day D or earlier. The label `rain_tomorrow` is computed per city.
- All feature logic lives in `src/features.py`, used by both the notebooks and the app.
- Raw CSVs and the database are not committed (see `.gitignore`); the scripts must be able to rebuild them.

## When a step is done
1. Tick it in the PLAN and add a Changelog line.
2. Don't commit, push or stage anything: Miguel does that himself after checking each phase.
