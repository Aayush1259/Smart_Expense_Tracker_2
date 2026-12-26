# Smart Expense Tracker: improvement plan

P0 must, P1 should, P2 could. One phase at a time; nothing pushed or released without
the owner's go-ahead.

## Phase 0: data and honesty (now)

| P | What | Why | Check |
| --- | --- | --- | --- |
| Done | Committed databases hold test data only (owner, 2026-11-28): remove them normally, no history purge | Decides between a normal removal and a history purge | Recorded here |
| Done | Tagged the current state `v1` | Keep every old feature findable | Tag exists |
| Done | README: removed "Production Ready", "40+ features", the unbacked test results and the LSTM claim | Claims must have proof | README review |

## Phase 1: clean up

| P | What | Why | Check |
| --- | --- | --- | --- |
| Done | Untrack databases, `.pyc`, `__pycache__/`; fix `.gitignore` | No personal data or build junk | `git ls-files` clean |
| Done | Delete never-imported modules (`advanced_ui`, `budget`, `export_reporting`) after a search for dynamic imports | Dead code | App runs; tests pass |
| Done | Package layout `src/expense_tracker/`, relative imports, remove the `sys.path` hack, `pyproject.toml` + lockfile | Packaging and tooling | `python -m expense_tracker` runs from a clean venv |
| Done | Remove TensorFlow | Heavy and unjustified | Fresh install is a fraction of the current size |

## Phase 2: tested core

| P | What | Why | Check |
| --- | --- | --- | --- |
| Done | Characterisation tests for the current logic before moving it | Safe refactor | Tests pass before and after each move |
| P0 | Split logic out of `analytics_section.py` and `entry_section.py` into `core/` and `insights/` | Testable, smaller files | No file over 600 lines; no Tkinter imports in `core/` |
| Done | Storage: user data directory, integer money, migrations | Correct and private | Tests for migrations and money rounding |
| Done | Forecasts: seasonal-naive and exponential smoothing, 12-month gate, backtest script | Honest insight | Backtest CSV; UI hides forecasts under 12 months |
| Done | Rename "fraud detection" to "unusual spending" with a reason in words | Accurate wording | UI copy review |
| P1 | Optional OCR extra; currency rates with date label and cache | Optional features stay reliable | Tests with network mocked |

## Phase 3: release

| P | What | Why | Check |
| --- | --- | --- | --- |
| Done | CI: ruff, mypy, pytest, pip-audit, gitleaks, Tkinter smoke test; current action versions | Real gate | Red on failure, green on `main` |
| P0 | Sample-data generator and "Clear sample data" button | Good first run without personal data | Manual first-run check |
| P0 | PyInstaller builds for Windows and macOS on tag, with checksums | "Live" as a download | Release `v2.0.0` installs on a clean machine |
| P0 | README: GIF, screenshots, download buttons, module map, test and backtest results | Honest showcase | Every number links to a file |
| P0 | Portfolio card: "Download" + "Code" | Correct link type | Links work |

## Definition of done

A reviewer downloads the release, runs it without Python, adds an expense and sees
the chart within a minute. CI runs real tests and fails on errors. The README has no
unbacked claims, and forecasts appear only with enough data and a stated error.

## Progress notes (2026-11-28)

- Done: databases, caches and compiled files untracked; dead modules removed; package layout `src/expense_tracker` with relative imports; TensorFlow removed; one data folder per user (fixes Backup and Restore, which pointed at the wrong file); forecasts need 12 months (daily: 90 days); pandas 3 frequency aliases fixed; currency conversion no longer stores amounts at a made-up 1:1 rate or fetches rates at start-up; leap-day date bug and the 1,000,000 limit mismatch fixed; missing `logging` import and `requests`/`plotly` dependencies fixed; 38 tests; CI with lint, tests, audit and secret scan.
- Changed from the plan: money is still stored as decimals (`REAL`) and the forecast is still a linear trend, now gated by history length. Moving to integer money and seasonal methods needs a database migration; it stays in Phase 2.
- Still to do: splitting `analytics_section.py` (2,400 lines), Windows/macOS installers, README GIF.

## Progress notes (2026-12-25)

- Added: a web app in `docs/` with groups, invites, payments and receipt scanning; shared expenses in the desktop app; a category model trained on 13,500 examples and tested on stores it had not seen; one warning rule for both apps.
- Fixed: monthly and yearly charts, subscriptions, health scores and vendor spikes stopped with an error; the theme switch crashed; sample data with old category names was dropped; the newest expenses were not the ones shown.
- CI also runs the web app tests. One test presses every analysis button.
- Audited on 2026-12-26 for security, testing, code and money. Fixed: Quick Add saved nothing, report charts were empty, averages and forecasts counted an unfinished month, the debt planner did not move a cleared payment to the next debt, and old exchange rates could look new.
- The phone app is now the main one. It can be installed from the browser, and invites can be pasted in.
- Still to do: a test on a real Android phone and a real iPhone, splitting `analytics_section.py`, installers, integer money for personal expenses in the desktop app.
