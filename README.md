# Smart Expense Tracker

A phone app to track your spending and split costs with friends. It installs from the browser and works without internet. No account, no ads, and your data stays on your own device.

**[Open the app](https://aayush1259.github.io/Smart_Expense_Tracker_2/)** or **[watch the tour](https://aayush1259.github.io/Smart_Expense_Tracker_2/simulator.html)**

![The home, group and insights screens of the app](docs/preview.png)

## Put it on your phone

- **Android:** open the app in Chrome, tap the gear, then **Install the app**.
- **iPhone:** open the app in Safari, tap Share, then **Add to Home Screen**. The installed app starts empty, so install it before you add your expenses.
- **Computer:** Chrome and Edge show an install button in the address bar.

If a friend sends you an invite and the link opens in the browser, copy it and paste it in **Groups**, under **Got an invite?**

## Two apps

The phone app is the main one, and it also runs on a computer. The desktop app is the first version, kept for reports and a closer look at your spending. They have the same splitting rules and the same category model, but they don't share data by themselves.

| | Phone app (web) | Desktop app |
| --- | --- | --- |
| Best for | Every day, sharing with friends | Reports, looking closely at your spending |
| Made with | HTML, CSS and JavaScript, no framework | Python, Tkinter, SQLite, pandas, scikit-learn |
| Data | Saved in your browser or the installed app | One SQLite file on your computer |
| Code | [`docs/`](docs) | [`src/expense_tracker/`](src/expense_tracker) |

## What they do

**Both**

- Add, change, delete and search expenses, with a suggested category
- Split a bill equally, by amounts, by percentages or by shares
- Settle up with a short list of payments. A group of n people never needs more than n - 1
- Warn when an amount is much higher than usual for its category
- Monthly budgets, charts, import, export and backup

**Only the phone app**

- Invite friends with a link or a QR code. They don't need an account
- Pay with a QR code that opens Venmo, PayPal or a UPI app with the amount filled in
- Scan a receipt from a photo or a PDF, then check it before saving
- Calculate in the amount box, for example `12.50*3+20%`
- See why you owe an amount, one expense at a time
- Works without internet after the first visit. Scanning needs internet the first time

**Only the desktop app**

- Weekly, monthly and yearly charts, PDF and HTML reports, Excel files
- Subscriptions, store trends, "what if" plans, savings goals and a debt planner
- A forecast with a range, shown only after 12 months of expenses (daily: 90 days)
- Other currencies, with exchange rates saved for a day
- Light and dark themes, and sample data to try it (**Data**, then **Load Sample Data**)

## How it works

- **No server.** An invite carries the group inside the link, after the `#` sign, which browsers never send to a website. When two people change their own copies, sharing the link again joins them. Each expense has an ID and a time, and the newer change wins.
- **Shared money is counted in whole cents,** so a split never loses one.
- **The category model is trained in Python** (scikit-learn) and exported as a file the browser can use. The same test cases check the Python and JavaScript versions.
- **It works without internet** because a service worker keeps a copy of the app. Online, it always uses the newest files.
- **An invite is checked field by field** before it is opened, so a harmful link can't add code or break the app.
- **The calculator reads the text itself** and never runs it as code.

## Results

| Test | First version | Now |
| --- | --- | --- |
| Right category, on stores the model never saw | 20.4% | **81.5%** (74.5% to 88.5% over 5 splits) |
| False warnings on 800 normal expenses | 34 | **6** |
| Mistakes caught, 800 purchases 10 times too big | 788 | **800** |
| Receipt total read correctly, 50 photos of real receipts (phone app) | not possible | **40 of 50** |
| Receipt date read correctly, the same photos | not possible | **37 of 50** |

- In a test with 1,000 random groups, every group settled with no cent lost.
- In 300 random rounds of two people changing their own copies, both always ended up with the same group.
- The apps fill in a category only when the model is at least 50% sure. That was 76% of the lines, and it was right on 96% of them.

**Limits**

- The category model learned from [made-up US bank lines](src/expense_tracker/training/README.md), and the warning test used made-up spending. Real spending may give different results.
- The receipts are from Malaysia, from the public [SROIE](https://github.com/zzzDavid/ICDAR-2019-SROIE) set. The reading rules were written with 50 other receipts from the same set. Always check a scan.
- An invite is a copy. Changes reach your friends only when you share the link again.
- The app can't see if a payment really happened, so a person marks it as paid.
- A browser can clear its data. Install the app and save a backup sometimes.
- The data on the phone is not encrypted by the app. Anyone who can unlock the phone can read it.
- Reading a receipt loads two open source tools from jsDelivr, at fixed versions.
- The desktop app keeps its totals in Indian rupees. An amount in another currency uses the rate of the day you add it, not the day you spent it.
- Forecasts and the debt planner are estimates, not financial advice. The planner assumes fixed rates, no fees and no new debt.
- Groups in another currency are not part of your own spending total in the phone app.

## Words used here

| Word | What it means |
| --- | --- |
| Settle up | Pay each other back so nobody owes anything |
| Category model | The part that reads a store name and suggests a group, such as Groceries |
| Service worker | A small file in the browser that keeps a copy of the app, so it opens without internet |
| UPI | A way to pay from phone to phone in India |
| SQLite | A small database kept in one file |
| Logistic regression | A simple model that learns from examples how strongly each word points to a category |
| Naive Bayes, Isolation Forest | The two models of the first version, for categories and for warnings |
| Linear regression | Drawing the straight line that fits past months best |
| 5 splits | The test was repeated 5 times, each time with different stores kept hidden from the model |

## What changed since the first version

It started in 2025 as a Python desktop app that I made during an internship.

| Job | First version | Now | Why |
| --- | --- | --- | --- |
| Suggest a category | Naive Bayes, 10 example phrases | Logistic regression, 13,500 examples | It was right for only 1 in 5 new stores |
| Warn about an amount | Isolation Forest | Distance from your usual amount in that category | It also warned about normal and very small amounts |
| Forecast | Linear regression on any history | Desktop: linear regression with a range, after 12 months. Web: a trend line or last month, whichever was closer on your past months | A trend from a few months is mostly noise |

## Run it

The phone app:

```bash
git clone https://github.com/Aayush1259/Smart_Expense_Tracker_2.git
cd Smart_Expense_Tracker_2
python -m http.server 8000 -d docs
```

Then open http://localhost:8000

The desktop app needs Python 3.12 or newer, with Tkinter (included in the python.org installers):

```bash
pip install -r requirements.txt
python main.py
```

The first category suggestion takes a few seconds, because the model is trained once and then saved. Receipt reading in the desktop app also needs [Tesseract](https://github.com/tesseract-ocr/tesseract) and `pip install pytesseract`.

## Your data

Nothing is sent to a server of mine, and there is no tracking. The phone app uses the internet to load itself and, for scanning, the reading tools. The desktop app uses it only for exchange rates. If no rate is available, it refuses to save the expense instead of guessing.

The desktop app keeps everything in one folder:

| System | Folder |
| --- | --- |
| Windows | `%APPDATA%\SmartExpenseTracker` |
| macOS | `~/Library/Application Support/SmartExpenseTracker` |
| Linux | `~/.local/share/SmartExpenseTracker` |

Set `EXPENSE_TRACKER_DATA_DIR` to use another folder.

## Tests

```bash
pip install -r requirements-dev.txt
pytest                                 # the desktop app
node --test "tests/*.test.mjs"         # the phone app
python scripts/evaluate_categories.py  # the category model
python scripts/compare_warnings.py     # the warnings, first version against now
```

One test presses every analysis button, and `tests/test_finance.py` checks the money calculations against answers worked out by hand. GitHub runs the first two on every push, with a dependency check and a scan for secrets.

## Files

| Path | What it holds |
| --- | --- |
| `docs/` | The phone app. GitHub Pages can only show a folder with this name |
| `docs/app.js`, `docs/logic.js` | The screens, and the rules for splitting, settling up and warnings |
| `docs/invite.js`, `docs/pay.js`, `docs/receipt.js` | Invites, payments and receipt reading |
| `docs/app.webmanifest`, `docs/offline.js` | Installing, and use without internet |
| `docs/simulator.html` | The tour. It presses the buttons of the real app |
| `src/expense_tracker/main.py` | The desktop window and menus |
| `src/expense_tracker/entry_section.py`, `analytics_section.py`, `shared_section.py` | Its screens |
| `src/expense_tracker/categories.py`, `training/` | The category model and what it learns from |
| `src/expense_tracker/splitting.py`, `groups.py` | Splitting rules and saved groups |
| `src/expense_tracker/ml.py` | Warnings, forecasts, budgets and the debt planner |
| `scripts/` | Tests of the model, and the export for the phone app |
| `docs/PRD.md`, `docs/TRD.md`, `docs/PLAN.md`, `docs/STANDARDS.md` | Requirements, design, plan and working rules |

Uses [Tesseract.js](https://github.com/naptha/tesseract.js) and [PDF.js](https://github.com/mozilla/pdf.js) to read receipts, and [qrcode-generator](https://github.com/kazuhikoarase/qrcode-generator) to draw QR codes.

## Licence

MIT. See [LICENSE](LICENSE).
