# Smart Expense Tracker

A private desktop expense tracker built with Python and Tkinter. Your data stays in a
local SQLite file on your computer; the app adds charts, budgets, exports and
plain-language insights.

**Download:** a Windows installer is coming with the v2.0 release. Until then, run it
from source (below). Plan: [PRD](docs/PRD.md) · [technical design](docs/TRD.md) ·
[plan](docs/PLAN.md) · [engineering standards](docs/STANDARDS.md).

## What it does

- **Expenses:** add, edit, delete, search and filter by date; category suggestions
  from the description.
- **Analytics:** spending by category, trends over time, month-to-month comparison.
- **Budgets:** monthly budgets per category with progress.
- **Insights:** unusual-spending alerts with a reason, recurring payments
  (subscriptions), vendor trends, "what if" and savings-goal projections, a debt payoff
  planner.
- **Forecasts:** a monthly trend with a range, shown only once there are 12 months of
  expenses (daily: 90 days). With less history a trend is mostly noise, so the app says so.
- **Data:** CSV/Excel import and export, PDF and HTML reports, backup and restore,
  currency conversion with cached exchange rates, optional receipt OCR (needs Tesseract).
- Light and dark themes (**View → Toggle Theme**), and sample data to explore the app
  (**Data → Load Sample Data**).

## Run it

Python 3.11 or newer, with Tkinter (included in the python.org installers).

```bash
git clone https://github.com/Aayush1259/Smart_Expense_Tracker_2.git
cd Smart_Expense_Tracker_2
python -m venv .venv && . .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
python main.py
```

Or install it as a command: `pip install .` then run `expense-tracker`.

## Where your data lives

Everything is stored in one folder in your user profile, never inside the program folder:

| System | Folder |
| --- | --- |
| Windows | `%APPDATA%\SmartExpenseTracker` |
| macOS | `~/Library/Application Support/SmartExpenseTracker` |
| Linux | `~/.local/share/SmartExpenseTracker` |

Set `EXPENSE_TRACKER_DATA_DIR` to use a different folder. Use **Data → Backup DB** to
copy your database anywhere, and **Data → Restore DB** to bring it back.

## Privacy

No account, no cloud sync, no tracking. The only network use is fetching exchange rates
when you enter an expense in another currency; rates are cached for a day. If no rate is
available, the app refuses to save the expense rather than guess a 1:1 rate.

## Tests

```bash
pip install -r requirements-dev.txt
pytest          # 38 tests: storage, backup/restore, validation, currency, forecasts, insights
ruff check .
```

Tests run without network and in a temporary data folder. CI runs them on every push,
together with a dependency audit and a secret scan.

## Project layout

| Path | What it holds |
| --- | --- |
| `main.py` | Run from a source checkout |
| `src/expense_tracker/main.py` | Main window and menus |
| `src/expense_tracker/entry_section.py`, `analytics_section.py` | Expense entry and analytics screens |
| `src/expense_tracker/database.py`, `paths.py` | SQLite storage and the data folder |
| `src/expense_tracker/ml.py` | Categorisation, unusual-spending checks, forecasts, budget and debt helpers |
| `src/expense_tracker/budget_manager.py`, `currency_converter.py`, `receipt_capture.py` | Budgets, exchange rates, receipt OCR |
| `src/expense_tracker/import_export.py`, `export.py`, `report.py` | Import, export, backup and reports |
| `src/expense_tracker/modern_theme.py`, `ui_enhancements.py` | Theme and UI helpers |
| `tests/` | pytest suites |

## Licence

MIT. See [LICENSE](LICENSE).
