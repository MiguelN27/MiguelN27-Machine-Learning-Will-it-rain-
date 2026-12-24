"""Weathery: will it rain tomorrow? (Forecast page, P1-S7; "tomorrow's sky" redesign, P2-S4 / D20)

Pick a city -> the app asks Open-Meteo for today and the 3 days before -> builds the
same features as training (src/features.py) -> the saved model gives the chance of rain.
The whole page then becomes tomorrow's sky for that chance (src/web/sky.js), and a 3D rain
gauge fills to it (src/web/gauge.html). Below, "What Weathery looks at" shows the signals the
model relies on and what moved today's chance (src/explain.py, P2-S2).

Run it from the project folder:  streamlit run src/app.py
"""
import json
import logging
from datetime import timedelta
from html import escape
from pathlib import Path

import joblib
import pandas as pd
import requests
import streamlit as st

import explain
from config import CITIES_CSV, DAILY_VARS, FORECAST_URL, MODELS_DIR
from features import FEATURES, build_features

WEB = Path(__file__).parent / "web"   # the sky, the 3D gauge and the page styles

st.set_page_config(page_title="Weathery: will it rain tomorrow?", page_icon=":material/water_drop:",
                   layout="wide")


class MissingData(Exception):
    """The API answered, but not with enough complete days to predict."""


# ---------- Loading (cached, so a click doesn't reload everything) ----------

@st.cache_data
def load_cities() -> pd.DataFrame:
    return pd.read_csv(CITIES_CSV)


@st.cache_resource
def load_model():
    """Loaded once per server and shared by every visitor."""
    return joblib.load(MODELS_DIR / "model.pkl")


@st.cache_data
def load_metrics() -> dict:
    with open(MODELS_DIR / "metrics.json", encoding="utf-8") as f:
        return json.load(f)


@st.cache_data
def load_typical() -> pd.DataFrame | None:
    """The usual weather per city and month (made by `python src/explain.py`); None if it's missing."""
    path = MODELS_DIR / "typical.csv"
    return explain.load_typical(path) if path.exists() else None


@st.cache_data(ttl=3600, show_spinner=False)
def fetch_recent_days(latitude: float, longitude: float) -> pd.DataFrame:
    """Today + the 3 days before, in the city's own timezone (answers are kept for 1 hour).

    Raises an error if the API fails; errors are never cached, so the next click tries again.
    """
    params = {
        "latitude": latitude,
        "longitude": longitude,
        "daily": ",".join(DAILY_VARS),  # the same 20 variables the model was trained on
        "timezone": "auto",
        "past_days": 3,
        "forecast_days": 1,
    }
    response = requests.get(FORECAST_URL, params=params, timeout=15)
    response.raise_for_status()
    return pd.DataFrame(response.json()["daily"]).rename(columns={"time": "date"})


def web_file(name: str) -> str:
    return (WEB / name).read_text(encoding="utf-8")


# ---------- Prediction ----------

def predict(city: pd.Series) -> dict:
    days = fetch_recent_days(float(city["latitude"]), float(city["longitude"]))
    days = days.assign(city=city["name"], climate_zone=city["climate_zone"], latitude=city["latitude"])
    rows = build_features(days)  # same code as training; keeps the days that have 2 days of history

    usable = rows[FEATURES].notna().all(axis=1) & (rows["weather_code"] != "<NA>")
    if not usable.any():
        raise MissingData
    row = rows[usable].iloc[[-1]]  # today if complete, otherwise yesterday
    chance = float(load_model().predict_proba(row[FEATURES])[0, 1])
    return {
        "chance": chance,
        "day": row.iloc[0],
        "is_today": row["date"].iloc[0] == rows["date"].iloc[-1],
        "target_date": row["date"].iloc[0] + timedelta(days=1),
    }


def verdict(percent: int, day_word: str) -> tuple[str, str]:
    """Wording from APP-CONTEXT -> Voice. Returns (verdict, advice)."""
    if percent >= 70:
        return f"Rain is likely {day_word}.", "Take an umbrella."
    if percent >= 40:
        return f"It might rain {day_word}.", "Pack a light jacket."
    return f"Probably dry {day_word}.", ""


# ---------- Pieces of the page ----------

def gauge_svg(percent: int | None) -> str:
    """Flat rain gauge, the fallback when a browser can't show the 3D one (PLAN D19, D21)."""
    ink, line, water = "#5B6770", "#C9D3DA", "#2F7FD1"
    top, bottom = 40, 228                      # y of 100% and 0% on the scale
    level = lambda p: bottom - (bottom - top) * p / 100

    ticks = []
    for p in range(10, 101, 10):
        y = level(p)
        if p in (40, 70):                      # the verdict thresholds get a label
            ticks.append(f'<line x1="27" y1="{y}" x2="36" y2="{y}" stroke="{ink}" stroke-width="1.25"/>'
                         f'<text x="24" y="{y + 3.5}" text-anchor="end" font-size="11" fill="{ink}">{p}%</text>')
        else:
            ticks.append(f'<line x1="31" y1="{y}" x2="36" y2="{y}" stroke="{line}" stroke-width="1"/>')

    fill = ""
    if percent:
        y = level(percent)
        fill = (f'<g clip-path="url(#wy-tube)"><rect x="38" y="{y}" width="36" height="{232 - y}" fill="{water}"/>'
                f'<line x1="38" y1="{y + 0.75}" x2="74" y2="{y + 0.75}" stroke="#FFFFFF" stroke-opacity="0.45" '
                f'stroke-width="1.5"/></g>')

    label = f"{percent} percent chance of rain" if percent is not None else "Empty rain gauge"
    return f"""<svg width="104" height="244" viewBox="0 0 104 244" role="img" aria-label="{label}">
  <defs><clipPath id="wy-tube"><path d="M39.5 34 V224 Q39.5 230.5 46 230.5 H66 Q72.5 230.5 72.5 224 V34 Z"/></clipPath></defs>
  <path d="M38 34 V224 Q38 232 46 232 H66 Q74 232 74 224 V34" fill="#FFFFFF" fill-opacity="0.55"/>
  {fill}
  <path d="M38 34 V224 Q38 232 46 232 H66 Q74 232 74 224 V34" fill="none" stroke="{ink}" stroke-width="1.5"/>
  <path d="M22 12 H90 L74 34 H38 Z" fill="#FFFFFF" fill-opacity="0.55" stroke="{ink}" stroke-width="1.5" stroke-linejoin="round"/>
  {''.join(ticks)}
</svg>"""


def show_gauge(percent: int | None) -> None:
    """The 3D gauge runs in its own frame (Three.js); only our own numbers go into it."""
    page = (web_file("gauge.html")
            .replace("__CONFIG__", json.dumps({"percent": percent,
                                               "skyDark": percent is not None and percent >= 58}))
            .replace("__FALLBACK__", gauge_svg(percent)))
    alt = f"Rain gauge: {percent} percent chance of rain" if percent is not None else "Empty rain gauge"
    st.iframe(page, height=520, alt=alt)


def result_html(city: str | None, result: dict | None) -> str:
    """Large text that sits on the sky (class wy-sky-text: sky.js keeps the sky behind it readable)."""
    if result is None:
        return '<p class="wy-empty wy-sky-text">Pick a city to see tomorrow\'s chance of rain.</p>'

    percent = round(result["chance"] * 100)
    day_word = "tomorrow" if result["is_today"] else "today"
    title, advice = verdict(percent, day_word)
    when = result["target_date"]
    advice_html = f'<p class="wy-advice wy-sky-text">{advice}</p>' if advice else ""
    return (f'<p class="wy-percent wy-sky-text"><span class="wy-count" style="--wy-to:{percent}" aria-hidden="true">'
            f'</span><span aria-hidden="true">%</span><span class="wy-sr">{percent}%</span></p>'
            f'<p class="wy-for wy-sky-text">chance of rain in {escape(city)} on <span style="white-space:nowrap">{when:%a} {when.day} {when:%b}</span></p>'
            f'<h2 class="wy-verdict wy-sky-text">{title}</h2>{advice_html}')


def show_today(city: str, result: dict) -> None:
    day = result["day"]
    when = "Today" if result["is_today"] else "Yesterday"
    note = ("Today's numbers include the forecast for the rest of the day." if result["is_today"]
            else f"Today's data for {escape(city)} isn't complete yet. Showing yesterday's prediction.")
    st.html(f'<h2 class="wy-h2">{when} in {escape(city)}</h2><p class="wy-note">{note}</p>')
    rain, last3, wind, temp = st.columns(4)
    rain.metric("Rain", f"{day['precipitation_sum']:.1f} mm")
    last3.metric("Last 3 days", f"{day['rain_3day_total']:.1f} mm")
    wind.metric("Wind", f"{day['wind_speed_10m_max']:.0f} km/h")
    temp.metric("Max temp", f"{day['temperature_2m_max']:.0f} °C")


TOP_SIGNALS = 8  # bars in "What Weathery looks at"


def top_signals() -> list[tuple[str, float]]:
    """The weather signals the model relies on most (permutation importance saved by 03_model.ipynb).

    Signals without plain words in explain.SIGNALS (the city itself) are left out, and wind
    direction (stored as two numbers) shows once.
    """
    rows, names = [], set()
    for item in load_metrics()["top_features"]:
        signal = explain.SIGNALS.get(item["feature"])
        if signal and signal.name not in names:
            rows.append((item["feature"], item["auc_drop"]))
            names.add(signal.name)
    return rows[:TOP_SIGNALS]


def why_html(city: str, result: dict, why: "explain.Why | None", n_cities: int) -> str:
    """The panel: the model's top signals as bars, today vs usual on each row, then why this %.

    With no usual values (why is None) the bars still show, without "usually" and the "Why" block.
    """
    day = result["day"]
    day_word = "today" if result["is_today"] else "yesterday"
    signals = top_signals()
    top_feature, top_weight = signals[0]
    top_name = explain.SIGNALS[top_feature].name.format(day=day_word).lower()
    reasons = why.reasons if why else []
    tag = "↑ pushed it up" if why and why.move > 0 else "↓ pulled it down"

    rows = []
    for i, (feature, weight) in enumerate(signals):
        signal = explain.SIGNALS[feature]
        # blue only if its group moved the chance most AND its own value differs from usual
        is_key = explain.GROUP_OF.get(feature) in reasons and explain.differs(feature, day, why.usual)
        share = weight / top_weight
        usual_text = explain.show(feature, why.usual) if why else ""
        if feature.startswith("wind_dir"):
            usual_text = usual_text.removeprefix("from the ")  # "usually south-east": shorter, still clear
        usual = f'<span class="wy-sig-usual">usually {escape(usual_text)}</span>' if why else ""
        tag_html = f'<span class="wy-sig-tag">{tag if is_key else ""}</span>'
        relies = ("Weathery relies on this signal more than on any other." if i == 0 else
                  f"Weathery relies on it about {round(share * 20) * 5}% as much as on {top_name}.")
        rows.append(
            f'<details class="wy-sig{" is-key" if is_key else ""}" style="--w:{share * 100:.1f}%">'
            f'<summary><span class="wy-sig-name">{escape(signal.name.format(day=day_word))}</span>'
            f'<span class="wy-sig-bar" aria-hidden="true"><span></span></span>'
            f'<span class="wy-sig-val"><b>{escape(explain.show(feature, day))}</b>{usual}</span>'
            f'{tag_html}</summary>'
            f'<p>{escape(signal.why)} {relies}</p></details>')

    intro = f"The weather signals Weathery relies on most, over all {n_cities} cities, longest bar first."
    if reasons:
        intro += f" The blue ones moved {escape(city)}'s chance most {day_word}."
    intro += " Open a row to see why it matters."
    html = (f'<section class="wy-why"><h2 class="wy-h2">What Weathery looks at</h2>'
            f'<p class="wy-note">{intro}</p><div class="wy-sig-list">{"".join(rows)}</div>')

    if why:
        today, normal = round(why.chance * 100), round(why.normal * 100)
        low, high = sorted((normal, today))
        month = day["date"].strftime("%B")
        when = day_word.capitalize()
        html += (
            f'<h3 class="wy-h3">Why {today}%?</h3>'
            f'<div class="wy-track wy-{"up" if today >= normal else "down"}" '
            f'style="--from:{normal};--to:{today};--lo:{low};--len:{high - low}" role="img" '
            f'aria-label="A normal {month} day: {normal}%. {when}: {today}%.">'
            f'<span class="wy-track-seg"></span>'
            f'<span class="wy-dot wy-dot-normal"><span class="wy-dot-label">'
            f'A normal {month} day: {normal}%</span></span>'
            f'<span class="wy-dot wy-dot-today"><span class="wy-dot-label">'
            f'{when}: {today}%</span></span></div>'
            f'<p class="wy-why-text">{escape(explain.why_sentence(why, day, city, day_word))}</p>')
    return html + "</section>"


def show_why(city: str, result: dict, n_cities: int) -> None:
    why = None
    typical = load_typical()
    if typical is not None:
        try:
            why = explain.explain(load_model(), result["day"], typical)
        except KeyError:  # no usual values for this city and month: show the bars only
            logging.warning("No usual weather for %s in month %s", city, result["day"]["month"])
    st.html(why_html(city, result, why, n_cities))


def show_how_sure() -> None:
    m = load_metrics()
    dry, maybe, likely = m["verdict_bands"]  # saved in this order by 03_model.ipynb
    with st.expander("How sure is this?"):
        st.markdown(f"Weathery learned from {m['train']['period']} weather, then was tested on "
                    f"{m['test']['days']:,} days from {m['test']['period']} that it had never seen.")
        st.markdown(
            "| When Weathery said | It rained on |\n|---|---|\n"
            f"| 70% or more | {likely['actually_rained']:.0%} of those days |\n"
            f"| 40–69% | {maybe['actually_rained']:.0%} of those days |\n"
            f"| under 40% | {dry['actually_rained']:.0%} of those days |"
        )
        st.markdown(f"It ranks rainy days above dry ones with a score of {m['test_scores']['ROC-AUC']:.2f} "
                    f"(ROC-AUC: 0.5 is a coin flip, 1 is perfect). The simple rule \"tomorrow will be like "
                    f"today\" scores {m['rule_scores']['ROC-AUC']:.2f}.")
        st.markdown("It's a learning project, not an official forecast. It learned from a weather model's "
                    "reconstruction of the past (ERA5), not from rain-gauge readings, and it only knows "
                    "these 18 cities.")


def sky_config(result: dict | None, failed: bool) -> dict:
    """What the sky should show: the calm empty sky, this result's weather, or no change on an error."""
    if failed:
        return {"state": "keep"}
    if result is None:
        return {"state": "empty"}
    day = result["day"]
    return {"state": "result", "p": round(result["chance"] * 100) / 100,  # same rounding as the % shown
            "windDir": float(day["wind_direction_10m_dominant"]), "windSpeed": float(day["wind_speed_10m_max"])}


# ---------- The page ----------

st.html(f"<style>{web_file('style.css')}</style>")
# The sky engine: one script that lives on the page (JavaScript is allowed here on purpose, PLAN D21).
# Its text never changes, so Streamlit runs it once per visit; the last line of the page steers it.
st.html(f"<script>{web_file('sky.js')}</script>", unsafe_allow_javascript=True)
cities = load_cities()

with st.container(key="sky"):
    st.html('<p class="wy-wordmark wy-sky-text">Weathery</p>')
    text_col, gauge_col = st.columns([1.3, 1], gap="large", vertical_alignment="center")
    with text_col:
        st.html('<h1 class="wy-h1 wy-sky-text">Will it rain tomorrow?</h1>')
        with st.form("check", border=False):
            pick, go = st.columns([3, 2], vertical_alignment="bottom")
            choice = pick.selectbox("City", cities["name"], index=None, placeholder="Choose a city",
                                    label_visibility="collapsed")
            if go.form_submit_button("Check tomorrow", type="primary", width="stretch"):
                st.session_state["city"] = choice  # remembered between reruns

        city_name = st.session_state.get("city")
        result, failed = None, False
        if city_name:
            city = cities.loc[cities["name"] == city_name].iloc[0]
            try:
                with st.spinner(f"Checking the sky over {city_name}…"):
                    result = predict(city)
            except MissingData:
                failed = True
                st.warning(f"Weather data for {city_name} isn't available right now. Try again later.")
            except (requests.RequestException, KeyError, ValueError):
                failed = True
                logging.exception("Forecast request failed for %s", city_name)
                st.error("Can't reach the weather service right now. Try again in a minute.")
        if not failed:
            st.html(result_html(city_name, result))

    if not failed:  # on an error the gauge stays hidden
        with gauge_col, st.container(key="gauge"):
            show_gauge(round(result["chance"] * 100) if result else None)

with st.container(key="ground"):
    if result is not None:
        show_today(city_name, result)
        show_why(city_name, result, len(cities))
    show_how_sure()
    st.html('<p class="wy-footer">Weather data by <a href="https://open-meteo.com/">Open-Meteo.com</a><br>'
            'A learning project, not an official forecast.</p>')

# Tell the sky what to show (the calm empty sky, this result's weather, or no change on an error).
st.html(f"<script>window.weatherySky && window.weatherySky.set({json.dumps(sky_config(result, failed))});</script>",
        unsafe_allow_javascript=True)
