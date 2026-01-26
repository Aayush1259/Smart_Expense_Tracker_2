"""
Database Module

Handles SQLite operations for the Expense Tracker application.
Integrates currency conversion, validation, and data integrity features.
"""

import sqlite3
import logging
from pathlib import Path
from typing import List, Tuple, Any, Optional
from currency_converter import CurrencyConverter
from validators import ExpenseValidator

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"

logging.basicConfig(level=logging.INFO, format='%(asctime)s %(levelname)s:%(message)s')


class Database:
    def __init__(self) -> None:
        """Initialize the database connection and create the expenses table if it does not exist."""
        try:
            db_path = DATA_DIR / "expense_tracker.db"
            db_path.parent.mkdir(parents=True, exist_ok=True)
            self.conn: Optional[sqlite3.Connection] = sqlite3.connect(db_path)
            self.cursor = self.conn.cursor()
            self.currency_converter = CurrencyConverter()
            self.validator = ExpenseValidator()
            self._create_expenses_table()
            self._create_indexes()
            self.conn.commit()
            logging.info("Database initialized successfully")
        except sqlite3.Error as e:
            logging.error("Database connection error: %s", e)
            self.conn = None
            self.currency_converter = CurrencyConverter()
            self.validator = ExpenseValidator()

    def _create_expenses_table(self) -> None:
        """
        Create the expenses table with necessary columns and constraints.
        Includes input validation, proper data types, and foreign key support.
        """
        create_table_query = '''
            CREATE TABLE IF NOT EXISTS expenses (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                date TEXT NOT NULL CHECK(date LIKE '____-__-__'),
                amount REAL NOT NULL CHECK(amount > 0 AND amount < 1000000),
                category TEXT NOT NULL,
                description TEXT DEFAULT '' CHECK(LENGTH(description) <= 500),
                receipt_path TEXT DEFAULT '',
                tags TEXT DEFAULT '' CHECK(LENGTH(tags) <= 200),
                currency TEXT DEFAULT 'INR',
                created_date TEXT DEFAULT CURRENT_TIMESTAMP,
                updated_date TEXT DEFAULT CURRENT_TIMESTAMP
            )
        '''
        try:
            self.cursor.execute(create_table_query)
            logging.info("Expenses table created or already exists")
            
            # Migrate existing table if needed - add missing currency column
            try:
                self.cursor.execute("ALTER TABLE expenses ADD COLUMN currency TEXT DEFAULT 'INR'")
                self.conn.commit()
                logging.info("Added currency column to expenses table")
            except sqlite3.OperationalError:
                # Column already exists, ignore
                pass
        except sqlite3.Error as e:
            logging.error("Error creating expenses table: %s", e)

    def _create_indexes(self) -> None:
        """Create indexes for frequently queried columns to improve performance."""
        indexes = [
            "CREATE INDEX IF NOT EXISTS idx_date ON expenses(date)",
            "CREATE INDEX IF NOT EXISTS idx_category ON expenses(category)",
            "CREATE INDEX IF NOT EXISTS idx_amount ON expenses(amount)"
        ]
        try:
            for index_query in indexes:
                self.cursor.execute(index_query)
            self.conn.commit()
            logging.info("Database indexes created")
        except sqlite3.Error as e:
            logging.error("Error creating indexes: %s", e)

    def insert_expense(
        self,
        date: str,
        amount: float,
        category: str,
        description: str,
        receipt_path: str = "",
        tags: str = "",
        currency: str = "INR"
    ) -> bool:
        """
        Insert a new expense record after validation and currency conversion.
        
        Args:
            date: Date in YYYY-MM-DD format
            amount: Expense amount
            category: Expense category
            description: Expense description
            receipt_path: Optional path to receipt image
            tags: Optional comma-separated tags
            currency: Currency code (default INR)
        
        Returns:
            True if insertion successful, False otherwise
        """
        try:
            # Validate all inputs
            # Note: validator expects currency before tags
            is_valid, error_msg = self.validator.validate_expense(
                date,
                amount,
                category,
                description,
                currency,
                tags,
            )
            if not is_valid:
                logging.error(f"Validation error: {error_msg}")
                return False
            
            # Convert currency to INR if needed
            if currency != "INR":
                amount_in_inr = self.currency_converter.convert_amount(amount, currency, "INR")
                if amount_in_inr is None:
                    logging.error(f"Currency conversion failed for {currency}")
                    return False
            else:
                amount_in_inr = amount
            
            query = """
                INSERT INTO expenses (date, amount, category, description, receipt_path, tags, currency)
                VALUES (?, ?, ?, ?, ?, ?, ?)
            """
            self.cursor.execute(query, (date, amount_in_inr, category, description, receipt_path, tags, currency))
            self.conn.commit()
            logging.info(f"Expense inserted: {category} ₹{amount_in_inr}")
            return True
        except sqlite3.Error as e:
            logging.error("Insert error: %s", e)
            return False
        except Exception as e:
            logging.error(f"Unexpected error during insert: {e}")
            return False

    def get_expenses(self) -> List[Tuple[Any, ...]]:
        """
        Retrieve all expense records from the database.
        
        Returns:
            List of expense tuples (id, date, amount, category, description)
        """
        try:
            self.cursor.execute(
                "SELECT id, date, amount, category, description FROM expenses ORDER BY date DESC"
            )
            expenses = self.cursor.fetchall()
            logging.info(f"Retrieved {len(expenses)} expenses from database")
            return expenses
        except sqlite3.Error as e:
            logging.error("Get expenses error: %s", e)
            return []

    def get_expenses_by_category(self, category: str) -> List[Tuple[Any, ...]]:
        """
        Retrieve expenses filtered by category.
        
        Args:
            category: Category to filter by
        
        Returns:
            List of expense tuples matching the category
        """
        try:
            self.cursor.execute(
                "SELECT id, date, amount, category, description FROM expenses WHERE category = ? ORDER BY date DESC",
                (category,)
            )
            expenses = self.cursor.fetchall()
            return expenses
        except sqlite3.Error as e:
            logging.error("Get expenses by category error: %s", e)
            return []

    def get_expenses_by_date_range(self, start_date: str, end_date: str) -> List[Tuple[Any, ...]]:
        """
        Retrieve expenses within a date range.
        
        Args:
            start_date: Start date (YYYY-MM-DD)
            end_date: End date (YYYY-MM-DD)
        
        Returns:
            List of expense tuples within the date range
        """
        try:
            self.cursor.execute(
                "SELECT id, date, amount, category, description FROM expenses WHERE date BETWEEN ? AND ? ORDER BY date DESC",
                (start_date, end_date)
            )
            expenses = self.cursor.fetchall()
            return expenses
        except sqlite3.Error as e:
            logging.error("Get expenses by date range error: %s", e)
            return []

    def delete_expense(self, expense_id: int) -> bool:
        """Delete an expense record by its ID."""
        try:
            self.cursor.execute("DELETE FROM expenses WHERE id = ?", (expense_id,))
            self.conn.commit()
            logging.info(f"Expense {expense_id} deleted")
            return True
        except sqlite3.Error as e:
            logging.error("Delete error: %s", e)
            return False

    def update_expense(
        self,
        expense_id: int,
        date: str,
        amount: float,
        category: str,
        description: str,
        currency: str = "INR"
    ) -> bool:
        """
        Update an expense record after validation.
        
        Args:
            expense_id: ID of expense to update
            date: New date
            amount: New amount
            category: New category
            description: New description
            currency: Currency code
        
        Returns:
            True if update successful, False otherwise
        """
        try:
            # Validate inputs
            # Note: validator expects currency before tags
            is_valid, error_msg = self.validator.validate_expense(
                date,
                amount,
                category,
                description,
                currency,
                "",
            )
            if not is_valid:
                logging.error(f"Validation error: {error_msg}")
                return False
            
            # Convert currency if needed
            if currency != "INR":
                amount_in_inr = self.currency_converter.convert_amount(amount, currency, "INR")
                if amount_in_inr is None:
                    return False
            else:
                amount_in_inr = amount
            
            query = """
                UPDATE expenses
                SET date = ?, amount = ?, category = ?, description = ?, updated_date = CURRENT_TIMESTAMP
                WHERE id = ?
            """
            self.cursor.execute(query, (date, amount_in_inr, category, description, expense_id))
            self.conn.commit()
            logging.info(f"Expense {expense_id} updated")
            return True
        except sqlite3.Error as e:
            logging.error("Update error: %s", e)
            return False
        except Exception as e:
            logging.error(f"Unexpected error during update: {e}")
            return False

    def convert_to_inr(self, amount: float, currency: str = "INR") -> Optional[float]:
        """
        Convert amount from specified currency to INR.
        
        Args:
            amount: Amount to convert
            currency: Source currency code
        
        Returns:
            Converted amount or None if conversion fails
        """
        try:
            if currency == "INR":
                return amount
            
            converted = self.currency_converter.convert_amount(amount, currency, "INR")
            return converted
        except Exception as e:
            logging.error(f"Conversion error: {e}")
            return None

    def get_expense_summary(self) -> dict:
        """
        Get summary statistics for all expenses.
        
        Returns:
            Dictionary with summary stats (total, count, average, etc.)
        """
        try:
            self.cursor.execute("""
                SELECT 
                    COUNT(*) as count,
                    SUM(amount) as total,
                    AVG(amount) as average,
                    MIN(amount) as minimum,
                    MAX(amount) as maximum
                FROM expenses
            """)
            row = self.cursor.fetchone()
            if row:
                return {
                    'count': row[0] or 0,
                    'total': row[1] or 0.0,
                    'average': row[2] or 0.0,
                    'minimum': row[3] or 0.0,
                    'maximum': row[4] or 0.0
                }
            return {'count': 0, 'total': 0.0, 'average': 0.0, 'minimum': 0.0, 'maximum': 0.0}
        except sqlite3.Error as e:
            logging.error("Get summary error: %s", e)
            return {}

    def __del__(self) -> None:
        """Cleanup database connection."""
        if self.conn:
            try:
                self.conn.close()
            except Exception as e:
                logging.error(f"Error closing database: {e}")
