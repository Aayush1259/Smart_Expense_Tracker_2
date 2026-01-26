"""
Budget Management Module

Manages expense budgets per category with alerts.
Provides budget tracking and recommendations.
"""

import sqlite3
import logging
from typing import List, Tuple, Optional, Dict
from datetime import datetime

logging.basicConfig(level=logging.INFO, format='%(asctime)s %(levelname)s:%(message)s')


class BudgetManager:
    """Manages expense budgets per category."""
    
    def __init__(self, db_path: str = "expense_tracker.db"):
        """
        Initialize budget manager.
        
        Args:
            db_path: Path to SQLite database
        """
        self.db_path = db_path
        self.conn = sqlite3.connect(db_path)
        self.cursor = self.conn.cursor()
        self._create_budget_table()
    
    def _create_budget_table(self):
        """Create budget table if it doesn't exist."""
        query = '''
            CREATE TABLE IF NOT EXISTS budgets (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                category TEXT NOT NULL UNIQUE,
                monthly_limit REAL NOT NULL CHECK(monthly_limit > 0),
                alert_threshold REAL NOT NULL DEFAULT 80.0 CHECK(alert_threshold > 0 AND alert_threshold <= 100),
                created_date TEXT DEFAULT CURRENT_TIMESTAMP,
                updated_date TEXT DEFAULT CURRENT_TIMESTAMP
            )
        '''
        try:
            self.cursor.execute(query)
            self.conn.commit()
            logging.info("Budgets table created or already exists")
        except sqlite3.Error as e:
            logging.error(f"Error creating budgets table: {e}")
    
    def set_budget(self, category: str, monthly_limit: float, alert_threshold: float = 80.0) -> bool:
        """
        Set or update budget for a category.
        
        Args:
            category: Expense category
            monthly_limit: Monthly budget limit in INR
            alert_threshold: Alert percentage (default 80%)
        
        Returns:
            True if successful, False otherwise
        """
        if monthly_limit <= 0:
            logging.error("Monthly limit must be positive")
            return False
        
        if alert_threshold <= 0 or alert_threshold > 100:
            logging.error("Alert threshold must be between 0 and 100")
            return False
        
        try:
            query = '''
                INSERT OR REPLACE INTO budgets (category, monthly_limit, alert_threshold, updated_date)
                VALUES (?, ?, ?, CURRENT_TIMESTAMP)
            '''
            self.cursor.execute(query, (category, monthly_limit, alert_threshold))
            self.conn.commit()
            logging.info(f"Budget set for {category}: ₹{monthly_limit}")
            return True
        except sqlite3.Error as e:
            logging.error(f"Error setting budget: {e}")
            return False
    
    def get_budget(self, category: str) -> Optional[Dict]:
        """
        Get budget for a category.
        
        Args:
            category: Expense category
        
        Returns:
            Budget details or None if not found
        """
        try:
            query = '''
                SELECT id, category, monthly_limit, alert_threshold, created_date, updated_date 
                FROM budgets WHERE category = ?
            '''
            self.cursor.execute(query, (category,))
            result = self.cursor.fetchone()
            
            if result:
                return {
                    'id': result[0],
                    'category': result[1],
                    'monthly_limit': result[2],
                    'alert_threshold': result[3],
                    'created_date': result[4],
                    'updated_date': result[5]
                }
            return None
        except sqlite3.Error as e:
            logging.error(f"Error getting budget: {e}")
            return None
    
    def get_all_budgets(self) -> List[Dict]:
        """
        Get all budgets.
        
        Returns:
            List of budget dictionaries
        """
        try:
            query = 'SELECT id, category, monthly_limit, alert_threshold, created_date FROM budgets'
            self.cursor.execute(query)
            results = self.cursor.fetchall()
            
            budgets = []
            for row in results:
                budgets.append({
                    'id': row[0],
                    'category': row[1],
                    'monthly_limit': row[2],
                    'alert_threshold': row[3],
                    'created_date': row[4]
                })
            return budgets
        except sqlite3.Error as e:
            logging.error(f"Error getting all budgets: {e}")
            return []
    
    def check_budget_status(self, category: str, current_spending: float) -> Dict:
        """
        Check if spending exceeds budget.
        
        Args:
            category: Expense category
            current_spending: Current month spending in INR
        
        Returns:
            Status dictionary with details
        """
        budget = self.get_budget(category)
        
        if not budget:
            return {
                "status": "no_budget",
                "category": category,
                "message": f"No budget set for {category}",
                "percentage": 0
            }
        
        limit = budget['monthly_limit']
        threshold = budget['alert_threshold']
        percentage = (current_spending / limit) * 100 if limit > 0 else 0
        
        if percentage > 100:
            status = "exceeded"
            icon = "🚨"
        elif percentage >= threshold:
            status = "warning"
            icon = "⚠️"
        else:
            status = "ok"
            icon = "✅"
        
        remaining = max(0, limit - current_spending)
        
        return {
            "category": category,
            "limit": limit,
            "spent": current_spending,
            "remaining": remaining,
            "percentage": round(percentage, 2),
            "status": status,
            "icon": icon,
            "message": f"{icon} {category}: ₹{current_spending:.2f} / ₹{limit:.2f} ({percentage:.1f}%)"
        }
    
    def get_budget_status_all(self, spending_by_category: Dict[str, float]) -> List[Dict]:
        """
        Get budget status for all categories.
        
        Args:
            spending_by_category: Dictionary of category: spending amount
        
        Returns:
            List of status dictionaries
        """
        budgets = self.get_all_budgets()
        statuses = []
        
        for budget in budgets:
            category = budget['category']
            spending = spending_by_category.get(category, 0)
            status = self.check_budget_status(category, spending)
            statuses.append(status)
        
        return statuses
    
    def delete_budget(self, category: str) -> bool:
        """
        Delete budget for a category.
        
        Args:
            category: Expense category
        
        Returns:
            True if successful, False otherwise
        """
        try:
            self.cursor.execute('DELETE FROM budgets WHERE category = ?', (category,))
            self.conn.commit()
            logging.info(f"Budget deleted for {category}")
            return True
        except sqlite3.Error as e:
            logging.error(f"Error deleting budget: {e}")
            return False
    
    def get_monthly_summary(self, spending_by_category: Dict[str, float]) -> Dict:
        """
        Get monthly budget summary.
        
        Args:
            spending_by_category: Dictionary of category: spending amount
        
        Returns:
            Summary dictionary with budget info
        """
        budgets = self.get_all_budgets()
        total_budget = sum(b['monthly_limit'] for b in budgets)
        total_spent = sum(spending_by_category.values())
        
        statuses = self.get_budget_status_all(spending_by_category)
        exceeded_count = sum(1 for s in statuses if s['status'] == 'exceeded')
        warning_count = sum(1 for s in statuses if s['status'] == 'warning')
        
        return {
            'total_budget': total_budget,
            'total_spent': total_spent,
            'remaining': total_budget - total_spent,
            'percentage': (total_spent / total_budget * 100) if total_budget > 0 else 0,
            'budgets_count': len(budgets),
            'exceeded_count': exceeded_count,
            'warning_count': warning_count,
            'statuses': statuses
        }
    
    def close(self):
        """Close database connection."""
        if self.conn:
            self.conn.close()
    
    def __del__(self):
        """Cleanup on deletion."""
        self.close()
