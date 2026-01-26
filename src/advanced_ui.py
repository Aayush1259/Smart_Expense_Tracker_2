"""
Advanced UI/UX Features Module

Provides:
- Quick action dialogs
- Keyboard shortcuts manager
- Context menus
- Auto-refresh handlers
- Smooth transitions
"""

import tkinter as tk
from tkinter import ttk, messagebox, simpledialog
from typing import Callable, Dict, Any, Optional
from datetime import datetime


class QuickActionDialog:
    """Quick add/edit dialog for common operations."""
    
    @staticmethod
    def show_quick_add(parent: tk.Widget, db: Any, on_success: Optional[Callable] = None) -> None:
        """Show quick add expense dialog."""
        dialog = tk.Toplevel(parent)
        dialog.title("Quick Add Expense")
        dialog.transient(parent)
        dialog.grab_set()
        
        # Center the dialog
        dialog_width = 450
        dialog_height = 420
        x = parent.winfo_rootx() + (parent.winfo_width() // 2) - (dialog_width // 2)
        y = parent.winfo_rooty() + (parent.winfo_height() // 2) - (dialog_height // 2)
        dialog.geometry(f"{dialog_width}x{dialog_height}+{x}+{y}")
        dialog.resizable(False, False)
        
        # Content frame
        content = tk.Frame(dialog, bg="white", padx=30, pady=30)
        content.pack(fill=tk.BOTH, expand=True)
        
        # Title
        tk.Label(content, text="⚡ Quick Add Expense", 
                font=("Segoe UI", 14, "bold"), bg="white", fg="#4A90E2").pack(pady=(0, 20))
        
        # Amount
        tk.Label(content, text="Amount (₹):", font=("Segoe UI", 10), bg="white").pack(anchor="w")
        amount_entry = ttk.Entry(content, font=("Segoe UI", 11), width=35)
        amount_entry.pack(pady=(5, 15), ipady=5)
        amount_entry.focus_set()
        
        # Category
        tk.Label(content, text="Category:", font=("Segoe UI", 10), bg="white").pack(anchor="w")
        category_var = tk.StringVar(value="Food")
        categories = ["Food", "Transport", "Housing", "Utilities", "Entertainment", 
                     "Healthcare", "Education", "Shopping", "Insurance", "Other"]
        category_combo = ttk.Combobox(content, textvariable=category_var, values=categories, 
                                     font=("Segoe UI", 11), width=33, state="readonly")
        category_combo.pack(pady=(5, 15), ipady=5)
        
        # Description
        tk.Label(content, text="Description:", font=("Segoe UI", 10), bg="white").pack(anchor="w")
        desc_entry = ttk.Entry(content, font=("Segoe UI", 11), width=35)
        desc_entry.pack(pady=(5, 15), ipady=5)
        
        # Date (today by default)
        tk.Label(content, text="Date:", font=("Segoe UI", 10), bg="white").pack(anchor="w")
        date_entry = ttk.Entry(content, font=("Segoe UI", 11), width=35)
        date_entry.insert(0, datetime.now().strftime("%Y-%m-%d"))
        date_entry.pack(pady=(5, 20), ipady=5)
        
        # Status label
        status_label = tk.Label(content, text="", font=("Segoe UI", 9), bg="white")
        status_label.pack()
        
        # Buttons
        btn_frame = tk.Frame(content, bg="white")
        btn_frame.pack(pady=(10, 0))
        
        def submit():
            try:
                amount = float(amount_entry.get().strip())
                category = category_var.get()
                description = desc_entry.get().strip()
                date_val = date_entry.get().strip()
                
                if not description:
                    description = f"{category} expense"
                
                if db.insert_expense(date_val, amount, category, description, "", "", "INR"):
                    status_label.config(text="✓ Added successfully!", fg="#52C41A")
                    dialog.after(800, dialog.destroy)
                    if on_success:
                        on_success()
                else:
                    status_label.config(text="✗ Failed to add", fg="#FF4D4F")
            except ValueError:
                status_label.config(text="✗ Invalid amount", fg="#FF4D4F")
        
        # Submit button
        submit_btn = tk.Button(btn_frame, text="Add Expense", command=submit,
                              bg="#52C41A", fg="white", font=("Segoe UI", 11, "bold"),
                              relief=tk.FLAT, padx=30, pady=10, cursor="hand2")
        submit_btn.pack(side=tk.LEFT, padx=5)
        
        # Cancel button
        cancel_btn = tk.Button(btn_frame, text="Cancel", command=dialog.destroy,
                              bg="#999999", fg="white", font=("Segoe UI", 11),
                              relief=tk.FLAT, padx=30, pady=10, cursor="hand2")
        cancel_btn.pack(side=tk.LEFT, padx=5)
        
        # Keyboard shortcuts
        amount_entry.bind("<Return>", lambda e: category_combo.focus_set())
        desc_entry.bind("<Return>", lambda e: submit())
        dialog.bind("<Escape>", lambda e: dialog.destroy())
        
        # Hover effects
        def on_enter_submit(e):
            submit_btn.config(bg="#42A110")
        def on_leave_submit(e):
            submit_btn.config(bg="#52C41A")
        submit_btn.bind("<Enter>", on_enter_submit)
        submit_btn.bind("<Leave>", on_leave_submit)


class ContextMenu:
    """Right-click context menu for data grids."""
    
    @staticmethod
    def create_for_treeview(treeview: ttk.Treeview, actions: Dict[str, Callable]) -> None:
        """
        Create context menu for a treeview widget.
        
        Args:
            treeview: The treeview widget
            actions: Dictionary of {label: callback} for menu items
        """
        menu = tk.Menu(treeview, tearoff=0)
        
        for label, callback in actions.items():
            if label == "separator":
                menu.add_separator()
            else:
                menu.add_command(label=label, command=callback)
        
        def show_menu(event):
            # Select item under cursor
            item = treeview.identify_row(event.y)
            if item:
                treeview.selection_set(item)
                menu.post(event.x_root, event.y_root)
        
        treeview.bind("<Button-3>", show_menu)  # Right-click
        treeview.bind("<Control-Button-1>", show_menu)  # Ctrl+click (Mac)


class KeyboardShortcutsManager:
    """Centralized keyboard shortcuts management."""
    
    def __init__(self, root: tk.Widget):
        self.root = root
        self.shortcuts: Dict[str, tuple] = {}
    
    def register(self, key: str, description: str, callback: Callable) -> None:
        """
        Register a keyboard shortcut.
        
        Args:
            key: Key combination (e.g., "<Control-n>")
            description: Description of the action
            callback: Function to call
        """
        self.shortcuts[key] = (description, callback)
        self.root.bind(key, lambda e: callback())
        # Also bind uppercase version
        if key.startswith("<Control-") and len(key) == 11:
            upper_key = key[:-1] + key[-1].upper() + ">"
            self.root.bind(upper_key, lambda e: callback())
    
    def show_help(self) -> None:
        """Show keyboard shortcuts help dialog."""
        help_window = tk.Toplevel(self.root)
        help_window.title("Keyboard Shortcuts")
        help_window.geometry("500x400")
        help_window.transient(self.root)
        
        # Content
        content = tk.Frame(help_window, bg="white", padx=20, pady=20)
        content.pack(fill=tk.BOTH, expand=True)
        
        # Title
        tk.Label(content, text="⌨️ Keyboard Shortcuts", 
                font=("Segoe UI", 14, "bold"), bg="white", fg="#4A90E2").pack(pady=(0, 20))
        
        # Shortcuts list
        list_frame = tk.Frame(content, bg="white")
        list_frame.pack(fill=tk.BOTH, expand=True)
        
        for key, (desc, _) in self.shortcuts.items():
            row = tk.Frame(list_frame, bg="white")
            row.pack(fill=tk.X, pady=5)
            
            # Key display
            key_display = key.replace("<Control-", "Ctrl+").replace(">", "").upper()
            tk.Label(row, text=key_display, font=("Segoe UI", 10, "bold"),
                    bg="#E8F4F8", fg="#4A90E2", padx=10, pady=5, relief=tk.FLAT).pack(side=tk.LEFT)
            
            # Description
            tk.Label(row, text=desc, font=("Segoe UI", 10), bg="white").pack(side=tk.LEFT, padx=15)
        
        # Close button
        tk.Button(content, text="Close", command=help_window.destroy,
                 bg="#4A90E2", fg="white", font=("Segoe UI", 11),
                 relief=tk.FLAT, padx=30, pady=10, cursor="hand2").pack(pady=(20, 0))


class AutoRefreshManager:
    """Manage auto-refresh of data displays."""
    
    def __init__(self):
        self.refresh_callbacks: Dict[str, Callable] = {}
        self.refresh_ids: Dict[str, Any] = {}
    
    def register(self, name: str, callback: Callable, interval: int = 30000) -> None:
        """
        Register an auto-refresh callback.
        
        Args:
            name: Unique name for this refresh task
            callback: Function to call for refresh
            interval: Refresh interval in milliseconds
        """
        self.refresh_callbacks[name] = callback
        # Don't auto-start, let user trigger
    
    def start(self, name: str, root: tk.Widget, interval: int = 30000) -> None:
        """Start auto-refresh for a registered callback."""
        if name in self.refresh_callbacks:
            def refresh_loop():
                self.refresh_callbacks[name]()
                self.refresh_ids[name] = root.after(interval, refresh_loop)
            refresh_loop()
    
    def stop(self, name: str, root: tk.Widget) -> None:
        """Stop auto-refresh for a callback."""
        if name in self.refresh_ids:
            root.after_cancel(self.refresh_ids[name])
            del self.refresh_ids[name]
    
    def stop_all(self, root: tk.Widget) -> None:
        """Stop all auto-refresh tasks."""
        for name in list(self.refresh_ids.keys()):
            self.stop(name, root)


class QuickFilters:
    """Quick filter presets for common date ranges."""
    
    @staticmethod
    def create_filter_buttons(parent: tk.Widget, on_filter: Callable) -> tk.Frame:
        """
        Create quick filter buttons.
        
        Args:
            parent: Parent widget
            on_filter: Callback that receives (start_date, end_date)
        
        Returns:
            Frame containing the buttons
        """
        from datetime import datetime, timedelta
        
        frame = tk.Frame(parent, bg="#F5F5F5")
        frame.pack(fill=tk.X, pady=10, padx=10)
        
        tk.Label(frame, text="Quick Filters:", font=("Segoe UI", 10, "bold"),
                bg="#F5F5F5", fg="#666666").pack(side=tk.LEFT, padx=10)
        
        filters = [
            ("Today", 0),
            ("This Week", 7),
            ("This Month", 30),
            ("Last 3 Months", 90),
            ("This Year", 365)
        ]
        
        for label, days in filters:
            btn = tk.Button(frame, text=label, font=("Segoe UI", 9),
                          bg="white", fg="#4A90E2", relief=tk.FLAT,
                          padx=15, pady=5, cursor="hand2",
                          command=lambda d=days: QuickFilters._apply_filter(d, on_filter))
            btn.pack(side=tk.LEFT, padx=3)
            
            # Hover effect
            def on_enter(e, b=btn):
                b.config(bg="#E8F4F8")
            def on_leave(e, b=btn):
                b.config(bg="white")
            btn.bind("<Enter>", on_enter)
            btn.bind("<Leave>", on_leave)
        
        return frame
    
    @staticmethod
    def _apply_filter(days: int, callback: Callable) -> None:
        """Apply a date filter."""
        from datetime import datetime, timedelta
        end_date = datetime.now()
        start_date = end_date - timedelta(days=days)
        callback(start_date.strftime("%Y-%m-%d"), end_date.strftime("%Y-%m-%d"))
