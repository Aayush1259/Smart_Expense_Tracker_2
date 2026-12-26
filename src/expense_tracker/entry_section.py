"""
Expense Entry Section Module

Defines the ExpenseEntryFrame for entering, updating, deleting, viewing, and searching expenses.
Includes comprehensive input validation, improved UI with modern theming, and enhanced receipt upload functionality.
"""

import tkinter as tk
from tkinter import ttk, messagebox, filedialog
from tkcalendar import DateEntry
from typing import Any
import logging
from datetime import date

from .ml import categorize_expense
from .receipt_capture import process_receipt
from .validators import ExpenseValidator
from .currency_converter import CurrencyConverter
from .modern_theme import ThemeManager, ModernTheme
from .ui_enhancements import ToastNotification, LoadingIndicator, ValidationFeedback, EmptyState

logging.basicConfig(level=logging.INFO, format='%(asctime)s %(levelname)s:%(message)s')


class ExpenseEntryFrame(ttk.Frame):
    def __init__(self, parent: tk.Widget, db: Any, theme_manager: ThemeManager = None, *args, on_change=lambda: None, **kwargs) -> None:
        """
        Initialize the ExpenseEntryFrame with database reference and create UI widgets.
        
        Args:
            parent: Parent widget
            db: Database instance
            theme_manager: ThemeManager for consistent styling
            on_change: called after an expense is added, updated or deleted
        """
        super().__init__(parent, padding="10", *args, **kwargs)
        self.db = db
        self.on_change = on_change
        self.theme_manager = theme_manager or ThemeManager(ttk.Style(), "light")
        self.validator = ExpenseValidator()
        self.currency_converter = CurrencyConverter()
        self.toast = ToastNotification(self.winfo_toplevel())
        self.create_widgets()

    def create_widgets(self) -> None:
        """Create and layout all UI widgets with improved organization using notebook tabs."""
        palette = self.theme_manager.current_palette
        
        # Configure frame background
        self.configure(style="TFrame")
        
        # Create notebook (tabbed interface)
        self.notebook = ttk.Notebook(self)
        self.notebook.pack(fill=tk.BOTH, expand=True, padx=ModernTheme.SPACING["md"], pady=ModernTheme.SPACING["md"])
        
        # Tab 1: Add Expense
        add_frame = ttk.Frame(self.notebook, padding=ModernTheme.SPACING["lg"])
        self.notebook.add(add_frame, text="Add Expense")
        self._create_add_expense_tab(add_frame)
        
        # Tab 2: View Expenses
        view_frame = ttk.Frame(self.notebook, padding=ModernTheme.SPACING["lg"])
        self.notebook.add(view_frame, text="View Expenses")
        self._create_view_tab(view_frame)
        
        # Tab 3: Search & Manage
        search_frame = ttk.Frame(self.notebook, padding=ModernTheme.SPACING["lg"])
        self.notebook.add(search_frame, text="Search & Manage")
        self._create_search_manage_tab(search_frame)
        
        # Tab 4: Receipt Upload
        receipt_frame = ttk.Frame(self.notebook, padding=ModernTheme.SPACING["lg"])
        self.notebook.add(receipt_frame, text="Receipt Upload")
        self._create_receipt_tab(receipt_frame)

    def _create_add_expense_tab(self, parent: ttk.Frame) -> None:
        """Create the Add Expense tab with modern design."""
        palette = self.theme_manager.current_palette
        fonts = ModernTheme.FONTS
        
        # Header
        title = tk.Label(parent, text="Add New Expense", font=fonts["h4"], 
                        fg=palette["primary"], bg=palette["bg_primary"])
        title.grid(row=0, column=0, columnspan=2, pady=(0, ModernTheme.SPACING["xl"]))
        
        # Date Entry
        date_label = tk.Label(parent, text="Date:", font=fonts["label"], 
                             fg=palette["text_secondary"], bg=palette["bg_primary"])
        date_label.grid(row=1, column=0, sticky="w", padx=ModernTheme.SPACING["md"], 
                       pady=ModernTheme.SPACING["sm"])
        self.date_var = tk.StringVar()
        self.date_entry = DateEntry(
            parent, textvariable=self.date_var, width=25,
            background=palette["primary"], foreground=palette["bg_primary"],
            date_pattern="yyyy-mm-dd", font=fonts["input"]
        )
        self.date_entry.grid(row=1, column=1, padx=ModernTheme.SPACING["md"], 
                           pady=ModernTheme.SPACING["sm"], sticky="ew")
        
        # Category
        category_label = tk.Label(parent, text="Category:", font=fonts["label"],
                                 fg=palette["text_secondary"], bg=palette["bg_primary"])
        category_label.grid(row=2, column=0, sticky="w", padx=ModernTheme.SPACING["md"],
                           pady=ModernTheme.SPACING["sm"])
        self.category_combo = ttk.Combobox(parent, width=27, state="readonly", font=fonts["input"])
        self.category_combo["values"] = [
            "Food", "Transport", "Housing", "Utilities",
            "Entertainment", "Healthcare", "Education", "Shopping", "Insurance", "Other"
        ]
        self.category_combo.grid(row=2, column=1, padx=ModernTheme.SPACING["md"],
                                pady=ModernTheme.SPACING["sm"], sticky="ew")
        
        # Amount
        amount_label = tk.Label(parent, text="Amount (₹):", font=fonts["label"],
                               fg=palette["text_secondary"], bg=palette["bg_primary"])
        amount_label.grid(row=3, column=0, sticky="w", padx=ModernTheme.SPACING["md"],
                         pady=ModernTheme.SPACING["sm"])
        self.amount_entry = ttk.Entry(parent, width=27, font=fonts["input"])
        self.amount_entry.grid(row=3, column=1, padx=ModernTheme.SPACING["md"],
                              pady=ModernTheme.SPACING["sm"], sticky="ew")
        # Real-time validation
        self.amount_entry.bind("<KeyRelease>", lambda e: ValidationFeedback.validate_number(self.amount_entry, allow_negative=False, allow_decimal=True))
        amount_hint = tk.Label(parent, text="e.g., 150.50", font=fonts["body_sm"],
                              fg=palette["text_tertiary"], bg=palette["bg_primary"])
        amount_hint.grid(row=3, column=2, padx=ModernTheme.SPACING["md"], pady=ModernTheme.SPACING["sm"], sticky="w")
        
        # Currency
        currency_label = tk.Label(parent, text="Currency:", font=fonts["label"],
                                 fg=palette["text_secondary"], bg=palette["bg_primary"])
        currency_label.grid(row=4, column=0, sticky="w", padx=ModernTheme.SPACING["md"],
                           pady=ModernTheme.SPACING["sm"])
        self.currency_combo = ttk.Combobox(parent, width=27, state="readonly", font=fonts["input"])
        self.currency_combo["values"] = ["INR", "USD", "EUR", "GBP", "JPY", "AUD", "CAD"]
        self.currency_combo.set("INR")
        self.currency_combo.grid(row=4, column=1, padx=ModernTheme.SPACING["md"],
                                pady=ModernTheme.SPACING["sm"], sticky="ew")
        
        # Description
        desc_label = tk.Label(parent, text="Description:", font=fonts["label"],
                             fg=palette["text_secondary"], bg=palette["bg_primary"])
        desc_label.grid(row=5, column=0, sticky="w", padx=ModernTheme.SPACING["md"],
                       pady=ModernTheme.SPACING["sm"])
        self.description_entry = ttk.Entry(parent, width=27, font=fonts["input"])
        self.description_entry.grid(row=5, column=1, padx=ModernTheme.SPACING["md"],
                                   pady=ModernTheme.SPACING["sm"], sticky="ew")
        desc_hint = tk.Label(parent, text="Max 500 chars", font=fonts["body_sm"],
                            fg=palette["text_tertiary"], bg=palette["bg_primary"])
        desc_hint.grid(row=5, column=2, padx=ModernTheme.SPACING["md"], pady=ModernTheme.SPACING["sm"], sticky="w")
        
        # Tags
        tags_label = tk.Label(parent, text="Tags (optional):", font=fonts["label"],
                             fg=palette["text_secondary"], bg=palette["bg_primary"])
        tags_label.grid(row=6, column=0, sticky="w", padx=ModernTheme.SPACING["md"],
                       pady=ModernTheme.SPACING["sm"])
        self.tags_entry = ttk.Entry(parent, width=27, font=fonts["input"])
        self.tags_entry.grid(row=6, column=1, padx=ModernTheme.SPACING["md"],
                            pady=ModernTheme.SPACING["sm"], sticky="ew")
        tags_hint = tk.Label(parent, text="comma-separated", font=fonts["body_sm"],
                            fg=palette["text_tertiary"], bg=palette["bg_primary"])
        tags_hint.grid(row=6, column=2, padx=ModernTheme.SPACING["md"], pady=ModernTheme.SPACING["sm"], sticky="w")
        
        # Status label
        self.status_label = tk.Label(parent, text="", fg=palette["success"],
                                    font=fonts["body_sm"], bg=palette["bg_primary"])
        self.status_label.grid(row=7, column=0, columnspan=3, pady=ModernTheme.SPACING["sm"])
        
        # Buttons frame
        button_frame = tk.Frame(parent, bg=palette["bg_primary"])
        button_frame.grid(row=8, column=0, columnspan=3, pady=ModernTheme.SPACING["sm"])
        
        # Add button
        add_btn = ttk.Button(button_frame, text="Add Expense", command=self.add_expense)
        add_btn.pack(side=tk.LEFT, padx=ModernTheme.SPACING["md"])
        
        # Clear button  
        clear_btn = ttk.Button(button_frame, text="Clear Fields", command=self.clear_fields, style="Secondary.TButton")
        clear_btn.pack(side=tk.LEFT, padx=ModernTheme.SPACING["md"])
        
        # Configure column weights for responsiveness
        parent.columnconfigure(1, weight=1)

    def _create_view_tab(self, parent: ttk.Frame) -> None:
        """Create the View Expenses tab with modern styling."""
        palette = self.theme_manager.current_palette
        fonts = ModernTheme.FONTS
        
        title = tk.Label(parent, text="All Expenses", font=fonts["h4"],
                        fg=palette["primary"], bg=palette["bg_primary"])
        title.pack(pady=(0, ModernTheme.SPACING["lg"]))
        
        # Buttons
        btn_frame = tk.Frame(parent, bg=palette["bg_primary"])
        btn_frame.pack(fill=tk.X, pady=(0, ModernTheme.SPACING["lg"]))
        
        refresh_btn = ttk.Button(btn_frame, text="Refresh", command=self.refresh_view)
        refresh_btn.pack(side=tk.LEFT, padx=ModernTheme.SPACING["md"])
        
        export_btn = ttk.Button(btn_frame, text="Export to CSV", command=self.export_expenses)
        export_btn.pack(side=tk.LEFT, padx=ModernTheme.SPACING["md"])
        
        # Treeview with modern styling
        columns = ("ID", "Date", "Amount", "Category", "Description")
        self.view_tree = ttk.Treeview(parent, columns=columns, show="headings", height=15)
        
        for col, width in [("ID", 50), ("Date", 100), ("Amount", 100), ("Category", 100), ("Description", 250)]:
            self.view_tree.heading(col, text=col)
            self.view_tree.column(col, width=width)
        
        self.view_tree.pack(fill=tk.BOTH, expand=True, padx=ModernTheme.SPACING["md"])
        
        # Scrollbar
        sb = ttk.Scrollbar(parent, orient="vertical", command=self.view_tree.yview)
        self.view_tree.configure(yscroll=sb.set)
        sb.pack(side=tk.RIGHT, fill=tk.Y)

    def _create_search_manage_tab(self, parent: ttk.Frame) -> None:
        """Create the Search & Manage tab with modern styling."""
        palette = self.theme_manager.current_palette
        fonts = ModernTheme.FONTS
        
        title = tk.Label(parent, text="Search & Manage Expenses", font=fonts["h4"],
                        fg=palette["primary"], bg=palette["bg_primary"])
        title.pack(pady=(0, ModernTheme.SPACING["lg"]))
        
        # Search frame
        search_frame = ttk.LabelFrame(parent, text="Search by Keyword", padding="10")
        search_frame.pack(fill=tk.X, pady=(0, 15))
        
        ttk.Label(search_frame, text="Keyword:").pack(side=tk.LEFT, padx=5)
        self.search_entry = ttk.Entry(search_frame, width=30)
        self.search_entry.pack(side=tk.LEFT, padx=5)
        ttk.Button(search_frame, text="Search", command=self.search_expense).pack(side=tk.LEFT, padx=5)
        
        # Update frame
        update_frame = ttk.LabelFrame(parent, text="Update Expense", padding="10")
        update_frame.pack(fill=tk.X, pady=(0, 15))
        
        ttk.Label(update_frame, text="Expense ID:").pack(side=tk.LEFT, padx=5)
        self.update_id_entry = ttk.Entry(update_frame, width=10)
        self.update_id_entry.pack(side=tk.LEFT, padx=5)
        ttk.Button(update_frame, text="Load", command=self.load_expense_for_update).pack(side=tk.LEFT, padx=5)
        ttk.Button(update_frame, text="Update", command=self.update_expense).pack(side=tk.LEFT, padx=5)
        
        # Delete frame
        delete_frame = ttk.LabelFrame(parent, text="Delete Expense", padding="10")
        delete_frame.pack(fill=tk.X)
        
        ttk.Label(delete_frame, text="Expense ID:").pack(side=tk.LEFT, padx=5)
        self.delete_id_entry = ttk.Entry(delete_frame, width=10)
        self.delete_id_entry.pack(side=tk.LEFT, padx=5)
        ttk.Button(delete_frame, text="Delete", command=self.delete_expense).pack(side=tk.LEFT, padx=5)

    def _create_receipt_tab(self, parent: ttk.Frame) -> None:
        """Create the Receipt Upload tab with modern styling."""
        palette = self.theme_manager.current_palette
        fonts = ModernTheme.FONTS
        
        title = tk.Label(parent, text="Upload & Process Receipt", font=fonts["h4"],
                        fg=palette["primary"], bg=palette["bg_primary"])
        title.pack(pady=(0, ModernTheme.SPACING["lg"]))
        
        info = ttk.Label(parent, text="Upload a receipt image (PNG, JPG, BMP) to automatically extract expense details.",
                        foreground=palette["text_tertiary"], wraplength=400)
        info.pack(pady=(0, 15))
        
        ttk.Button(parent, text="Select Receipt Image", command=self.upload_receipt).pack(pady=10)
        
        # Use tk.Label for receipt status to support fg parameter
        self.receipt_status = tk.Label(parent, text="", fg=palette["text_tertiary"], 
                                      bg=palette["bg_primary"], wraplength=400, font=("Segoe UI", 9))
        self.receipt_status.pack(pady=10)

    def add_expense(self) -> None:
        """Add a new expense with comprehensive validation."""
        try:
            date_val = self.date_var.get()
            amount_str = self.amount_entry.get().strip()
            category = self.category_combo.get().strip()
            description = self.description_entry.get().strip()
            tags = self.tags_entry.get().strip()
            currency = self.currency_combo.get()
            
            # Validate inputs
            if not date_val:
                messagebox.showerror("Validation Error", "Please select a date.")
                return
            
            if not amount_str:
                messagebox.showerror("Validation Error", "Please enter an amount.")
                return
            
            try:
                amount = float(amount_str)
            except ValueError:
                messagebox.showerror("Validation Error", "Amount must be a valid number.")
                return
            
            if not category:
                category = categorize_expense(description)
                if category is None:
                    messagebox.showinfo("Choose a category", "Not sure about this one. Please choose the category.")
                    return
                self.category_combo.set(category)
            
            # Validate all fields
            # Note: validator expects currency before tags
            is_valid, error_msg = self.validator.validate_expense(
                date_val,
                amount,
                category,
                description,
                currency,
                tags,
            )
            if not is_valid:
                messagebox.showerror("Validation Error", error_msg)
                return
            
            # Insert expense
            if self.db.insert_expense(date_val, amount, category, description, "", tags, currency):
                palette = self.theme_manager.current_palette
                self.status_label.config(text="✓ Expense added successfully!", fg=palette["success"])
                # Show success toast notification
                self.toast.show(f"Added {category} ₹{amount}", duration=3000, toast_type="success")
                self.clear_fields()
                logging.info(f"Expense added: {category} ₹{amount}")
                self.on_change()
                # Auto-refresh views if they exist
                try:
                    self.refresh_view()
                except:
                    pass
            else:
                messagebox.showerror("Error", "Failed to add expense to database.")
                self.toast.show("Failed to add expense", duration=3000, toast_type="error")
        except Exception as e:
            logging.error(f"Error adding expense: {e}")
            messagebox.showerror("Error", f"Unexpected error: {e}")
            self.toast.show("An error occurred", duration=3000, toast_type="error")

    def clear_fields(self) -> None:
        """Clear all input fields."""
        self.date_entry.set_date(date.today())
        self.amount_entry.delete(0, tk.END)
        self.category_combo.set("")
        self.description_entry.delete(0, tk.END)
        self.tags_entry.delete(0, tk.END)
        self.currency_combo.set("INR")
        self.status_label.config(text="")
        # Clear validation styling
        ValidationFeedback.clear_validation(self.amount_entry)

    def refresh_view(self) -> None:
        """Refresh the view tab with current expenses."""
        try:
            # Show loading indicator
            loader = LoadingIndicator(self, "Loading expenses...")
            loader.show()
            
            # Clear existing items
            for item in self.view_tree.get_children():
                self.view_tree.delete(item)
            
            # Load expenses
            data = self.db.get_expenses()
            
            # Hide loader
            loader.hide()
            
            if not data:
                # Show empty state
                EmptyState.show(self.view_tree.master, 
                              icon="📊",
                              title="No Expenses Yet",
                              message="Start by adding your first expense in the 'Add Expense' tab",
                              action_text="Add Expense",
                              action_callback=lambda: self.notebook.select(0))
                return
            
            for row in data:
                self.view_tree.insert("", tk.END, values=row)
            
            self.toast.show(f"Loaded {len(data)} expenses", duration=2000, toast_type="info")
            
            logging.info(f"Loaded {len(data)} expenses in view")
        except Exception as e:
            logging.error(f"Error refreshing view: {e}")
            messagebox.showerror("Error", f"Failed to load expenses: {e}")

    def search_expense(self) -> None:
        """Search for expenses by keyword."""
        try:
            keyword = self.search_entry.get().strip()
            if not keyword:
                messagebox.showwarning("Search", "Please enter a search keyword.")
                return
            
            data = self.db.get_expenses()
            filtered = [r for r in data if keyword.lower() in str(r[4]).lower()]
            
            if not filtered:
                messagebox.showinfo("Search", f"No expenses found containing '{keyword}'.")
                return
            
            # Create result window
            result_win = tk.Toplevel(self)
            result_win.title(f"Search Results: '{keyword}'")
            result_win.geometry("800x400")
            
            columns = ("ID", "Date", "Amount", "Category", "Description")
            tree = ttk.Treeview(result_win, columns=columns, show="headings")
            
            for col, width in [("ID", 50), ("Date", 100), ("Amount", 100), ("Category", 100), ("Description", 250)]:
                tree.heading(col, text=col)
                tree.column(col, width=width)
            
            for row in filtered:
                tree.insert("", tk.END, values=row)
            
            tree.pack(fill=tk.BOTH, expand=True)
            sb = ttk.Scrollbar(result_win, orient="vertical", command=tree.yview)
            tree.configure(yscroll=sb.set)
            sb.pack(side=tk.RIGHT, fill=tk.Y)
            
            logging.info(f"Found {len(filtered)} expenses matching '{keyword}'")
        except Exception as e:
            logging.error(f"Error searching expenses: {e}")
            messagebox.showerror("Error", f"Search failed: {e}")

    def load_expense_for_update(self) -> None:
        """Copy a saved expense into the form, so it can be changed."""
        number = self.update_id_entry.get().strip()
        row = next((r for r in self.db.get_expenses() if str(r[0]) == number), None)
        if row is None:
            messagebox.showerror("Update Expense", f"No expense with ID {number or '(empty)'}.")
            return
        _, day, amount, category, description = row
        self.clear_fields()
        self.date_entry.set_date(date.fromisoformat(day))
        self.amount_entry.insert(0, f"{amount:.2f}")
        self.category_combo.set(category)
        self.description_entry.insert(0, description)
        self.notebook.select(0)
        messagebox.showinfo("Update Expense", "Change it here, then press Update in the Search & Manage tab.")

    def update_expense(self) -> None:
        """Update an existing expense record."""
        try:
            exp_id_str = self.update_id_entry.get().strip()
            if not exp_id_str:
                messagebox.showerror("Error", "Please enter an Expense ID.")
                return
            
            try:
                exp_id = int(exp_id_str)
            except ValueError:
                messagebox.showerror("Error", "Expense ID must be an integer.")
                return
            
            date_val = self.date_var.get()
            amount_str = self.amount_entry.get().strip()
            category = self.category_combo.get().strip()
            description = self.description_entry.get().strip()
            currency = self.currency_combo.get()
            
            if not all([date_val, amount_str, category]):
                messagebox.showerror("Error", "Please fill all required fields.")
                return
            
            try:
                amount = float(amount_str)
            except ValueError:
                messagebox.showerror("Error", "Amount must be a valid number.")
                return
            
            # Validate
            # Note: validator expects currency before tags
            is_valid, error_msg = self.validator.validate_expense(
                date_val,
                amount,
                category,
                description,
                currency,
                "",
            )
            if not is_valid:
                messagebox.showerror("Validation Error", error_msg)
                return
            
            if self.db.update_expense(exp_id, date_val, amount, category, description, currency):
                messagebox.showinfo("Success", f"Expense {exp_id} updated successfully!")
                self.update_id_entry.delete(0, tk.END)
                logging.info(f"Expense {exp_id} updated")
                self.on_change()
            else:
                messagebox.showerror("Error", f"Nothing was changed. Is there an expense with ID {exp_id}?")
        except Exception as e:
            logging.error(f"Error updating expense: {e}")
            messagebox.showerror("Error", f"Update failed: {e}")

    def delete_expense(self) -> None:
        """Delete an expense record with confirmation."""
        try:
            exp_id_str = self.delete_id_entry.get().strip()
            if not exp_id_str:
                messagebox.showerror("Error", "Please enter an Expense ID.")
                return
            
            try:
                exp_id = int(exp_id_str)
            except ValueError:
                messagebox.showerror("Error", "Expense ID must be an integer.")
                return
            
            # Confirm deletion
            if not messagebox.askyesno("Confirm", f"Are you sure you want to delete expense {exp_id}?"):
                return
            
            if self.db.delete_expense(exp_id):
                messagebox.showinfo("Success", f"Expense {exp_id} deleted successfully!")
                self.delete_id_entry.delete(0, tk.END)
                logging.info(f"Expense {exp_id} deleted")
                self.on_change()
            else:
                messagebox.showerror("Error", f"Nothing was deleted. There is no expense with ID {exp_id}.")
        except Exception as e:
            logging.error(f"Error deleting expense: {e}")
            messagebox.showerror("Error", f"Delete failed: {e}")

    def upload_receipt(self) -> None:
        """Upload and process a receipt image."""
        try:
            file_path = filedialog.askopenfilename(
                title="Select Receipt Image",
                filetypes=[("Image Files", "*.png *.jpg *.jpeg *.bmp")]
            )
            if not file_path:
                return
            
            palette = self.theme_manager.current_palette
            self.receipt_status.config(text="Processing receipt...", fg=palette["warning"])
            self.receipt_status.update()
            
            receipt_data = process_receipt(file_path)
            if receipt_data:
                self.receipt_status.config(text="✓ Receipt processed successfully! Check Add Expense tab.", fg=palette["success"])
                
                # Populate fields
                if "amount" in receipt_data:
                    self.amount_entry.delete(0, tk.END)
                    self.amount_entry.insert(0, str(receipt_data["amount"]).replace("₹", ""))
                if "date" in receipt_data:
                    self.date_var.set(receipt_data["date"])
                if "description" in receipt_data:
                    self.description_entry.delete(0, tk.END)
                    self.description_entry.insert(0, receipt_data["description"][:100])
                if "category" in receipt_data:
                    self.category_combo.set(receipt_data["category"])
                
                # Switch to Add Expense tab
                self.notebook.select(0)
            else:
                palette = self.theme_manager.current_palette
                self.receipt_status.config(text="Could not extract data from receipt. Manual entry required.", fg=palette["danger"])
                logging.warning("Receipt OCR failed")
        except Exception as e:
            logging.error(f"Error processing receipt: {e}")
            palette = self.theme_manager.current_palette
            self.receipt_status.config(text=f"Error: {e}", fg=palette["danger"])

    def export_expenses(self) -> None:
        """Export expenses to CSV file."""
        try:
            import csv
            from datetime import datetime
            
            data = self.db.get_expenses()
            if not data:
                messagebox.showinfo("Export", "No expenses to export.")
                return
            
            file_path = filedialog.asksaveasfilename(
                defaultextension=".csv",
                filetypes=[("CSV Files", "*.csv")],
                initialfile=f"expenses_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv"
            )
            
            if not file_path:
                return
            
            with open(file_path, 'w', newline='', encoding='utf-8') as csvfile:
                writer = csv.writer(csvfile)
                writer.writerow(["ID", "Date", "Amount (₹)", "Category", "Description"])
                for row in data:
                    writer.writerow(row)
            
            messagebox.showinfo("Export", f"Expenses exported to {file_path}")
            logging.info(f"Exported {len(data)} expenses to {file_path}")
        except Exception as e:
            logging.error(f"Error exporting expenses: {e}")
            messagebox.showerror("Export Error", f"Failed to export: {e}")

