import tkinter as tk
from datetime import date
from tkinter import messagebox, ttk

from .categories import CATEGORIES, suggest_category
from .groups import Groups
from .splitting import split, to_cents

METHODS = {"Equally": "equal", "Exact amounts": "exact", "Percentages": "percent", "Shares": "shares"}


def money(cents):
    return f"₹{cents / 100:,.2f}"


class SharedFrame(ttk.Frame):
    """Groups, shared expenses, who owes whom, and settling up."""

    def __init__(self, parent, db, *args, on_change=lambda: None, **kwargs):
        super().__init__(parent, padding="20", *args, **kwargs)
        self.groups = Groups(db)
        self.on_change = on_change
        self.group_id = None
        self.columnconfigure(1, weight=1)
        self.rowconfigure(1, weight=1)
        self.create_widgets()
        self.load_groups()

    def create_widgets(self):
        top = ttk.Frame(self)
        top.grid(row=0, column=0, columnspan=2, sticky="ew", pady=(0, 15))
        ttk.Label(top, text="Group:").pack(side=tk.LEFT)
        self.group_combo = ttk.Combobox(top, state="readonly", width=22)
        self.group_combo.pack(side=tk.LEFT, padx=(5, 25))
        self.group_combo.bind("<<ComboboxSelected>>", lambda _: self.show_group())
        ttk.Label(top, text="New group:").pack(side=tk.LEFT)
        self.group_name = ttk.Entry(top, width=18)
        self.group_name.pack(side=tk.LEFT, padx=5)
        ttk.Label(top, text="People, with commas:").pack(side=tk.LEFT)
        self.group_people = ttk.Entry(top, width=28)
        self.group_people.pack(side=tk.LEFT, padx=5)
        ttk.Button(top, text="Create", command=self.create_group).pack(side=tk.LEFT)

        form = ttk.LabelFrame(self, text="Add a shared expense", padding=12)
        form.grid(row=1, column=0, sticky="ns", padx=(0, 20))
        self.description = ttk.Entry(form, width=24)
        self.amount = ttk.Entry(form, width=24)
        self.category = ttk.Combobox(form, values=CATEGORIES, width=21)
        self.paid_by = ttk.Combobox(form, state="readonly", width=21)
        self.method = ttk.Combobox(form, state="readonly", values=list(METHODS), width=21)
        self.method.set("Equally")
        self.method.bind("<<ComboboxSelected>>", lambda _: self.show_people())
        fields = [("What for:", self.description), ("Amount:", self.amount), ("Category:", self.category),
                  ("Paid by:", self.paid_by), ("Split:", self.method)]
        for row, (label, field) in enumerate(fields):
            ttk.Label(form, text=label).grid(row=row, column=0, sticky="e", padx=5, pady=4)
            field.grid(row=row, column=1, pady=4)
        self.hint = ttk.Label(form, wraplength=260)
        self.hint.grid(row=5, column=0, columnspan=2, pady=(10, 4))
        self.people_frame = ttk.Frame(form)
        self.people_frame.grid(row=6, column=0, columnspan=2)
        ttk.Button(form, text="Add shared expense", command=self.add_expense).grid(row=7, column=0, columnspan=2, pady=12)

        right = ttk.Frame(self)
        right.grid(row=1, column=1, sticky="nsew")
        self.summary = ttk.Label(right, font=("Segoe UI", 14, "bold"))
        self.summary.pack(anchor="w", pady=(0, 8))
        columns = ("Date", "What for", "Paid by", "Total", "Your share")
        self.table = ttk.Treeview(right, columns=columns, show="headings", height=10)
        for column in columns:
            self.table.heading(column, text=column)
            self.table.column(column, width=110, anchor="e" if column in ("Total", "Your share") else "w")
        self.table.pack(fill=tk.BOTH, expand=True)
        ttk.Button(right, text="Delete selected expense", command=self.delete_expense).pack(anchor="w", pady=6)
        ttk.Label(right, text="To settle up", font=("Segoe UI", 12, "bold")).pack(anchor="w", pady=(10, 4))
        self.settle_list = tk.Listbox(right, height=5, font=("Segoe UI", 10))
        self.settle_list.pack(fill=tk.X)
        ttk.Button(right, text="Mark selected as paid", command=self.mark_paid).pack(anchor="w", pady=6)

    def load_groups(self, select=None):
        self.all_groups = self.groups.all()
        self.group_combo["values"] = [name for _, name in self.all_groups]
        if self.all_groups:
            index = next((i for i, (g, _) in enumerate(self.all_groups) if g == select), 0)
            self.group_combo.current(index)
        self.show_group()

    def create_group(self):
        try:
            group_id = self.groups.add_group(self.group_name.get(), self.group_people.get().split(","))
        except ValueError as error:
            messagebox.showerror("Group", str(error))
            return
        self.group_name.delete(0, tk.END)
        self.group_people.delete(0, tk.END)
        self.load_groups(select=group_id)

    def show_group(self):
        index = self.group_combo.current()
        self.group_id = self.all_groups[index][0] if index >= 0 else None
        self.people = self.groups.people(self.group_id) if self.group_id else []
        self.paid_by["values"] = self.people
        self.paid_by.set(self.people[0] if self.people else "")
        self.show_people()
        self.refresh()

    def show_people(self):
        for widget in self.people_frame.winfo_children():
            widget.destroy()
        how = METHODS[self.method.get()]
        self.hint["text"] = {"equal": "Choose who takes part.", "exact": "Enter each person's amount.",
                             "percent": "Enter each person's percentage. They must add up to 100.",
                             "shares": "Enter shares, such as 2 for a couple and 1 for one person."}[how]
        self.values = {}
        for row, person in enumerate(self.people):
            if how == "equal":
                self.values[person] = tk.IntVar(self, value=1)
                ttk.Checkbutton(self.people_frame, text=person, variable=self.values[person]).grid(row=row, sticky="w")
            else:
                self.values[person] = tk.StringVar(self, value="1" if how == "shares" else "0")
                ttk.Label(self.people_frame, text=person).grid(row=row, column=0, sticky="e", padx=5)
                ttk.Entry(self.people_frame, textvariable=self.values[person], width=10).grid(row=row, column=1, pady=2)

    def read_values(self, how):
        if how in ("exact", "percent"):
            return {p: to_cents(v.get() or "0") for p, v in self.values.items()}
        try:
            return {p: int(v.get() or 0) for p, v in self.values.items()}
        except ValueError:
            raise ValueError("Shares must be whole numbers.") from None

    def add_expense(self):
        if not self.group_id:
            messagebox.showinfo("Group", "Create a group first.")
            return
        how, description = METHODS[self.method.get()], self.description.get().strip()
        try:
            shares = split(to_cents(self.amount.get()), how, self.read_values(how))
            category = self.category.get().strip() or suggest_category(description)
            if category is None:
                messagebox.showinfo("Choose a category", "Not sure about this one. Please choose the category.")
                return
            self.groups.add_expense(self.group_id, date.today().isoformat(), description, category, self.paid_by.get(), shares)
        except ValueError as error:
            messagebox.showerror("Shared expense", str(error))
            return
        for field in (self.description, self.amount):
            field.delete(0, tk.END)
        self.category.set("")
        self.show_people()
        self.refresh()
        self.on_change()

    def delete_expense(self):
        for item in self.table.selection():
            self.groups.delete_expense(int(item))
        self.refresh()
        self.on_change()

    def mark_paid(self):
        selected = self.settle_list.curselection()
        if not selected:
            messagebox.showinfo("Settle up", "Choose a payment from the list first.")
            return
        self.groups.add_payment(self.group_id, date.today().isoformat(), *self.to_settle[selected[0]])
        self.refresh()

    def refresh(self):
        self.table.delete(*self.table.get_children())
        self.settle_list.delete(0, tk.END)
        self.to_settle = []
        if not self.group_id:
            self.summary["text"] = "Create a group to share expenses."
            return
        for shared_id, day, text, paid_by, total, yours in self.groups.expenses(self.group_id):
            self.table.insert("", tk.END, iid=str(shared_id), values=(day, text, paid_by, money(total), money(yours)))
        yours = self.groups.balances(self.group_id)["You"]
        self.summary["text"] = (f"You are owed {money(yours)}" if yours > 0 else
                                f"You owe {money(-yours)}" if yours < 0 else "You are settled up")
        self.to_settle = self.groups.settle_up(self.group_id)
        for payer, receiver, cents in self.to_settle:
            self.settle_list.insert(tk.END, f"{payer} {'pay' if payer == 'You' else 'pays'} {'you' if receiver == 'You' else receiver} {money(cents)}")
        if not self.to_settle:
            self.settle_list.insert(tk.END, "Everyone is settled up.")
