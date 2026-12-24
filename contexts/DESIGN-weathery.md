# DESIGN — Weathery: page structure + web design

> Read this before any step that touches the app's look or layout (P2-S2, P2-S3, P2-S4).
> Redesign (D20, P2-S4 pulled forward): "tomorrow's sky". Built with the impeccable, taste-skill and frontend-design plugins, on a direction Miguel pinned himself.
> **Updated:** 2026-12-24 (reconciled with the build after the impeccable finish review)

## 1. Design brief
- **Subject:** tomorrow's sky over one city.
- **Audience:** anyone deciding "umbrella or not" tonight, plus reviewers watching a 5-min demo.
- **Primary job:** answer one question in under 3 seconds.
- **The idea:** the page *is* tomorrow's sky. The model's % becomes the weather you look at: light blue with sun at low chances, clouds gathering as it climbs, a dark storm with rain and lightning at 70%+. A glass **rain gauge** stands in that sky, in real 3D, and fills to the %.
- **Only Weathery has this:** the clouds and the rain drift with the city's real wind today (`wind_direction_10m_dominant`, `wind_speed_10m_max` from the same API call).
- **Mode:** a working tool first (pick a city, read the answer). The sky and the gauge are the one signature move; the controls stay standard Streamlit widgets.

## 2. Tokens

**Sky (drawn live, never a flat background)**
| Name | Hex | Use |
|---|---|---|
| Clear zenith → horizon | `#8FC8EE` → `#D8EEFB` | Sky at low % (sun visible) |
| Overcast | soft greys between | Sky around 40–60% |
| Storm zenith → horizon | `#2A333D` → `#46505B` | Sky at high % (rain, lightning) |
| Storm clouds | bodies `#0F1318`–`#363D47`, lit tops `#8C96A3`, deck through the gaps `#545F6B` | Separate heavy masses from about 60% |

**Ground and accent**
| Name | Hex | Use |
|---|---|---|
| Ground | `#13222D` | Solid band under the sky: details, footer |
| Ground raised | `#1D3140` | Inputs, expander, table on the ground |
| Ground text | `#EEF3F6` | Text on the ground |
| Ground muted | `#A9B7C1` | Captions on the ground |
| Oilskin yellow | `#F5C518` | The rain-jacket accent: the button, the focus ring, the gauge rim. Dark text on it (10.7:1) |
| Sky ink (light skies) | `#0B1A24` | Large text on light skies (below 58%) |
| Sky ink (dark skies) | `#FFFFFF` | Large text on dark skies (58% and up: where the bare sky is mid-grey, measured) |
| Gauge water | `#2F7FD1` | Water in the 3D gauge |

**Type**
- One family: **Archivo** (Google Fonts, variable width 62–125%). Replaces IBM Plex Sans, which reads as a default.
- Display: expanded width (125%), weight 700–800, tracking −0.02em. Body: normal width, 400/600.
- Sizes (desktop): wordmark 24px · headline 48–96px · % 72–96px · "chance of rain in …" 24px/600 · verdict 28–40px · advice 24px · ground heading 28px · numbers 30px · body 16–18px · notes 15px (ground only). Display never above 6rem; phones step each one down.
- The "chance of rain in … on Thu 24 Dec" line wraps balanced and never splits the date.
- Only large text (≥ 24px, or ≥ 19px bold) sits on the sky; all small text sits on the ground.
- Sentence case everywhere. No eyebrows, no all-caps labels, no highlighted words.

**Motion**
- One authored moment: on a result the sky blends to the new weather (2.5s), the gauge's camera swings in (1.8s) while the water rises (2.2s) and the % counts up with it.
- The gauge's moment starts when the whole tube is on screen (75% of it visible). On desktop that is at once; on a phone it waits in its starting pose until you scroll to it.
- Idle: clouds drift with the wind, rain falls, lightning strikes (only ≥ 70%), the water surface ripples. Nothing else moves.
- Reduced motion: still sky, no rain movement, no lightning, the gauge shows its final state, the % appears without counting.

## 3. Check against generic defaults
| First idea | Why it's generic | Changed to |
|---|---|---|
| Weather icon + big number in a card | Every weather app | The whole page is the weather; no icons |
| Gradient background as decoration | AI-page tell | The sky is a drawn picture of the result, not ornament |
| Flat SVG gauge | Fine, forgettable | Glass gauge in 3D, filling as the sky changes |
| IBM Plex Sans | Overused default | Archivo, expanded for display |
| Glass panels over the sky for text | Glassmorphism kit | Large text straight on the sky, small text on a solid ground |

## 4. Page structure

**Pages** (Streamlit multipage, sidebar navigation)
1. **Forecast** (`app.py`): the product.
2. **How it works** (`pages/how_it_works.py`, P2-S3): the data and model story. Doubles as the presentation demo.

**Forecast page: desktop**
```
┌──────────────────────── sky (fixed, full screen) ───────────────────────┐
│ Weathery                                              ☀ sun at low %   │
│ Will it rain tomorrow?   (h1)                          ┌──┐            │
│ [ Seattle             ▾ ][ Check tomorrow ]           │  │ 3D gauge   │
│ 73%   (counts up with the water)                       │▓▓│ drag turns │
│ chance of rain in Seattle on Thu 24 Dec                │▓▓│ it         │
│ Rain is likely tomorrow.   Take an umbrella.           └──┘            │
╞═══════════════ ground (solid, scrolls up over the sky) ═════════════════╡
│ Today in Seattle: Rain · Last 3 days · Wind · Max temp; partial-day note│
│ ▸ How sure is this?                                                     │
│ Weather data by Open-Meteo.com · A learning project, not an official    │
│ forecast.                                                               │
└─────────────────────────────────────────────────────────────────────────┘
```
**Forecast page: mobile:** stacked: headline, picker (the button goes under the picker below 1100px wide), %, chance line, verdict, advice, then the gauge, then the ground. Today's numbers go 2 × 2.

**The ground** always shows "How sure is this?" and the footer, also before a check. Today's numbers are a plain row of 4 (no cards); the "How sure" text stops at 68 characters a line and its table uses aligned figures.

**How the % maps to the sky** (p from 0 to 1, continuous)
- Cloud cover ≈ 5% → 95%. Darkness from p 0.35, full at 0.85. The sun fades from 0.42 and is gone by 0.56; it sits in the top-right corner, clear of the gauge's funnel, and is the brightest thing in the sky (its halo blends in, never brighter than the disc).
- Clouds: soft fair-weather clouds gather up to about 50%. From 50% to 76% they turn into storm clouds: separate heavy bodies with dark bases and lit tops, a paler deck showing through the gaps.
- Text turns white at p ≥ 0.58. Behind each block of large text the shader keeps the sky dark enough (white text) or light enough (dark text), with a soft 96px edge. Away from the switch it holds 4.5:1; within ±0.03 of it, only the large-text floor (3.5:1 with margin), which the bare mid-grey sky already meets, so no box shows.
- Rain streaks from 0.55 (drizzle) to heavy at 0.95, slanted by the wind.
- Lightning at p ≥ 0.70: a strike every ~9s at 0.70 down to ~4s at 0.95; each strike ≤ 2 flickers; strikes ≥ 3s apart; flash brightness capped.
- Empty state: a calm, partly cloudy sky (the p ≈ 0.30 look).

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
| Piece | How | Note |
|---|---|---|
| Theme | `.streamlit/config.toml` `[theme]`, dark base | Ground colours, yellow primary, Archivo |
| Page styles | `src/web/style.css` via `st.html("<style>")` | Relies on Streamlit class names, so Streamlit is pinned to 1.69.x (D22) |
| Sky | `src/web/sky.js` via `st.html(..., unsafe_allow_javascript=True)` | WebGL clouds + 2D rain and bolts; lives on `window`, so it morphs between cities (D21) |
| Rain gauge | `src/web/gauge.html` via `st.iframe` | Three.js 0.188.0 pinned from jsDelivr; falls back to the SVG gauge (D21). Scale marks at 40% and 70% (the verdict lines), drawn at Archivo's true width, in the sky's ink (white from 58%) |
| City picker | `selectbox` + `form_submit_button` in a `form` | Button text: "Check tomorrow" |
| Verdict + % | HTML in the sky container | Wording from APP-CONTEXT → Voice |
| Today's numbers | `st.columns` + `st.metric` on the ground | 4 values max, a plain row (2 × 2 on phones) |
| Explanations | `st.expander` on the ground | "How sure is this?" |
| Loading | `st.spinner` | "Checking the sky over Lisbon…" |

## 6. States
| State | Sky | What the user sees |
|---|---|---|
| Empty (first load) | Calm, partly cloudy | Headline, picker, "Pick a city to see tomorrow's chance of rain.", empty gauge; "How sure is this?" on the ground |
| Loading | Previous sky | Spinner text "Checking the sky over Lisbon…" |
| Result | Blends to the %'s weather | Gauge fills, % counts up, verdict, then today's numbers on the ground |
| API error | Previous sky | "Can't reach the weather service right now. Try again in a minute." Gauge hidden. |
| Missing data for a day | Result sky | "Today's data for Lisbon isn't complete yet. Showing yesterday's prediction." on the ground |
| No WebGL / 3D library offline | Flat sky colour for the % | The flat SVG gauge |

## 7. Accessibility floor
- Contrast: large text on the sky ≥ 3:1, text on the ground ≥ 4.5:1. Measured on screenshots at 12 states (empty, 2–95%): 4.6:1 or more everywhere except next to the 58% switch, where the lowest is 3.5:1.
- Lightning: never more than 2 flashes in a second (WCAG limit is 3); none with reduced motion.
- Never colour only: the verdict is always written in words and the % is always printed as text.
- The sky canvas is hidden from screen readers; the gauge iframe has a text alternative ("Rain gauge: 73 percent chance of rain").
- Keyboard focus: a yellow ring, visible on both the sky and the ground.

## 8. Using Claude Code design skills
| When | Skill / plugin | Ask it to |
|---|---|---|
| P2-S3 How it works page | `dataviz` | "Style these 3 charts with the Weathery palette." |
| Any later UI change | `impeccable` (critique / audit / polish) | "Critique the running app against DESIGN-weathery.md. List fixes by impact." |
- **Rule:** the skills follow this file, not the other way round. If a skill suggests a different direction, update this file first and log it in the PLAN Decision Log.
