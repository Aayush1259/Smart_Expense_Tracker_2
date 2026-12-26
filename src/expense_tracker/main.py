"""
Main Module

The main entry point of the Expense Tracker application.
Integrates expense entry, analytics, reporting, data import/export, backup/restore,
expense comparison, and other core features.

Features:
- Modern UI design with comprehensive theming
- Light and Dark theme support
- Professional typography and spacing
- Responsive layout with organized sections
"""

import logging
import tkinter as tk
from tkinter import ttk, messagebox, filedialog
import pandas as pd
import random
from datetime import date, datetime, timedelta
from pathlib import Path

from .database import Database
from .paths import data_dir, db_path
from .entry_section import ExpenseEntryFrame
from .analytics_section import AnalyticsFrame
from .report import generate_pdf_report, generate_html_report
from .ml import compare_expenses
from .modern_theme import ThemeManager, ModernTheme


class ToolTip:
    """
    A simple tooltip class for additional help on UI elements.
    """
    def __init__(self, widget: tk.Widget, text: str = 'Info') -> None:
        self.widget = widget
        self.text = text
        self.tip_window = None
        widget.bind("<Enter>", self.show_tip)
        widget.bind("<Leave>", self.hide_tip)

    def show_tip(self, event=None) -> None:
        if self.tip_window or not self.text:
            return
        x, y, cx, cy = self.widget.bbox("insert")
        x += self.widget.winfo_rootx() + 25
        y += cy + self.widget.winfo_rooty() + 20
        self.tip_window = tw = tk.Toplevel(self.widget)
        tw.wm_overrideredirect(True)
        tw.wm_geometry(f"+{x}+{y}")
        label = tk.Label(tw, text=self.text, justify=tk.LEFT,
                        background="#ffffe0", relief=tk.SOLID,
                        borderwidth=1, font=("Segoe UI", 10))
        label.pack(ipadx=1)

    def hide_tip(self, event=None) -> None:
        if self.tip_window:
            self.tip_window.destroy()
            self.tip_window = None


def toggle_theme(theme_manager: ThemeManager, current_theme: tk.StringVar, root: tk.Tk) -> None:
    """
    Toggle between Light and Dark themes for the application.
    
    Args:
        theme_manager: ThemeManager instance
        current_theme: StringVar tracking current theme
        root: Root window to update colors
    """
    new_theme = "dark" if current_theme.get() == "light" else "light"
    theme_manager.switch_theme(new_theme)
    current_theme.set(new_theme)
    
    # Update window background
    palette = theme_manager.current_palette
    root.configure(bg=palette["bg_primary"])
    
    # Force redraw of all widgets
    for widget in root.winfo_children():
        widget.configure(bg=palette["bg_primary"])
    
    messagebox.showinfo("Theme", f"Switched to {new_theme.capitalize()} theme")


def show_about() -> None:
    """
    Display an 'About' dialog with application details.
    """
    messagebox.showinfo(
        "About",
        ("Expense Tracker\nVersion 2.0\nA modern, optimized expense tracker with enhanced reporting, "
        "advanced ML forecasting, and bank integration features.\n\n"
        "Note: Ensure Tesseract OCR is installed and added to your system PATH for receipt processing.")
    )


def import_data(db: Database) -> None:
    """
    Open a file dialog to import expense data from a CSV or Excel file.
    """
    file_path = filedialog.askopenfilename(
        title="Import Data",
        filetypes=[("CSV Files", "*.csv"), ("Excel Files", "*.xlsx")]
    )
    if not file_path:
        return
    try:
        from .import_export import Import
        importer = Import(db)
        if file_path.lower().endswith(".csv"):
            importer.from_csv(file_path)
        else:
            importer.from_excel(file_path)
    except Exception as e:
        messagebox.showerror("Import Error", f"Failed to import data: {e}")
        return
    result = importer.last_result
    if result.errors:
        messagebox.showerror("Import Data", "\n".join(result.errors))
    elif result.imported:
        extra = f"\n{result.skipped} rows were skipped because they were incomplete or invalid." if result.skipped else ""
        messagebox.showinfo("Import Data", f"Imported {result.imported} expenses.{extra}")
    else:
        messagebox.showwarning("Import Data", f"No expenses were imported. {result.skipped} rows were invalid.")


def backup_data() -> None:
    """
    Open a file dialog to backup the database.
    """
    backup_file = filedialog.asksaveasfilename(
        title="Backup Database", defaultextension=".db", filetypes=[("DB Files", "*.db")]
    )
    if not backup_file:
        return
    try:
        from .import_export import BackupRestore
        success = BackupRestore.backup_database(str(db_path()), backup_file)
    except Exception as e:
        messagebox.showerror("Backup Error", f"Failed to backup database: {e}")
        return
    messagebox.showinfo("Backup", "Database backup successful!" if success else "Database backup failed.")


def restore_data() -> None:
    """
    Open a file dialog to restore the database from a backup.
    """
    backup_file = filedialog.askopenfilename(
        title="Restore Database", filetypes=[("DB Files", "*.db")]
    )
    if not backup_file:
        return
    try:
        from .import_export import BackupRestore
        success = BackupRestore.restore_database(backup_file, str(db_path()))
    except Exception as e:
        messagebox.showerror("Restore Error", f"Failed to restore database: {e}")
        return
    if success:
        messagebox.showinfo(
            "Restore",
            "Database restored. Your previous data was kept as expense_tracker.before-restore.db.\n"
            "Please restart the application.",
        )
    else:
        messagebox.showerror("Restore", "Restore failed. The file must be a backup made by Smart Expense Tracker.")


def export_data_menu() -> None:
    """
    Export expense data to a CSV or Excel file through a file dialog.
    """
    db = Database()
    from .export import Export
    data = pd.DataFrame(
        db.get_expenses(), columns=["id", "date", "amount", "category", "description"]
    )
    if data.empty:
        messagebox.showinfo("Export Data", "No data available to export.")
        return
    file_path = filedialog.asksaveasfilename(
        title="Export Data", defaultextension=".xlsx",
        filetypes=[("Excel Files", "*.xlsx"), ("CSV Files", "*.csv")]
    )
    if not file_path:
        return
    exporter = Export(db)
    success = exporter.to_excel(file_path) if file_path.endswith(".xlsx") else exporter.to_csv(file_path)
    messagebox.showinfo("Export Data", "Data exported successfully!" if success else "Export failed.")


def _generate_sample_dataset_csv(csv_path: Path, months: int = 8, seed: int = 42) -> None:
    """
    Generate a realistic sample expenses CSV with recurring subscriptions,
    vendor spikes, and varied categories spanning recent months.
    """
    random.seed(seed)
    today = date.today()

    categories = {
        "Housing": [
            ("Rent", 15000, 15000, 1),
        ],
        "Utilities": [
            ("Internet - Fiber", 650, 800, 1),
            ("Electricity Board", 900, 2500, 15),
            ("Water Supply", 250, 400, 20),
            ("Mobile Bill", 250, 399, 10),
        ],
        "Food": [
            ("Supermarket Groceries", 800, 2500, None),
            ("Local Market", 200, 800, None),
            ("Restaurant Dining", 500, 1800, None),
            ("Coffee Shop", 120, 300, None),
        ],
        "Transport": [
            ("Fuel", 1200, 3500, None),
            ("Ride Share", 180, 800, None),
            ("Public Transit", 50, 200, None),
        ],
        "Shopping": [
            ("Amazon", 600, 3000, None),
            ("Clothing Store", 800, 4000, None),
            ("Electronics Shop", 1500, 8000, None),
        ],
        "Healthcare": [
            ("Pharmacy", 200, 1200, None),
            ("Clinic", 700, 2000, None),
        ],
        "Education": [
            ("Online Course", 800, 3000, None),
        ],
        "Entertainment": [
            ("Netflix", 449, 499, 5),
            ("Spotify", 149, 199, 12),
            ("Gym", 799, 1199, 2),
            ("iCloud", 75, 99, 7),
            ("Cinema", 200, 600, None),
            ("Events", 500, 2000, None),
        ],
        "Other": [
            ("Gifts", 300, 1500, None),
            ("Donations", 200, 1000, None),
        ],
    }

    rows = []

    def add_row(d: date, category: str, vendor: str, low: float, high: float) -> None:
        amt = round(random.uniform(low, high), 2)
        desc = f"{vendor}"
        rows.append({
            "date": d.strftime("%Y-%m-%d"),
            "amount": amt,
            "category": category,
            "description": desc,
        })

    # Build months back from current
    for m in range(months, 0, -1):
        first_of_month = (today.replace(day=1) - timedelta(days=1)).replace(day=1)
        # step back m-1 months from last month
        cursor_date = first_of_month
        for _ in range(m - 1):
            cursor_date = (cursor_date - timedelta(days=1)).replace(day=1)

        year = cursor_date.year
        month = cursor_date.month

        # Days in month
        if month == 12:
            next_month = date(year + 1, 1, 1)
        else:
            next_month = date(year, month + 1, 1)
        last_day = next_month - timedelta(days=1)

        # Fixed monthly items (subscriptions/utilities/housing)
        for cat, items in categories.items():
            for vendor, low, high, dom in items:
                if dom is not None:
                    day = min(dom, last_day.day)
                    add_row(date(year, month, day), cat, vendor, low, high)

        # Variable items per month
        # Food: 8-14 visits
        for _ in range(random.randint(8, 14)):
            d = date(year, month, random.randint(1, last_day.day))
            vendor, low, high, _ = random.choice(categories["Food"])
            add_row(d, "Food", vendor, low, high)

        # Transport: 10-20
        for _ in range(random.randint(10, 20)):
            d = date(year, month, random.randint(1, last_day.day))
            vendor, low, high, _ = random.choice(categories["Transport"])
            add_row(d, "Transport", vendor, low, high)

        # Shopping: 2-5
        for _ in range(random.randint(2, 5)):
            d = date(year, month, random.randint(1, last_day.day))
            vendor, low, high, _ = random.choice(categories["Shopping"])
            add_row(d, "Shopping", vendor, low, high)

        # Healthcare: 0-3
        for _ in range(random.randint(0, 3)):
            d = date(year, month, random.randint(1, last_day.day))
            vendor, low, high, _ = random.choice(categories["Healthcare"])
            add_row(d, "Healthcare", vendor, low, high)

        # Education: 0-1
        for _ in range(random.randint(0, 1)):
            d = date(year, month, random.randint(1, last_day.day))
            vendor, low, high, _ = random.choice(categories["Education"])
            add_row(d, "Education", vendor, low, high)

        # Entertainment: 1-3
        for _ in range(random.randint(1, 3)):
            d = date(year, month, random.randint(1, last_day.day))
            vendor, low, high, _ = random.choice([v for v in categories["Entertainment"] if v[3] is None])
            add_row(d, "Entertainment", vendor, low, high)

        # Other: 0-2
        for _ in range(random.randint(0, 2)):
            d = date(year, month, random.randint(1, last_day.day))
            vendor, low, high, _ = random.choice(categories["Other"])
            add_row(d, "Other", vendor, low, high)

        # Add 1-2 anomalies per few months
        if random.random() < 0.6:
            # Big spike purchase
            d = date(year, month, random.randint(1, last_day.day))
            rows.append({
                "date": d.strftime("%Y-%m-%d"),
                "amount": round(random.uniform(12000, 35000), 2),
                "category": "Shopping",
                "description": random.choice(["Home Appliance", "Laptop Accessory", "Furniture"]),
            })
        if random.random() < 0.4:
            # Unexpected repair
            d = date(year, month, random.randint(1, last_day.day))
            rows.append({
                "date": d.strftime("%Y-%m-%d"),
                "amount": round(random.uniform(4000, 15000), 2),
                "category": "Transport",
                "description": random.choice(["Car Repair", "Bike Service", "Tyre Replacement"]),
            })

    # Build DataFrame, shuffle rows for realism, and save
    df = pd.DataFrame(rows, columns=["date", "amount", "category", "description"])
    df.sort_values(by=["date"], inplace=True)
    csv_path.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(csv_path, index=False)


def load_sample_data(db: Database) -> None:
    """
    One-click import of a realistic sample CSV into the database.
    Generates the CSV under data/sample_expenses.csv if missing.
    """
    try:
        sample_csv = data_dir() / "sample_expenses.csv"

        # Generate if missing
        if not sample_csv.exists():
            _generate_sample_dataset_csv(sample_csv)

        # Pre count
        pre = 0
        try:
            pre = Database().get_expense_summary().get("count", 0)
        except Exception:
            pre = 0

        from .import_export import Import
        importer = Import(db)
        success = importer.from_csv(str(sample_csv))
        if not success:
            messagebox.showerror("Load Sample Data", "Failed to import sample dataset.")
            return

        post = Database().get_expense_summary().get("count", 0)
        delta = max(0, post - pre)
        messagebox.showinfo("Load Sample Data", f"Sample data loaded successfully. Added ~{delta} rows.")
    except Exception as e:
        messagebox.showerror("Load Sample Data", f"Error: {e}")


def generate_pdf_report_cmd() -> None:
    """
    Generate a PDF report of expense data through a file dialog.
    """
    db = Database()
    data = pd.DataFrame(
        db.get_expenses(), columns=["id", "date", "amount", "category", "description"]
    )
    if data.empty:
        messagebox.showinfo("Report", "No data available.")
        return
    file_path = filedialog.asksaveasfilename(
        title="Save PDF Report", defaultextension=".pdf", filetypes=[("PDF Files", "*.pdf")]
    )
    if not file_path:
        return
    success = generate_pdf_report(data, file_path)
    messagebox.showinfo("Report", "PDF report generated successfully!" if success else "PDF report generation failed.")


def generate_html_report_cmd() -> None:
    """
    Generate an HTML report of expense data through a file dialog.
    """
    db = Database()
    data = pd.DataFrame(
        db.get_expenses(), columns=["id", "date", "amount", "category", "description"]
    )
    if data.empty:
        messagebox.showinfo("Report", "No data available.")
        return
    html_content = generate_html_report(data)
    file_path = filedialog.asksaveasfilename(
        title="Save HTML Report", defaultextension=".html", filetypes=[("HTML Files", "*.html")]
    )
    if not file_path:
        return
    with open(file_path, "w", encoding="utf-8") as f:
        f.write(html_content)
    messagebox.showinfo("Report", "HTML report generated successfully!")


def compare_expense() -> None:
    """
    Compare expenses between the last two months and display a summary.
    """
    db = Database()
    data = pd.DataFrame(
        db.get_expenses(), columns=["id", "date", "amount", "category", "description"]
    )
    result = compare_expenses(data)
    messagebox.showinfo("Expense Comparison", result)


def setup_keyboard_shortcuts(root: tk.Tk, entry_frame, db: Database) -> None:
    """
    Setup global keyboard shortcuts for the application.
    """
    def quick_add_expense(event=None):
        """Ctrl+N: Quick add expense dialog"""
        show_quick_add_dialog(root, db, entry_frame)
        return "break"
    
    def quick_save_export(event=None):
        """Ctrl+S: Quick export to CSV"""
        export_data_menu()
        return "break"
    
    root.bind("<Control-n>", quick_add_expense)
    root.bind("<Control-N>", quick_add_expense)
    root.bind("<Control-s>", quick_save_export)
    root.bind("<Control-S>", quick_save_export)


def create_recent_expenses_widget(parent: tk.Widget, db: Database, palette: dict) -> tk.Frame:
    """
    Create a widget showing the 5 most recent expenses.
    """
    widget = tk.Frame(parent, bg=palette["bg_secondary"], bd=0, relief="flat")
    
    # Header with soft shadow
    header_outer = tk.Frame(widget, bg=palette["bg_primary"], bd=0)
    header_outer.pack(fill="x", padx=3, pady=3)
    
    header = tk.Frame(header_outer, bg=palette["primary"], height=35)
    header.pack(fill="x")
    header.pack_propagate(False)
    
    tk.Label(header, text="📝 Recent Expenses", font=("Segoe UI", 10, "bold"),
            fg="white", bg=palette["primary"]).pack(side="left", padx=12, pady=8)
    
    # Content
    content = tk.Frame(widget, bg=palette["bg_secondary"])
    content.pack(fill="both", expand=True, padx=8, pady=8)
    
    # Get recent expenses
    try:
        expenses = db.get_expenses()
        recent = expenses[-5:][::-1] if expenses else []  # Last 5, reversed
        
        if recent:
            for idx, exp in enumerate(recent):
                exp_id, exp_date, amount, category, description = exp
                
                item_frame = tk.Frame(content, bg=palette["bg_primary"], bd=0)
                item_frame.pack(fill="x", pady=2)
                
                # Date and category
                tk.Label(item_frame, text=f"{exp_date} | {category}", 
                        font=("Segoe UI", 8, "bold"), 
                        fg=palette["text_secondary"], 
                        bg=palette["bg_primary"]).pack(anchor="w", padx=8, pady=(4, 0))
                
                # Amount and description
                info_frame = tk.Frame(item_frame, bg=palette["bg_primary"])
                info_frame.pack(fill="x", padx=8, pady=(0, 4))
                
                tk.Label(info_frame, text=f"₹{amount:.0f}", 
                        font=("Segoe UI", 9, "bold"),
                        fg=palette["success"], 
                        bg=palette["bg_primary"]).pack(side="left")
                
                desc_text = description[:30] + "..." if len(description) > 30 else description
                tk.Label(info_frame, text=desc_text, 
                        font=("Segoe UI", 8),
                        fg=palette["text_secondary"], 
                        bg=palette["bg_primary"]).pack(side="left", padx=(8, 0))
        else:
            tk.Label(content, text="No expenses yet\nAdd your first expense!", 
                    font=("Segoe UI", 9),
                    fg=palette["text_secondary"], 
                    bg=palette["bg_secondary"], 
                    justify="center").pack(pady=20)
    except Exception as e:
        logging.error(f"Error loading recent expenses: {e}")
        tk.Label(content, text="Error loading expenses", 
                font=("Segoe UI", 9),
                fg=palette["danger"], 
                bg=palette["bg_secondary"]).pack(pady=20)
    
    return widget


def show_quick_add_dialog(parent: tk.Tk, db: Database, entry_frame) -> None:
    """
    Quick Add Expense floating dialog - minimal fields for fast entry.
    """
    dialog = tk.Toplevel(parent)
    dialog.title("⚡ Quick Add Expense")
    dialog.geometry("450x420")
    dialog.transient(parent)
    dialog.grab_set()
    
    # Get theme colors
    try:
        from .modern_theme import ModernTheme
        palette = ModernTheme.PALETTE_LIGHT
    except:
        palette = {"primary": "#4a90e2", "bg_primary": "#ffffff", 
                  "bg_secondary": "#f5f7fa", "success": "#28a745"}
    
    # Header
    header = tk.Frame(dialog, bg=palette["primary"], height=60)
    header.pack(fill="x")
    header.pack_propagate(False)
    
    tk.Label(header, text="⚡ Quick Add Expense", font=("Segoe UI", 16, "bold"),
            bg=palette["primary"], fg="white").pack(pady=16, padx=16, anchor="w")
    
    # Content
    content = tk.Frame(dialog, bg=palette["bg_primary"], padx=20, pady=20)
    content.pack(fill="both", expand=True)
    
    # Amount
    tk.Label(content, text="Amount (₹) *", font=("Segoe UI", 11, "bold"),
            bg=palette["bg_primary"]).grid(row=0, column=0, sticky="w", pady=(0, 5))
    amount_var = tk.StringVar()
    amount_entry = ttk.Entry(content, textvariable=amount_var, font=("Segoe UI", 11))
    amount_entry.grid(row=1, column=0, sticky="ew", pady=(0, 15))
    amount_entry.focus()
    
    # Category
    tk.Label(content, text="Category *", font=("Segoe UI", 11, "bold"),
            bg=palette["bg_primary"]).grid(row=2, column=0, sticky="w", pady=(0, 5))
    categories = ["Food", "Transport", "Shopping", "Utilities", "Health", 
                 "Entertainment", "Education", "Housing", "Other"]
    category_var = tk.StringVar(value="Food")
    category_combo = ttk.Combobox(content, textvariable=category_var, values=categories,
                                 state="readonly", font=("Segoe UI", 11))
    category_combo.grid(row=3, column=0, sticky="ew", pady=(0, 15))
    
    # Description
    tk.Label(content, text="Description", font=("Segoe UI", 11, "bold"),
            bg=palette["bg_primary"]).grid(row=4, column=0, sticky="w", pady=(0, 5))
    desc_var = tk.StringVar()
    desc_entry = ttk.Entry(content, textvariable=desc_var, font=("Segoe UI", 11))
    desc_entry.grid(row=5, column=0, sticky="ew", pady=(0, 15))
    
    # Date (auto-filled with today)
    tk.Label(content, text="Date (YYYY-MM-DD)", font=("Segoe UI", 11, "bold"),
            bg=palette["bg_primary"]).grid(row=6, column=0, sticky="w", pady=(0, 5))
    date_var = tk.StringVar(value=date.today().strftime("%Y-%m-%d"))
    date_entry = ttk.Entry(content, textvariable=date_var, font=("Segoe UI", 11))
    date_entry.grid(row=7, column=0, sticky="ew", pady=(0, 20))
    
    content.columnconfigure(0, weight=1)
    
    # Buttons
    btn_frame = tk.Frame(content, bg=palette["bg_primary"])
    btn_frame.grid(row=8, column=0, sticky="ew")
    
    def save_quick_expense():
        amount_str = amount_var.get().strip()
        category = category_var.get().strip()
        description = desc_var.get().strip()
        date_str = date_var.get().strip()
        
        if not amount_str or not category:
            messagebox.showwarning("Validation", "Amount and Category are required!")
            return
        
        try:
            amount_val = float(amount_str)
            if amount_val <= 0:
                raise ValueError("Amount must be positive")
        except ValueError as e:
            messagebox.showerror("Invalid Amount", f"Please enter a valid positive number: {e}")
            return
        
        # Validate date
        try:
            datetime.strptime(date_str, "%Y-%m-%d")
        except ValueError:
            messagebox.showerror("Invalid Date", "Please use YYYY-MM-DD format")
            return
        
        # Add to database
        db.add_expense(date_str, amount_val, category, description or category)
        messagebox.showinfo("Success", f"Added ₹{amount_val:.2f} to {category}")
        
        # Refresh entry frame if method exists
        try:
            entry_frame.refresh_expense_list()
        except:
            pass
        
        dialog.destroy()
    
    save_btn = tk.Button(btn_frame, text="💾 Save (Enter)", command=save_quick_expense,
                        bg=palette["success"], fg="white", font=("Segoe UI", 11, "bold"),
                        padx=15, pady=8, relief="flat", cursor="hand2")
    save_btn.pack(side="left", padx=(0, 10))
    
    cancel_btn = tk.Button(btn_frame, text="Cancel (Esc)", command=dialog.destroy,
                          bg=palette["bg_secondary"], fg="#333", font=("Segoe UI", 11),
                          padx=15, pady=8, relief="flat", cursor="hand2")
    cancel_btn.pack(side="left")
    
    # Keyboard shortcuts for dialog
    dialog.bind("<Return>", lambda e: save_quick_expense())
    dialog.bind("<Escape>", lambda e: dialog.destroy())


def main() -> None:
    """
    Main function to initialize and run the Expense Tracker application.
    """
    root = tk.Tk()
    root.title("Smart Expense Tracker")
    root.geometry("1400x850")
    root.minsize(1200, 700)
    
    # Initialize theme manager
    style = ttk.Style()
    style.theme_use("clam")
    theme_manager = ThemeManager(style, "light")
    current_theme = tk.StringVar(value="light")
    
    # Apply initial theme colors
    palette = theme_manager.current_palette
    root.configure(bg=palette["bg_primary"])
    
    # Create top header frame
    header_frame = tk.Frame(root, bg=palette["primary"], height=60)
    header_frame.pack(fill="x", side="top")
    header_frame.pack_propagate(False)
    
    # Application title
    title_label = tk.Label(
        header_frame,
        text="💰 Smart Expense Tracker",
        font=("Segoe UI", 24, "bold"),
        fg=palette["bg_primary"],
        bg=palette["primary"],
        anchor="w",
        padx=20
    )
    title_label.pack(fill="both", expand=True)
    
    # Build Menu Bar
    menubar = tk.Menu(root, bg=palette["bg_secondary"], fg=palette["text_primary"])
    
    # File Menu
    file_menu = tk.Menu(menubar, tearoff=0, bg=palette["bg_secondary"], fg=palette["text_primary"],
                       activebackground=palette["primary"], activeforeground=palette["bg_primary"])
    file_menu.add_command(label="Exit", command=root.quit)
    menubar.add_cascade(label="File", menu=file_menu)
    
    # Data Menu: Import, Export, Backup, Restore
    data_menu = tk.Menu(menubar, tearoff=0, bg=palette["bg_secondary"], fg=palette["text_primary"],
                       activebackground=palette["primary"], activeforeground=palette["bg_primary"])
    data_menu.add_command(label="Import Data", command=lambda: import_data(Database()))
    data_menu.add_command(label="Load Sample Data", command=lambda: load_sample_data(Database()))
    data_menu.add_command(label="Export Data", command=export_data_menu)
    data_menu.add_command(label="Backup DB", command=backup_data)
    data_menu.add_command(label="Restore DB", command=restore_data)
    menubar.add_cascade(label="Data", menu=data_menu)
    
    # Reports Menu
    report_menu = tk.Menu(menubar, tearoff=0, bg=palette["bg_secondary"], fg=palette["text_primary"],
                         activebackground=palette["primary"], activeforeground=palette["bg_primary"])
    report_menu.add_command(label="Generate PDF Report", command=generate_pdf_report_cmd)
    report_menu.add_command(label="Generate HTML Report", command=generate_html_report_cmd)
    report_menu.add_command(label="Compare Expenses", command=compare_expense)
    menubar.add_cascade(label="Reports", menu=report_menu)
    
    # View Menu
    view_menu = tk.Menu(menubar, tearoff=0, bg=palette["bg_secondary"], fg=palette["text_primary"],
                       activebackground=palette["primary"], activeforeground=palette["bg_primary"])
    view_menu.add_command(label="Toggle Theme", command=lambda: toggle_theme(theme_manager, current_theme, root))
    menubar.add_cascade(label="View", menu=view_menu)
    
    # Help Menu
    help_menu = tk.Menu(menubar, tearoff=0, bg=palette["bg_secondary"], fg=palette["text_primary"],
                       activebackground=palette["primary"], activeforeground=palette["bg_primary"])
    help_menu.add_command(label="About", command=show_about)
    menubar.add_cascade(label="Help", menu=help_menu)
    
    root.config(menu=menubar)
    
    # Main content frame with modern padding
    main_frame = ttk.Frame(root, padding=ModernTheme.SPACING["lg"])
    main_frame.pack(fill=tk.BOTH, expand=True)
    
    db = Database()
    
    # Create left and right sections
    left_frame = ttk.Frame(main_frame)
    left_frame.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=(0, ModernTheme.SPACING["lg"]))
    
    right_frame = ttk.Frame(main_frame)
    right_frame.pack(side=tk.RIGHT, fill=tk.BOTH, expand=True, padx=(ModernTheme.SPACING["lg"], 0))
    
    # Import Expense Entry and Analytics Frames
    entry_frame = ExpenseEntryFrame(left_frame, db, theme_manager)
    entry_frame.pack(fill=tk.BOTH, expand=True, pady=(0, 8))
    
    # Add Recent Expenses widget
    recent_widget = create_recent_expenses_widget(left_frame, db, palette)
    recent_widget.pack(fill=tk.X, padx=4, pady=4)
    
    analytics_frame = AnalyticsFrame(right_frame, db, theme_manager)
    analytics_frame.pack(fill=tk.BOTH, expand=True)
    
    # Add Quick Add floating button to header
    quick_add_btn = tk.Button(
        header_frame,
        text="⚡ Quick Add (Ctrl+N)",
        command=lambda: show_quick_add_dialog(root, db, entry_frame),
        bg=palette["success"],
        fg="white",
        font=("Segoe UI", 11, "bold"),
        padx=15,
        pady=8,
        relief="flat",
        cursor="hand2"
    )
    quick_add_btn.place(relx=0.85, rely=0.5, anchor="center")
    ToolTip(quick_add_btn, "Quickly add an expense (Ctrl+N)")
    
    # Setup keyboard shortcuts
    setup_keyboard_shortcuts(root, entry_frame, db)
    
    root.mainloop()


if __name__ == "__main__":
    main()
