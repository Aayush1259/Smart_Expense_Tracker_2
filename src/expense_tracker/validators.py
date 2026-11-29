"""
Input Validators Module

Validates expense data before insertion into database.
Provides comprehensive validation for all expense fields.
"""

from datetime import datetime, timedelta
from typing import Tuple, Optional


class ValidationError(Exception):
    """Custom validation exception."""
    pass


class ExpenseValidator:
    """Validates expense data."""
    
    VALID_CATEGORIES = [
        "Food", "Transport", "Housing", "Utilities", "Entertainment",
        "Healthcare", "Education", "Shopping", "Insurance", "Other"
    ]
    
    MIN_AMOUNT = 0.01
    MAX_AMOUNT = 1_000_000
    MAX_DESCRIPTION = 500
    MAX_TAGS = 200
    
    @staticmethod
    def validate_date(date_str: str) -> bool:
        """
        Validate date format (YYYY-MM-DD).
        
        Args:
            date_str: Date string to validate
        
        Returns:
            True if valid
        
        Raises:
            ValidationError: If date format is invalid
        """
        try:
            date_obj = datetime.strptime(date_str, "%Y-%m-%d")
        except (TypeError, ValueError):
            raise ValidationError(f"Invalid date format: {date_str}. Use YYYY-MM-DD format")
        # The date shouldn't be too far in the future. (timedelta, not replace(year=+1),
        # which fails on 29 February.)
        if date_obj > datetime.now() + timedelta(days=366):
            raise ValidationError(f"Date cannot be more than 1 year in the future: {date_str}")
        return True
    
    @staticmethod
    def validate_amount(amount: float) -> bool:
        """
        Validate amount.
        
        Args:
            amount: Amount to validate
        
        Returns:
            True if valid
        
        Raises:
            ValidationError: If amount is invalid
        """
        # Check type
        if not isinstance(amount, (int, float)):
            raise ValidationError(f"Amount must be numeric, got {type(amount).__name__}")
        
        # Check for NaN or infinity
        if amount != amount:  # NaN check
            raise ValidationError("Amount cannot be NaN")
        
        if amount == float('inf') or amount == float('-inf'):
            raise ValidationError("Amount cannot be infinity")
        
        # Check range
        if amount < ExpenseValidator.MIN_AMOUNT:
            raise ValidationError(f"Amount must be >= {ExpenseValidator.MIN_AMOUNT}")
        
        # Must match the database constraint (amount < 1,000,000)
        if amount >= ExpenseValidator.MAX_AMOUNT:
            raise ValidationError(f"Amount must be less than {ExpenseValidator.MAX_AMOUNT:,}")
        
        return True
    
    @staticmethod
    def validate_category(category: str) -> bool:
        """
        Validate category.
        
        Args:
            category: Category string to validate
        
        Returns:
            True if valid
        
        Raises:
            ValidationError: If category is invalid
        """
        if not category or not isinstance(category, str):
            raise ValidationError("Category must be a non-empty string")
        
        category = category.strip()
        
        if not category:
            raise ValidationError("Category cannot be empty or whitespace only")
        
        if category not in ExpenseValidator.VALID_CATEGORIES:
            valid_cats = ", ".join(ExpenseValidator.VALID_CATEGORIES)
            raise ValidationError(f"Invalid category '{category}'. Valid options: {valid_cats}")
        
        return True
    
    @staticmethod
    def validate_description(description: str) -> bool:
        """
        Validate description.
        
        Args:
            description: Description string to validate
        
        Returns:
            True if valid
        
        Raises:
            ValidationError: If description is invalid
        """
        if not isinstance(description, str):
            raise ValidationError("Description must be a string")
        
        if len(description) > ExpenseValidator.MAX_DESCRIPTION:
            raise ValidationError(
                f"Description too long (max {ExpenseValidator.MAX_DESCRIPTION} characters)"
            )
        
        # Allow empty description but warn
        if not description.strip():
            return True
        
        return True
    
    @staticmethod
    def validate_tags(tags: str) -> bool:
        """
        Validate tags.
        
        Args:
            tags: Tags string to validate
        
        Returns:
            True if valid
        
        Raises:
            ValidationError: If tags are invalid
        """
        if not isinstance(tags, str):
            raise ValidationError("Tags must be a string")
        
        if len(tags) > ExpenseValidator.MAX_TAGS:
            raise ValidationError(f"Tags too long (max {ExpenseValidator.MAX_TAGS} characters)")
        
        return True
    
    @staticmethod
    def validate_currency(currency: str) -> bool:
        """
        Validate currency code.
        
        Args:
            currency: Currency code to validate
        
        Returns:
            True if valid
        
        Raises:
            ValidationError: If currency is invalid
        """
        if not isinstance(currency, str):
            raise ValidationError("Currency must be a string")
        
        if len(currency) != 3:
            raise ValidationError("Currency code must be 3 characters (e.g., USD, INR)")
        
        if not currency.isupper():
            raise ValidationError("Currency code must be uppercase")
        
        return True
    
    @staticmethod
    def validate_expense(
        date: str,
        amount: float,
        category: str,
        description: str,
        currency: str = "USD",
        tags: str = ""
    ) -> Tuple[bool, Optional[str]]:
        """
        Validate complete expense record.
        
        Args:
            date: Expense date (YYYY-MM-DD)
            amount: Expense amount
            category: Expense category
            description: Expense description
            currency: Currency code (default: USD)
            tags: Expense tags
        
        Returns:
            Tuple of (is_valid, error_message)
            - is_valid: True if all validations pass
            - error_message: None if valid, error message if invalid
        """
        try:
            ExpenseValidator.validate_date(date)
            ExpenseValidator.validate_amount(amount)
            ExpenseValidator.validate_category(category)
            ExpenseValidator.validate_description(description)
            ExpenseValidator.validate_currency(currency)
            ExpenseValidator.validate_tags(tags)
            return True, None
        except ValidationError as e:
            return False, str(e)
    
    @staticmethod
    def sanitize_input(value: str, max_length: Optional[int] = None) -> str:
        """
        Sanitize string input.
        
        Args:
            value: String to sanitize
            max_length: Maximum length for the string
        
        Returns:
            Sanitized string
        """
        if not isinstance(value, str):
            return ""
        
        # Remove leading/trailing whitespace
        sanitized = value.strip()
        
        # Limit length if specified
        if max_length and len(sanitized) > max_length:
            sanitized = sanitized[:max_length]
        
        return sanitized
