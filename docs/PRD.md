# Smart Expense Tracker: product requirements

Status: draft for v2.0 · Owner: Aayush Modi · Last updated: 2026-12-26

## One line

A private expense tracker for your phone: your data stays on your device, you can split
costs with friends without an account, and it shows plainly where your money goes. The
desktop app, which came first, is for reports and a closer look.

## Background

The current app (Python, Tkinter, SQLite) has many features: entry and editing,
charts, budgets, currency conversion, receipt OCR, PDF/Excel export, anomaly alerts,
subscriptions, debt payoff, and a TensorFlow LSTM forecast. The README calls it
"Production Ready" with "40+ working features", but there are no tests, the CI only
checks syntax, the LSTM runs with as little as two months of data, and databases and
compiled files are committed. Version 2 keeps the useful features, proves them with
tests, and ships an installable download.

## Who it is for

| Persona | Need | Success |
| --- | --- | --- |
| Student or early-career professional | Track spending without handing bank data to a cloud app | Installs in a minute, adds expenses quickly, sees monthly totals by category |
| Privacy-minded user | Local-only data, easy export | Data in one local file; export to CSV/Excel any time |
| Reviewer (recruiter or engineer) | Judge code quality without installing | README with a 20-second GIF, screenshots, test results and a clear module map |

## Goals (v2.0)

1. Download and run: a Windows installer and a macOS app from GitHub Releases; no
   Python needed.
2. Core flows solid and tested: add, edit, delete, search, categories, monthly
   budgets, charts, CSV/Excel import and export, PDF report.
3. Honest insights: forecasts only when there is enough history (at least 12 months),
   with the method and its error shown; anomalies explained in words.
4. A web app that works on a phone, for splitting costs with friends without an account
   (added 2026-12-25; a web version was a non-goal before).
5. First run opens with clearly marked sample data that can be cleared in one click.

## Non-goals

- Cloud sync, bank connections, accounts.
- Deep learning. Simple, explainable methods only, unless an evaluation shows a clear gain.

## User stories

- As a user, I add an expense in under 10 seconds with keyboard only.
- As a user, I set a monthly budget per category and see how much is left.
- As a user, I import a CSV from my bank and map its columns once.
- As a user, I see next month's estimate only when I have a year of data, with a
  range and the method name.
- As a user, I export everything and delete everything.

## The 60-second path (reviewer)

README first screen: one-line pitch, GIF of adding an expense and seeing the chart,
"Download for Windows / macOS" buttons, and a link to the test results.

## Scope

Must (P0): the core flows above, sample data, export and delete, installers, tests.
Should (P1): receipt OCR as an optional add-on (needs Tesseract), currency conversion
with cached rates and a clear "rates from <date>" label.
Could (P2): debt payoff planner, subscription detection (kept if tested, else removed).

## Success metrics

- Tests: the database, budgets, import/export, forecasting and anomaly modules are
  covered by unit tests; CI fails on any test or lint failure.
- Forecast honesty: a backtest on a synthetic 3-year dataset reports error for the
  chosen method against a "same as last year's month" baseline. The numbers go in the
  README only after the script produces them.
- Install: a clean Windows machine runs the release in under a minute (manual check
  recorded per release).

## Open questions

- The 11 rows in the committed databases are test data (owner, 2026-11-28): remove
  them normally.
