# Product

<!-- impeccable:product-schema 1 -->

Short product record for the design tools. The full source of truth is `contexts/APP-CONTEXT-weathery.md` (what Weathery is, its voice) and `contexts/PLAN-weathery.md` (status and decisions); when they disagree, those files win.

## Platform

web

## Users

- Everyday person deciding in the evening: umbrella or not, laundry outside or not, bike or bus.
- 4Geeks reviewer checking a full ML pipeline that is deployed and explained.
- Recruiter looking for proof the author can ship ML end to end.

## Product Purpose

Weathery answers one question: will it rain tomorrow in this city? It shows a verdict and a % chance from a model trained on 10 years of daily weather for 18 cities. Success: the answer is readable in seconds, and the % can be trusted (when it says 70%+, it rained on 84% of those test days).

## Positioning

One question, one honest number. Instead of a wall of forecast icons, Weathery gives a calibrated chance from a model the visitor can inspect ("How sure is this?").

## Operating Context

A Streamlit web app (Python). Pick a city from a list, press "Check tomorrow", and the app fetches today and the last 3 days from the Open-Meteo forecast API and runs the saved model. Shown in a class presentation and as a portfolio link.

## Capabilities and Constraints

- 18 cities only, 1 day ahead, rain yes/no at ≥ 1 mm. No hourly forecasts or rain amounts.
- Built in Streamlit: standard Streamlit widgets for the controls; custom HTML, CSS and JavaScript only where Streamlit allows them.
- Live data from Open-Meteo, no API key. The credit "Weather data by Open-Meteo.com" must stay on the page.
- A learning project, not an official forecast. The app says so.

## Brand Commitments

- Name: Weathery.
- Voice: plain, calm, a bit friendly, like a neighbour who checks the sky. The verdict wording, the "Check tomorrow" button and the error messages are fixed in `contexts/APP-CONTEXT-weathery.md`.

## Evidence on Hand

- Real model scores in `models/metrics.json` (test ROC-AUC 0.854, calibration per verdict band).
- No users, testimonials or press exist; none may be invented.

## Product Principles

- Answer first: the verdict and the % come before any detail.
- Honest numbers: never round a % into certainty; say what the model can't know.
- Plain words over ML jargon on the main page; the details live behind "How sure is this?".

## Accessibility & Inclusion

WCAG 2.2 AA: text contrast, keyboard use, visible focus, reduced motion respected. No flashing faster than 3 times a second.
