# Smart Expense Tracker

A private desktop expense tracker built with Python and Tkinter. Your data stays in a
local SQLite file; the app adds charts, budgets, exports and plain-language insights.

**Status:** working desktop app, being reworked into v2.0 with automated tests and
installers for Windows and macOS. Plan: [PRD](docs/PRD.md) · [technical design](docs/TRD.md)
· [plan](docs/PLAN.md) · [engineering standards](docs/STANDARDS.md).

## What it does

- **Expenses:** add, edit, delete, search and filter by date; category suggestions
  from the description.
- **Analytics:** spending by category, trends over time, month-to-month comparison.
- **Budgets:** monthly budgets per category with progress.
- **Insights:** unusual-spending alerts with a reason, recurring payments
  (subscriptions), vendor trends, "what if" and savings-goal projections, a debt payoff
  planner.
- **Forecasts:** a simple monthly forecast, plus an experimental LSTM model. Both
  need more history than most users have; v2.0 shows forecasts only with at least 12
  months of data and reports their error.
- **Data:** CSV/Excel import and export, PDF and HTML reports, currency conversion
  with cached exchange rates, and optional receipt OCR (needs Tesseract).
- Light and dark themes.

## Run it

You need Python 3.10+ with Tkinter (included in the python.org installers).

```bash
git clone https://github.com/Aayush1259/Smart_Expense_Tracker_2.git
cd Smart_Expense_Tracker_2
python -m venv .venv && . .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
python main.py
```

`requirements.txt` currently includes TensorFlow for the experimental forecast, which
makes the install large. v2.0 removes it.

## Project layout

| Path | What it holds |
| --- | --- |
| `main.py` | Entry point |
| `src/main.py` | Main window and navigation |
| `src/entry_section.py`, `src/analytics_section.py` | Expense entry and analytics screens |
| `src/database.py` | SQLite storage |
| `src/ml.py` | Categorisation, anomaly alerts, forecasts, budget and debt helpers |
| `src/budget_manager.py`, `src/currency_converter.py`, `src/receipt_capture.py` | Budgets, exchange rates, receipt OCR |
| `src/import_export.py`, `src/export.py`, `src/report.py` | Import, export and reports |
| `src/modern_theme.py`, `src/ui_enhancements.py` | Theme and UI helpers |

## Testing

There are no automated tests yet. The current CI workflow only checks that files
compile. v2.0 adds pytest suites for storage, budgets, import/export and insights, and
makes CI fail on errors.

## Privacy

No account and no cloud sync. The only network call is optional: fetching exchange rates.

## Licence

MIT. See [LICENSE](LICENSE).
