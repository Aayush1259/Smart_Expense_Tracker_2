"""
Budget Manager Module

Handles budget planning, savings goals, and financial tracking features.
"""

import json
import logging
from pathlib import Path
from typing import Dict, List, Optional
from datetime import datetime, date
from dateutil.relativedelta import relativedelta
import pandas as pd

from .ml import average_month


class BudgetManager:
    """Manages budgets and savings goals for the expense tracker."""
    
    def __init__(self, data_dir: Optional[str] = None):
        from .paths import data_dir as default_data_dir

        self.data_dir = Path(data_dir) if data_dir else default_data_dir()
        self.data_dir.mkdir(parents=True, exist_ok=True)
        self.budgets_file = self.data_dir / "budgets.json"
        self.goals_file = self.data_dir / "savings_goals.json"
        self.budgets = self._load(self.budgets_file)
        self.goals = self._load(self.goals_file)
    
    @staticmethod
    def _load(file: Path) -> Dict:
        """Read a file. A damaged one is kept under another name, so saving does not replace it."""
        if not file.exists():
            return {}
        try:
            data = json.loads(file.read_text(encoding="utf-8"))
            if isinstance(data, dict):
                return data
        except ValueError:
            pass
        file.replace(file.with_suffix(".damaged.json"))
        logging.warning("%s was damaged. It was kept as %s", file.name, file.with_suffix(".damaged.json").name)
        return {}
    
    @staticmethod
    def _save(file: Path, data: Dict) -> None:
        """Write a new file first, so a crash can't leave half of one."""
        new = file.with_suffix(".new")
        new.write_text(json.dumps(data, indent=2), encoding="utf-8")
        new.replace(file)
    
    def _save_budgets(self) -> None:
        self._save(self.budgets_file, self.budgets)
    
    def _save_goals(self) -> None:
        self._save(self.goals_file, self.goals)
    
    def set_category_budget(self, category: str, amount: float, period: str = "monthly") -> None:
        """Set budget for a specific category."""
        if category not in self.budgets:
            self.budgets[category] = {}
        self.budgets[category]["amount"] = amount
        self.budgets[category]["period"] = period
        self.budgets[category]["updated"] = datetime.now().isoformat()
        self._save_budgets()
    
    def get_category_budget(self, category: str) -> Optional[Dict]:
        """Get budget for a specific category."""
        return self.budgets.get(category)
    
    def get_all_budgets(self) -> Dict:
        """Get all category budgets."""
        return self.budgets
    
    def check_budget_status(self, expenses_df: pd.DataFrame, current_month: bool = True) -> Dict:
        """
        Check budget status for all categories.
        
        Args:
            expenses_df: DataFrame with expenses (columns: date, amount, category)
            current_month: If True, only check current month
        
        Returns:
            Dictionary with budget status for each category
        """
        if expenses_df.empty:
            return {}
        
        # Filter to current month if requested
        if current_month:
            today = date.today()
            first_day = today.replace(day=1)
            days = pd.to_datetime(expenses_df['date'])
            expenses_df = expenses_df[(days >= pd.Timestamp(first_day)) & (days < pd.Timestamp(first_day + relativedelta(months=1)))]
        
        # Calculate spending by category
        spending = expenses_df.groupby('category')['amount'].sum().to_dict()
        
        # Compare with budgets
        status = {}
        for category, budget_info in self.budgets.items():
            budget_amount = budget_info.get("amount", 0)
            spent = spending.get(category, 0)
            remaining = budget_amount - spent
            percentage = (spent / budget_amount * 100) if budget_amount > 0 else 0
            
            status[category] = {
                "budget": budget_amount,
                "spent": spent,
                "remaining": remaining,
                "percentage": percentage,
                "status": self._get_budget_alert_level(percentage)
            }
        
        return status
    
    def _get_budget_alert_level(self, percentage: float) -> str:
        """Get alert level based on budget usage percentage."""
        if percentage >= 100:
            return "exceeded"
        elif percentage >= 90:
            return "critical"
        elif percentage >= 75:
            return "warning"
        else:
            return "ok"
    
    def add_savings_goal(self, name: str, target_amount: float, 
                        target_date: str, category: str = "General") -> None:
        """Add a new savings goal."""
        goal_id = f"goal_{len(self.goals) + 1}_{datetime.now().strftime('%Y%m%d%H%M%S')}"
        self.goals[goal_id] = {
            "name": name,
            "target_amount": target_amount,
            "current_amount": 0,
            "target_date": target_date,
            "category": category,
            "created": datetime.now().isoformat(),
            "contributions": []
        }
        self._save_goals()
    
    def add_contribution(self, goal_id: str, amount: float) -> bool:
        """Add a contribution to a savings goal."""
        if goal_id not in self.goals:
            return False
        
        self.goals[goal_id]["current_amount"] += amount
        self.goals[goal_id]["contributions"].append({
            "amount": amount,
            "date": datetime.now().isoformat()
        })
        self._save_goals()
        return True
    
    def get_goal_progress(self, goal_id: str) -> Optional[Dict]:
        """Get progress for a specific savings goal."""
        if goal_id not in self.goals:
            return None
        
        goal = self.goals[goal_id]
        target = goal["target_amount"]
        current = goal["current_amount"]
        percentage = (current / target * 100) if target > 0 else 0
        
        # Calculate days remaining
        target_date = datetime.fromisoformat(goal["target_date"])
        days_remaining = (target_date - datetime.now()).days
        
        # Calculate required monthly savings
        months_remaining = max(1, days_remaining / 30)
        required_monthly = (target - current) / months_remaining if months_remaining > 0 else 0
        
        return {
            "name": goal["name"],
            "target": target,
            "current": current,
            "remaining": target - current,
            "percentage": percentage,
            "days_remaining": days_remaining,
            "required_monthly": required_monthly,
            "on_track": current >= (target * (1 - days_remaining / ((datetime.fromisoformat(goal["target_date"]) - datetime.fromisoformat(goal["created"])).days)))
        }
    
    def get_all_goals(self) -> Dict:
        """Get all savings goals with progress."""
        return {goal_id: self.get_goal_progress(goal_id) 
                for goal_id in self.goals.keys()}
    
    def delete_goal(self, goal_id: str) -> bool:
        """Delete a savings goal."""
        if goal_id in self.goals:
            del self.goals[goal_id]
            self._save_goals()
            return True
        return False
    
    def generate_budget_alerts(self, expenses_df: pd.DataFrame) -> List[Dict]:
        """
        Generate alerts for budget issues.
        
        Returns:
            List of alert dictionaries with level, category, message
        """
        status = self.check_budget_status(expenses_df)
        alerts = []
        
        for category, info in status.items():
            level = info["status"]
            if level == "exceeded":
                alerts.append({
                    "level": "danger",
                    "category": category,
                    "message": f"🚨 {category}: Budget exceeded! Spent ₹{info['spent']:.0f} of ₹{info['budget']:.0f} ({info['percentage']:.0f}%)"
                })
            elif level == "critical":
                alerts.append({
                    "level": "warning",
                    "category": category,
                    "message": f"⚠️ {category}: {info['percentage']:.0f}% used! ₹{info['remaining']:.0f} remaining"
                })
            elif level == "warning":
                alerts.append({
                    "level": "info",
                    "category": category,
                    "message": f"⚡ {category}: {info['percentage']:.0f}% used. On track."
                })
        
        return alerts
    
    def suggest_budget_adjustments(self, expenses_df: pd.DataFrame, months: int = 3) -> Dict:
        """
        Suggest budget adjustments based on spending patterns.
        
        Args:
            expenses_df: DataFrame with expenses
            months: Number of months to analyze
        
        Returns:
            Dictionary with suggestions for each category
        """
        if expenses_df.empty:
            return {}
        
        first = pd.Timestamp(date.today().replace(day=1) - relativedelta(months=months))
        recent = expenses_df[pd.to_datetime(expenses_df['date']) >= first]
        if recent.empty:
            return {}
        monthly_avg = average_month(recent)
        
        suggestions = {}
        for category, avg_spending in monthly_avg.items():
            current_budget = self.budgets.get(category, {}).get("amount", 0)
            
            # Calculate suggested budget (with 10% buffer)
            suggested = avg_spending * 1.1
            
            if current_budget == 0:
                suggestions[category] = {
                    "action": "set",
                    "suggested": suggested,
                    "reason": f"No budget set. Average spending: ₹{avg_spending:.0f}/month"
                }
            elif suggested > current_budget * 1.2:
                suggestions[category] = {
                    "action": "increase",
                    "current": current_budget,
                    "suggested": suggested,
                    "reason": f"Spending consistently exceeds budget. Average: ₹{avg_spending:.0f}/month"
                }
            elif suggested < current_budget * 0.7:
                suggestions[category] = {
                    "action": "decrease",
                    "current": current_budget,
                    "suggested": suggested,
                    "reason": f"Budget too high for typical spending. Average: ₹{avg_spending:.0f}/month"
                }
        
        return suggestions
