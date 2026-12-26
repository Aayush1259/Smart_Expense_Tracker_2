"""Saves groups, shared expenses and payments between people."""
from .splitting import balances, settle_up

YOU = "You"


class Groups:
    def __init__(self, db):
        self.db = db
        self.conn = db.conn
        self.conn.execute("PRAGMA foreign_keys = ON")
        self.conn.executescript("""
            CREATE TABLE IF NOT EXISTS groups (id INTEGER PRIMARY KEY, name TEXT NOT NULL UNIQUE);
            CREATE TABLE IF NOT EXISTS members (
                group_id INTEGER NOT NULL REFERENCES groups(id) ON DELETE CASCADE,
                name TEXT NOT NULL, PRIMARY KEY (group_id, name));
            CREATE TABLE IF NOT EXISTS shared_expenses (
                id INTEGER PRIMARY KEY, group_id INTEGER NOT NULL REFERENCES groups(id) ON DELETE CASCADE,
                date TEXT NOT NULL, description TEXT NOT NULL, category TEXT NOT NULL, paid_by TEXT NOT NULL,
                expense_id INTEGER);
            CREATE TABLE IF NOT EXISTS shares (
                shared_id INTEGER NOT NULL REFERENCES shared_expenses(id) ON DELETE CASCADE,
                name TEXT NOT NULL, cents INTEGER NOT NULL CHECK (cents >= 0), PRIMARY KEY (shared_id, name));
            CREATE TABLE IF NOT EXISTS payments (
                id INTEGER PRIMARY KEY, group_id INTEGER NOT NULL REFERENCES groups(id) ON DELETE CASCADE,
                date TEXT NOT NULL, payer TEXT NOT NULL, receiver TEXT NOT NULL, cents INTEGER NOT NULL CHECK (cents > 0));
        """)

    def add_group(self, name, others):
        name, others = name.strip(), [o.strip() for o in others if o.strip()]
        people = [YOU] + others
        if not name or not others:
            raise ValueError("Enter a group name and at least one other person.")
        if len({p.lower() for p in people}) != len(people):
            raise ValueError("Each person needs a different name.")
        if self.conn.execute("SELECT 1 FROM groups WHERE name = ?", (name,)).fetchone():
            raise ValueError("You already have a group with that name.")
        with self.conn:
            group_id = self.conn.execute("INSERT INTO groups (name) VALUES (?)", (name,)).lastrowid
            self.conn.executemany("INSERT INTO members VALUES (?, ?)", [(group_id, p) for p in people])
        return group_id

    def all(self):
        return self.conn.execute("SELECT id, name FROM groups ORDER BY id").fetchall()

    def people(self, group_id):
        return [r[0] for r in self.conn.execute("SELECT name FROM members WHERE group_id = ? ORDER BY rowid", (group_id,))]

    def add_expense(self, group_id, date, description, category, paid_by, shares):
        """Save a shared expense. Your own share is also added to your personal spending."""
        if not description.strip():
            raise ValueError("Enter what the expense was for.")
        with self.conn:
            expense_id = None
            if shares.get(YOU):
                expense_id = self.conn.execute(
                    "INSERT INTO expenses (date, amount, category, description) VALUES (?, ?, ?, ?)",
                    (date, shares[YOU] / 100, category, f"{description} (your share)")).lastrowid
            shared_id = self.conn.execute(
                "INSERT INTO shared_expenses (group_id, date, description, category, paid_by, expense_id) "
                "VALUES (?, ?, ?, ?, ?, ?)", (group_id, date, description, category, paid_by, expense_id)).lastrowid
            self.conn.executemany("INSERT INTO shares VALUES (?, ?, ?)", [(shared_id, p, c) for p, c in shares.items() if c])
        return shared_id

    def delete_expense(self, shared_id):
        """Remove a shared expense and your share of it."""
        with self.conn:
            row = self.conn.execute("SELECT expense_id FROM shared_expenses WHERE id = ?", (shared_id,)).fetchone()
            if row:
                self.conn.execute("DELETE FROM expenses WHERE id = ?", (row[0],))
                self.conn.execute("DELETE FROM shared_expenses WHERE id = ?", (shared_id,))
        return row is not None

    def expenses(self, group_id):
        """Newest first: (id, date, description, who paid, total in cents, your share in cents)."""
        return self.conn.execute("""
            SELECT e.id, e.date, e.description, e.paid_by, SUM(s.cents), SUM(CASE WHEN s.name = ? THEN s.cents ELSE 0 END)
            FROM shared_expenses e JOIN shares s ON s.shared_id = e.id
            WHERE e.group_id = ? GROUP BY e.id ORDER BY e.date DESC, e.id DESC""", (YOU, group_id)).fetchall()

    def add_payment(self, group_id, date, payer, receiver, cents):
        with self.conn:
            self.conn.execute("INSERT INTO payments (group_id, date, payer, receiver, cents) VALUES (?, ?, ?, ?, ?)",
                              (group_id, date, payer, receiver, cents))

    def balances(self, group_id):
        shares = {}
        rows = self.conn.execute("""
            SELECT e.id, e.paid_by, s.name, s.cents FROM shared_expenses e JOIN shares s ON s.shared_id = e.id
            WHERE e.group_id = ?""", (group_id,))
        for shared_id, paid_by, name, cents in rows:
            shares.setdefault(shared_id, (paid_by, {}))[1][name] = cents
        payments = self.conn.execute("SELECT payer, receiver, cents FROM payments WHERE group_id = ?", (group_id,)).fetchall()
        return balances(self.people(group_id), shares.values(), payments)

    def settle_up(self, group_id):
        return settle_up(self.balances(group_id))
