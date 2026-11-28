# Smart Expense Tracker: technical requirements

Status: draft for v2.0 · Owner: Aayush Modi · Last updated: 2026-11-28 · Rules: `docs/STANDARDS.md`

## 1. Current state

Python 3.12, Tkinter, SQLite, pandas, matplotlib/seaborn, scikit-learn, TensorFlow,
reportlab, openpyxl. Entry: `main.py` → `src.main`, which relies on `src/__init__.py`
inserting `src/` into `sys.path` so modules can import each other by bare name.

| Area | Problem | Effect |
| --- | --- | --- |
| Tests | No tests; CI runs `py_compile`, pylint with `continue-on-error`, and an import check that needs TensorFlow | CI is green without proving anything |
| Repo | 2 SQLite databases (8 and 3 rows), 21 `.pyc` files and `__pycache__/` committed; `.gitignore` misses both | Possible personal data; noise |
| Code | `advanced_ui.py`, `budget.py`, `export_reporting.py` (40 KB) are never imported; overlap between `export.py`, `import_export.py`, `report.py` and `budget.py`/`budget_manager.py` | Dead and duplicated code |
| Code | `analytics_section.py` is 125 KB in one file; UI and logic mixed | Hard to test and change |
| Code | Imports by bare module name via a `sys.path` hack | Breaks packaging and tooling |
| ML | LSTM forecast on monthly totals from 2 months of data; TensorFlow (~500 MB) required | Meaningless forecast; heavy install |
| ML | `fraud_detection` naming on personal spending | Misleading wording |
| Docs | "Production Ready", "40+ features" without tests | Unbacked claims |
| CI | `actions/checkout@v3`, `setup-python@v4`; 9-job matrix | Slow, outdated |

## 2. Target architecture (v2.0)

```mermaid
flowchart TB
  UI[ui/: Tkinter views only] --> SVC[core/: services, pure Python]
  SVC --> REPO[storage/: SQLite repository, migrations]
  SVC --> INS[insights/: forecasts, anomalies, budgets]
  SVC --> IO[io/: CSV/Excel import-export, PDF report]
  SVC --> FX[fx/: rates with cache and date label]
```

Decisions:

| # | Decision | Why |
| --- | --- | --- |
| 1 | Proper package `src/expense_tracker/` with relative imports; `python -m expense_tracker` and a console script | Packaging, tooling, tests |
| 2 | Split UI from logic; logic has no Tkinter imports | Testable core |
| 3 | Replace the LSTM with seasonal-naive and exponential smoothing (statsmodels or a small own implementation), gated at 12 months of data, chosen by backtest | Honest, light, explainable |
| 4 | Remove TensorFlow; optional extras for OCR (`[ocr]`) | Install drops from hundreds of MB to tens |
| 5 | SQLite file in the user data directory (`platformdirs`), schema migrations with a version table | Data never inside the app folder or the repo |
| 6 | Synthetic sample-data generator instead of committed databases | No personal data in git; good demos |
| 7 | PyInstaller builds in GitHub Actions for Windows and macOS on tag | "Live" means a real download |

## 3. Data model

```text
expenses(id, date, amount_minor INTEGER, currency, category_id, description, created_at, updated_at)
categories(id, name, color, monthly_budget_minor)
fx_rates(base, quote, rate, fetched_at)
schema_version(version)
```

Money is stored as integer minor units (cents/paise) to avoid floating-point errors.

## 4. Testing and CI

- pytest for `core/`, `storage/`, `insights/`, `io/`, `fx/` (network mocked); a small
  Tkinter smoke test that opens and closes the main window under `xvfb` in CI.
- `insights` backtest script: `python -m expense_tracker.insights.backtest` on a
  synthetic 3-year dataset with fixed seed; writes `results/forecast_backtest.csv`.
- CI: ruff, mypy, pytest, pip-audit, gitleaks on Ubuntu; build installers on tag for
  Windows and macOS. One Python version (3.12) for tests.

## 5. Security and privacy

- No network access except currency rates (opt-in, cached, with date shown).
- Export and full delete available; no telemetry.

## 6. Risks

| Risk | Mitigation |
| --- | --- |
| Refactoring a 125 KB UI file breaks features | Write characterisation tests for the logic first, move code in small steps |
| PyInstaller builds flagged by antivirus | Build in CI from source, publish checksums, document how to run from source |
| Removing features users rely on | There are no external users yet; keep removed features in the `v1` tag |
