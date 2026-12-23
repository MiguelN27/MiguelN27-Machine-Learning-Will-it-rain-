# WEB FUNDAMENTALS — what you need for Weathery

> Read when a step touches the internet: calling the API (P0-S2, P1-S1, P1-S7), the app (P1-S7), or deploying (P3-S1).
> Each topic: **What it is → Where it shows up in Weathery → Rule of thumb.** No code, just the ideas.
> **Updated:** 2026-12-20

## 1. Client and server
- **What:** A client asks, a server answers. Your browser is a client; a website is a server.
- **In Weathery:** Two conversations happen.
  1. Your Python script (client) → Open-Meteo (server): "give me Lisbon's weather".
  2. A visitor's browser (client) → your Streamlit app (server): "show me the page".
- **Rule:** Always ask "who is asking whom?" when something breaks.

## 2. HTTP: requests and responses
- **What:** The language clients and servers speak. A request has a **method** (GET = read, POST = send), a **URL**, and optional headers. A response has a **status code** and a **body**.
- **Status codes you'll meet:**
  | Code | Means | Your move |
  |---|---|---|
  | 200 | OK | Read the body |
  | 400 | Your request is wrong (bad parameter) | Fix the URL |
  | 404 | Address doesn't exist | Check the endpoint |
  | 429 | Too many requests | Slow down, wait, retry |
  | 500/503 | Server problem | Retry later, show a friendly error |
- **In Weathery:** Every Open-Meteo call is a GET. The app must handle non-200 answers (see DESIGN → States).
- **Rule:** Check the status code before trusting the body.

## 3. URLs and query parameters
- **What:** A URL = address + options. Everything after `?` is `key=value` pairs joined by `&`.
- **Example (read it, don't memorize it):**
  `https://archive-api.open-meteo.com/v1/archive?latitude=38.72&longitude=-9.14&start_date=2015-01-01&end_date=2024-12-31&daily=precipitation_sum,temperature_2m_max&timezone=auto`
  - address = which service · latitude/longitude = where · start/end = when · daily = which columns · timezone = whose midnight.
- **In Weathery:** P0-S2 is about learning this by changing one parameter at a time in the browser.
- **Rule:** Paste the URL in a browser first. If it works there, then automate it.

## 4. JSON
- **What:** The text format APIs answer in: nested keys and lists, like a Python dict.
- **In Weathery:** Open-Meteo returns `daily` → a list for each variable, all lined up by `time`. pandas turns that into a table.
- **Rule:** Look at the raw JSON shape before writing code that reads it.

## 5. APIs, limits and terms
- **What:** An API is a door a service opens for programs. It has rules: rate limits (calls per minute/day) and terms of use.
- **In Weathery:** Open-Meteo is free for non-commercial use, no key. Be polite: pause between calls, don't re-download data you already have, credit the source.
- **Rule:** Read the terms page once per project. Cache what you fetched.

## 6. Timezones and dates
- **What:** "Today" depends on where you are. Servers often run in UTC.
- **In Weathery:** The label is "tomorrow in that city". Ask the API for the city's local timezone (`timezone=auto`), or your days will be shifted and the model learns nonsense.
- **Rule:** Store dates as plain dates per city. Decide the timezone once, write it in the PLAN.

## 7. How Streamlit works
- **What:** Streamlit runs your Python script **top to bottom every time the user clicks something**, then sends the result to the browser as a web page.
- **Consequences in Weathery:**
  - Without caching, every click reloads the model and re-calls the API → slow, and wastes API calls.
  - `cache_resource` = keep heavy objects (the model) in memory.
  - `cache_data` = remember results (API answers) for a while (TTL, e.g. 1 hour).
  - `session_state` = remember what this user picked between reruns.
- **Rule:** If it's slow, ask "what is re-running that doesn't need to?"

## 8. Frontend vs backend (and why we skip React)
- **What:** Frontend = what runs in the browser (HTML, CSS, JS). Backend = what runs on the server (Python, model, database).
- **In Weathery:** Streamlit writes the frontend for you from Python. You only control the look through the theme and a few small pieces of HTML (the rain gauge).
- **Trade-off:** less design freedom than React, much faster to ship solo. A FastAPI + React version is a "Later" idea, not MVP.
- **Rule:** Pick the simplest tool that meets the brief. Add complexity only when it earns its place.

## 9. HTML and CSS in 60 seconds
- **HTML:** the structure (headings, paragraphs, images). **CSS:** the look (colors, fonts, spacing). **SVG:** shapes drawn with code (our gauge).
- **In Weathery:** The theme file sets colors and font globally. The gauge is a small SVG. Avoid big custom CSS hacks: they break when Streamlit updates.
- **Rule:** Theme first, small HTML second, CSS hacks last.

## 10. Environments and dependencies
- **What:** A virtual environment (venv) is an isolated box of Python packages. `requirements.txt` is the shopping list to rebuild it anywhere.
- **In Weathery:** The cloud host installs exactly what's in `requirements.txt`. If a package is missing there, the live app crashes even if it works on your laptop.
- **Rule:** Installed something new? Add it to `requirements.txt` in the same commit.

## 11. Git and GitHub
- **What:** Git saves snapshots of your code. GitHub stores them online.
- **In Weathery:** Streamlit Community Cloud deploys straight from your GitHub repo. Push = new version live.
- **Watch out:** Big files (the raw CSVs, maybe the database) don't belong in Git. Keep the model file small, or the deploy is slow.
- **Rule:** Commit after every finished step, with a message that names the step ID (e.g. "P1-S2 load SQLite").

## 12. Deployment and hosting
- **What:** Deploying = running your app on someone else's always-on computer with a public URL.
- **In Weathery:** Community Cloud reads the repo, installs requirements, runs `app.py`, gives you a link. Free apps "sleep" when unused and take a few seconds to wake up.
- **Rule:** Open the live link on your phone before you call it done. Wake it up before the presentation.

## 13. Secrets
- **What:** Passwords and API keys. They never go in the code or in Git.
- **In Weathery:** Open-Meteo needs no key, so MVP has no secrets. If you ever add one, use the host's secrets settings.
- **Rule:** If it would hurt to see it on a public GitHub page, it's a secret.

## Check yourself
1. The app shows old weather for Lisbon. Which Streamlit concept is the likely cause?
   <details><summary>Answer</summary>`cache_data` with a TTL that's too long, so the app reuses an old API answer.</details>
2. Open-Meteo answers 429 during P1-S1. What happened and what do you do?
   <details><summary>Answer</summary>Too many requests. Add pauses between calls, skip cities already downloaded, retry later.</details>
3. The app works locally but crashes on the cloud with "module not found". Why?
   <details><summary>Answer</summary>The package isn't in `requirements.txt`, so the host never installed it.</details>
