# DESIGN — Weathery: page structure + web design

> Read this before any step that touches the app's look or layout (P1-S7, P2-S2, P2-S3, P2-S4).
> Built with the `frontend-design` skill's method: subject first, a small token system, then a check against generic defaults.
> **Updated:** 2026-12-20

## 1. Design brief
- **Subject:** tomorrow's sky over one city.
- **Audience:** anyone deciding "umbrella or not" tonight, plus reviewers watching a 5-min demo.
- **Primary job:** answer one question in under 3 seconds.
- **The one memorable thing:** a **rain gauge**. The probability is shown as a measuring cylinder (like a real rain gauge) filled with water up to the %. Everything else stays quiet.

## 2. Tokens

**Color: "after the rain"**
| Name | Hex | Use |
|---|---|---|
| Sky paper | `#EEF2F4` | Page background (cool, not cream) |
| Slate ink | `#22313F` | Main text, headings |
| Wet asphalt | `#5B6770` | Secondary text, captions |
| Cloud line | `#C9D3DA` | Borders, gauge tick marks |
| Gauge water | `#2F6690` | Primary color: gauge fill, buttons, links |
| Dry sun | `#D9A441` | Only on the "Probably dry" verdict |

**Type**
- One family: **IBM Plex Sans** (Google Fonts). Feels like an instrument panel, readable, free.
- Weights: 400 body, 600 headings and verdict. Use tabular numbers for %.
- Scale (≈1.3 ratio): 16 body · 20 section title · 26 page title · 42 verdict.
- Sentence case everywhere. No all-caps labels. No word highlighted in a different color.
- Line length under 75 characters (Streamlit `layout="centered"` does this for you).

**Shape and motion**
- Small radius (≈6 px) on inputs and buttons. Gauge has its own shape, not a card.
- Borders only where they group things. Don't box every section.
- One motion only: the gauge fills when a result appears. Respect reduced-motion (no animation, just the final level).

## 3. Check against generic defaults (done)
| First idea | Why it's generic | Changed to |
|---|---|---|
| Giant "72%" with small label | Default "big number" hero on every dashboard | Verdict sentence + rain gauge |
| Cream background, serif title | Most common AI look | Cool sky-grey + one sans family |
| 3 identical metric cards | SaaS card kit | One plain row of today's numbers, no shadows |
| Blue/sun icons everywhere | Weather-app cliché | No icons in MVP; color only on the verdict |

## 4. Page structure

**Pages** (Streamlit multipage, sidebar navigation)
1. **Forecast** (`app.py`): the product.
2. **How it works** (`pages/how_it_works.py`): the data and model story. Doubles as the presentation demo.

**Forecast page: desktop**
```
┌──────────────────────────────────────────────┐
│ Weathery                                     │
│ Will it rain tomorrow? Pick a city.          │
│                                              │
│ [ City ▼  Lisbon        ] [ Check tomorrow ] │
│                                              │
│   ┌──┐   Rain is likely tomorrow.            │
│   │  │   Take an umbrella.                   │
│   │▓▓│                                       │
│   │▓▓│   72% chance of rain in Lisbon        │
│   │▓▓│   for Mon 21 Dec                      │
│   └──┘                                       │
│  gauge                                       │
│ ──────────────────────────────────────────── │
│ Today in Lisbon                              │
│ Rain 4.2 mm · Last 3 days 11 mm · Wind 28    │
│ km/h · Max temp 16 °C                        │
│ ──────────────────────────────────────────── │
│ ▸ Why this prediction   (Phase 2)            │
│ ▸ How sure is this?  (model accuracy, caveat)│
│                                              │
│ Weather data by Open-Meteo.com · Learning    │
│ project, not an official forecast            │
└──────────────────────────────────────────────┘
```
**Forecast page: mobile:** same order, stacked. Gauge sits above the verdict, city picker and button go full width.

**How it works page**
```
1. The question        one paragraph, plain words
2. The data            18 cities map/list · 10 years · ~65.7k days
3. What we found       2–3 EDA charts max (rain % by month, by city;
                       top correlations)
4. The model           baseline vs final model (F1, ROC-AUC) as a
                       short table + confusion matrix
5. Limits + next steps modelled data, 18 cities only, 1 day ahead
```

## 5. Streamlit building blocks
| Piece | Streamlit element | Note |
|---|---|---|
| Theme | `.streamlit/config.toml` [theme] | Colors + font from tokens above. Check the [theming docs](https://docs.streamlit.io/develop/concepts/configuration/theming) and [font docs](https://docs.streamlit.io/develop/concepts/configuration/theming-customize-fonts) for exact keys |
| City picker | `selectbox` + `button` inside a `form` | Button text: "Check tomorrow" |
| Rain gauge | Small SVG via `st.html`, or an Altair bar chart styled as a cylinder | Must also print the % as text |
| Verdict | Markdown heading | Wording from APP-CONTEXT → Voice |
| Today's numbers | `st.columns` + `st.metric` (no deltas) | 4 values max |
| Explanations | `st.expander` | Keeps the page short |
| Loading | `st.spinner` | "Checking the sky over Lisbon…" |
| Speed | `st.cache_resource` (model), `st.cache_data` (API calls, short TTL) | See WEB-FUNDAMENTALS |

## 6. States
| State | What the user sees |
|---|---|
| Empty (first load) | Picker + "Pick a city to see tomorrow's chance of rain." Empty gauge outline. |
| Loading | Spinner text above, button disabled while it runs |
| Result | Gauge + verdict + today's numbers |
| API error | "Can't reach the weather service right now. Try again in a minute." Gauge hidden. |
| Missing data for a day | "Today's data for Lisbon isn't complete yet. Showing yesterday's prediction." |

## 7. Accessibility floor
- Text contrast ≥ 4.5:1 (Slate ink on Sky paper passes; check Dry sun only as a fill, never as text).
- Never color only: the verdict is always written in words and the % is always printed.
- Native Streamlit widgets give keyboard focus. Don't hide it with custom CSS.
- Gauge has a text alternative ("72 percent chance of rain").

## 8. Using Claude Code design skills
| When | Skill / plugin | Ask it to |
|---|---|---|
| P1-S7 build | `frontend-design` | "Follow contexts/DESIGN-weathery.md tokens and wireframe. Build the Forecast page within Streamlit's limits." |
| P2-S3 How it works page | `dataviz` | "Style these 3 charts with the Weathery palette, accessible in light mode." |
| P2-S4 polish | `impeccable` (critique / audit / polish) | "Critique the running app against DESIGN-weathery.md. List fixes by impact." |
- Check they're installed first: run `/plugins` in Claude Code. If one is missing, the file alone is enough to guide the work.
- **Rule:** the skills follow this file, not the other way round. If a skill suggests a different direction, update this file first and log it in the PLAN Decision Log.
