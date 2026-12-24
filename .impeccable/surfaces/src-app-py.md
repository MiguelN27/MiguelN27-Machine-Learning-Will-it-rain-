---
version: 1
slug: "src-app-py"
primary_target: "src/app.py"
related_targets: ["src/web/style.css","src/web/sky.js","src/web/gauge.html"]
---

# Forecast page (src/app.py)

Scope: the Weathery Forecast page, one screen. Visitor mode: Operate (pick a city, read tomorrow's chance of rain), with the sky and the 3D gauge as the one signature move. Audience: anyone deciding "umbrella or not" tonight, plus reviewers watching a 5-minute class demo. Constraints: Streamlit 1.69 widgets for controls; custom HTML/CSS/JS only where Streamlit allows; Open-Meteo credit stays; verdict wording fixed by contexts/APP-CONTEXT-weathery.md.

## Direction contract

THESIS: The page is tomorrow's sky over the chosen city. The model's chance becomes the weather you look at, and a glass rain gauge stands in that sky filling to the %. It refuses the weather-app card grid of an icon and a number.

OWN-WORLD: A live WebGL sky: clear #8FC8EE to #D8EEFB with sun at low chances, soft overcast greys in the middle, storm slate #2A333D to #46505B with rain streaks and lightning at 70%+. A solid ground band #13222D with raised #1D3140 and text #EEF3F6. Oilskin yellow #F5C518 is the only accent. Archivo expanded 800 for display, normal width for text.

STORY: The visitor picks a city and presses Check tomorrow. The sky morphs to that chance's weather, the gauge camera swings in as the water rises and the % counts up, the verdict says what to do, and the ground band below gives today's numbers and "How sure is this?".

FIRST VIEWPORT: Full-bleed sky. Wordmark top-left at 24px. h1 "Will it rain tomorrow?" in two lines (about 86px) in the left column, with the picker and the yellow button under it. Then the % at 96px, "chance of rain in <city> on <date>" at 24px, the verdict at 40px and the advice at 24px. The 3D gauge fills the right column, about 560px tall. The ground starts below the fold.

FORM: Miguel's own pinned direction (sky mapped to probability plus a real 3D gauge), so no list position. seed:8c7806066ef1196f (rolled for the record after the build; Miguel's pinned direction stands, so the dealt structures and challengers were not used). Signature interaction: the sky morph and gauge fill on "Check tomorrow", one orchestrated 2.2-2.5s ease; idle clouds and rain drift with the city's real wind.

FINISH: unreviewed and undocumented is unfinished; this build ends with the finish review, the verdict, DESIGN.md, and every shipping raster carrying its provenance
