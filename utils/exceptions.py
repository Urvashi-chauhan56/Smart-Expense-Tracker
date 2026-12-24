"""Custom exception hierarchy for Smart Expense Tracker."""


class ExpenseTrackerError(Exception):
    """Base exception for all application errors."""


class ValidationError(ExpenseTrackerError):
    """Raised when user input cannot be converted to a valid domain value."""


class ExpenseNotFoundError(ExpenseTrackerError):
    """Raised when an expense ID does not exist."""


class BudgetNotFoundError(ExpenseTrackerError):
    """Raised when a budget is missing for a requested month."""


class DuplicateExpenseError(ExpenseTrackerError):
    """Raised when a duplicate expense ID is detected."""


class DataFormatError(ExpenseTrackerError):
    """Raised when CSV headers or rows cannot be interpreted safely."""


class StorageError(ExpenseTrackerError):
    """Raised when file read, write, flush, or replace fails."""
