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
| P0 | Untrack databases, `.pyc`, `__pycache__/`; fix `.gitignore` | No personal data or build junk | `git ls-files` clean |
| P0 | Delete never-imported modules (`advanced_ui`, `budget`, `export_reporting`) after a search for dynamic imports | Dead code | App runs; tests pass |
| P0 | Package layout `src/expense_tracker/`, relative imports, remove the `sys.path` hack, `pyproject.toml` + lockfile | Packaging and tooling | `python -m expense_tracker` runs from a clean venv |
| P0 | Remove TensorFlow | Heavy and unjustified | Fresh install is a fraction of the current size |

## Phase 2: tested core

| P | What | Why | Check |
| --- | --- | --- | --- |
| P0 | Characterisation tests for the current logic before moving it | Safe refactor | Tests pass before and after each move |
| P0 | Split logic out of `analytics_section.py` and `entry_section.py` into `core/` and `insights/` | Testable, smaller files | No file over 600 lines; no Tkinter imports in `core/` |
| P0 | Storage: user data directory, integer money, migrations | Correct and private | Tests for migrations and money rounding |
| P0 | Forecasts: seasonal-naive and exponential smoothing, 12-month gate, backtest script | Honest insight | Backtest CSV; UI hides forecasts under 12 months |
| P0 | Rename "fraud detection" to "unusual spending" with a reason in words | Accurate wording | UI copy review |
| P1 | Optional OCR extra; currency rates with date label and cache | Optional features stay reliable | Tests with network mocked |

## Phase 3: release

| P | What | Why | Check |
| --- | --- | --- | --- |
| P0 | CI: ruff, mypy, pytest, pip-audit, gitleaks, Tkinter smoke test; current action versions | Real gate | Red on failure, green on `main` |
| P0 | Sample-data generator and "Clear sample data" button | Good first run without personal data | Manual first-run check |
| P0 | PyInstaller builds for Windows and macOS on tag, with checksums | "Live" as a download | Release `v2.0.0` installs on a clean machine |
| P0 | README: GIF, screenshots, download buttons, module map, test and backtest results | Honest showcase | Every number links to a file |
| P0 | Portfolio card: "Download" + "Code" | Correct link type | Links work |

## Definition of done

A reviewer downloads the release, runs it without Python, adds an expense and sees
the chart within a minute. CI runs real tests and fails on errors. The README has no
unbacked claims, and forecasts appear only with enough data and a stated error.
