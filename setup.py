from pathlib import Path

BASE = Path(__file__).resolve().parent

FILES = {
    "models/__init__.py": "",
    "services/__init__.py": "",
    "repositories/__init__.py": "",
    "utils/__init__.py": "",
    "tests/__init__.py": "",

    ".gitignore": """data/expenses.csv
data/budgets.csv
data/*.tmp
__pycache__/
*.pyc
.pytest_cache/
""",

    "requirements.txt": """streamlit>=1.35.0
pandas>=2.0.0
""",

    "utils/exceptions.py": '''"""Custom exception hierarchy for Smart Expense Tracker."""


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
''',

    "utils/validators.py": '''"""Reusable parsing and validation helpers."""

from datetime import date, datetime
from decimal import Decimal, InvalidOperation
import re

from utils.exceptions import ValidationError

CATEGORIES = [
    "Food",
    "Travel",
    "Shopping",
    "Education",
    "Entertainment",
    "Healthcare",
    "Other",
]

PAYMENT_METHODS = [
    "Cash",
    "UPI",
    "Debit Card",
    "Credit Card",
    "Bank Transfer",
    "Other",
]

MONTH_RE = re.compile(r"^\\d{4}-(0[1-9]|1[0-2])$")


def parse_amount(raw: str) -> Decimal:
    text = str(raw).strip()
    if not text:
        raise ValidationError("Enter an amount.")
    try:
        amount = Decimal(text)
    except (InvalidOperation, ValueError) as exc:
        raise ValidationError("Amount must be a valid number.") from exc

    if not amount.is_finite() or amount <= 0:
        raise ValidationError("Amount must be greater than zero.")
    if amount.as_tuple().exponent < -2:
        raise ValidationError("Use at most two decimal places.")
    return amount.quantize(Decimal("0.01"))


def parse_date(raw: str, allow_blank_today: bool = False) -> date:
    text = str(raw).strip()
    if not text:
        if allow_blank_today:
            return date.today()
        raise ValidationError("Enter a valid date in YYYY-MM-DD format.")
    try:
        return datetime.strptime(text, "%Y-%m-%d").date()
    except ValueError as exc:
        raise ValidationError("Enter a valid date in YYYY-MM-DD format.") from exc


def parse_year_month(raw: str, allow_blank_current: bool = False) -> str:
    text = str(raw).strip()
    if not text:
        if allow_blank_current:
            return date.today().strftime("%Y-%m")
        raise ValidationError("Enter a valid month in YYYY-MM format.")
    if not MONTH_RE.match(text):
        raise ValidationError("Enter a valid month in YYYY-MM format.")
    return text


def validate_category(raw: str) -> str:
    text = str(raw).strip()
    if not text:
        raise ValidationError("Choose a category before saving.")
    lookup = {c.lower(): c for c in CATEGORIES}
    if text.lower() in lookup:
        return lookup[text.lower()]
    if text.lower() == "others":
        return "Other"
    raise ValidationError(f"Invalid category. Choose from: {', '.join(CATEGORIES)}.")


def validate_payment_method(raw: str) -> str:
    text = str(raw).strip()
    if not text:
        raise ValidationError("Choose a payment method.")
    lookup = {p.lower(): p for p in PAYMENT_METHODS}
    if text.lower() in lookup:
        return lookup[text.lower()]
    raise ValidationError(f"Invalid payment method. Choose from: {', '.join(PAYMENT_METHODS)}.")


def validate_description(raw: str) -> str:
    text = str(raw).strip()
    if not text:
        raise ValidationError("Description cannot be empty.")
    if len(text) > 200:
        raise ValidationError("Description must be 200 characters or fewer.")
    return text


def parse_positive_int(raw: str, field_name: str = "Expense ID") -> int:
    text = str(raw).strip()
    if not text or not text.isdigit():
        raise ValidationError(f"{field_name} must be a positive integer.")
    value = int(text)
    if value <= 0:
        raise ValidationError(f"{field_name} must be a positive integer.")
    return value
''',

    "utils/formatters.py": '''"""Display formatting utilities for currency, dates, and CLI tables."""

from datetime import date
from decimal import Decimal
from typing import TYPE_CHECKING, Iterable

if TYPE_CHECKING:
    from models.expense import Expense


def format_currency(amount: Decimal) -> str:
    return f"₹{amount:,.2f}"


def format_display_date(d: date) -> str:
    return d.strftime("%d %b %Y")


def format_expense_table(expenses: Iterable["Expense"]) -> str:
    rows = list(expenses)
    if not rows:
        return "No expenses recorded."
    header = f"{'ID':<6} | {'Date':<12} | {'Category':<14} | {'Description':<24} | {'Payment':<14} | {'Amount':>12}"
    sep = "-" * len(header)
    lines = [sep, header, sep]
    for e in rows:
        desc = (e.description[:21] + "...") if len(e.description) > 24 else e.description
        lines.append(
            f"{e.expense_id:<6} | {format_display_date(e.expense_date):<12} | "
            f"{e.category:<14} | {desc:<24} | {e.payment_method:<14} | {format_currency(e.amount):>12}"
        )
    lines.append(sep)
    return "\\n".join(lines)
''',

    "models/expense.py": '''"""Domain model for an Expense."""

from dataclasses import dataclass, field
from datetime import date, datetime
from decimal import Decimal
from typing import Optional

from utils.formatters import format_currency, format_display_date


@dataclass
class Expense:
    expense_id: int
    amount: Decimal
    category: str
    description: str
    expense_date: date
    payment_method: str
    created_at: str = field(default_factory=lambda: datetime.now().isoformat(timespec="seconds"))
    updated_at: Optional[str] = None

    def display_expense(self) -> str:
        updated = self.updated_at if self.updated_at else "Never"
        return (
            f"Expense ID    : {self.expense_id}\\n"
            f"Amount        : {format_currency(self.amount)}\\n"
            f"Category      : {self.category}\\n"
            f"Description   : {self.description}\\n"
            f"Date          : {format_display_date(self.expense_date)} ({self.expense_date.isoformat()})\\n"
            f"Payment Method: {self.payment_method}\\n"
            f"Created At    : {self.created_at}\\n"
            f"Updated At    : {updated}"
        )

    def update_expense(
        self,
        amount: Optional[Decimal] = None,
        category: Optional[str] = None,
        description: Optional[str] = None,
        expense_date: Optional[date] = None,
        payment_method: Optional[str] = None,
    ) -> None:
        if amount is not None:
            self.amount = amount
        if category is not None:
            self.category = category
        if description is not None:
            self.description = description
        if expense_date is not None:
            self.expense_date = expense_date
        if payment_method is not None:
            self.payment_method = payment_method
        self.updated_at = datetime.now().isoformat(timespec="seconds")

    @property
    def year_month(self) -> str:
        return self.expense_date.strftime("%Y-%m")
''',

    "models/budget.py": '''"""Domain model for a MonthlyBudget."""

from dataclasses import dataclass, field
from datetime import datetime
from decimal import Decimal
from typing import Optional


@dataclass
class MonthlyBudget:
    budget_id: int
    year_month: str
    budget_amount: Decimal
    created_at: str = field(default_factory=lambda: datetime.now().isoformat(timespec="seconds"))
    updated_at: Optional[str] = None
''',

    "repositories/csv_expense_repository.py": '''"""CSV repository for Expense persistence with atomic temp-file writes."""

import csv
import os
from pathlib import Path
from typing import List, Tuple

from models.expense import Expense
from utils.exceptions import DataFormatError, DuplicateExpenseError, StorageError
from utils.validators import (
    parse_amount,
    parse_date,
    parse_positive_int,
    validate_category,
    validate_description,
    validate_payment_method,
)

EXPENSE_HEADERS = [
    "expense_id",
    "amount",
    "category",
    "description",
    "expense_date",
    "payment_method",
    "created_at",
    "updated_at",
]


class CSVExpenseRepository:
    def __init__(self, file_path: Path):
        self.file_path = Path(file_path)

    def ensure_file_exists(self) -> None:
        try:
            self.file_path.parent.mkdir(parents=True, exist_ok=True)
            if not self.file_path.exists():
                with self.file_path.open("w", encoding="utf-8", newline="") as f:
                    writer = csv.DictWriter(f, fieldnames=EXPENSE_HEADERS)
                    writer.writeheader()
        except (OSError, csv.Error) as exc:
            raise StorageError(f"Could not access expense file: {exc}") from exc

    def load_all(self) -> Tuple[List[Expense], List[str]]:
        self.ensure_file_exists()
        expenses: List[Expense] = []
        warnings: List[str] = []
        seen_ids = set()

        try:
            with self.file_path.open("r", encoding="utf-8", newline="") as f:
                reader = csv.DictReader(f)
                if reader.fieldnames != EXPENSE_HEADERS:
                    raise DataFormatError(
                        f"Invalid CSV header in {self.file_path.name}. "
                        f"Expected: {', '.join(EXPENSE_HEADERS)}"
                    )
                for row_num, row in enumerate(reader, start=2):
                    try:
                        exp_id = parse_positive_int(row.get("expense_id", ""), "expense_id")
                        if exp_id in seen_ids:
                            raise DuplicateExpenseError(f"Duplicate expense ID {exp_id}.")
                        seen_ids.add(exp_id)
                        expenses.append(
                            Expense(
                                expense_id=exp_id,
                                amount=parse_amount(row.get("amount", "")),
                                category=validate_category(row.get("category", "")),
                                description=validate_description(row.get("description", "")),
                                expense_date=parse_date(row.get("expense_date", "")),
                                payment_method=validate_payment_method(row.get("payment_method", "")),
                                created_at=(row.get("created_at") or "").strip(),
                                updated_at=(row.get("updated_at") or "").strip() or None,
                            )
                        )
                    except Exception as exc:
                        warnings.append(f"Row {row_num} skipped: {exc}")
        except DataFormatError:
            raise
        except (OSError, UnicodeDecodeError, csv.Error) as exc:
            raise StorageError(f"Could not read expense file: {exc}") from exc

        return expenses, warnings

    def save_all(self, expenses: List[Expense]) -> None:
        self.ensure_file_exists()
        temp_path = self.file_path.with_suffix(".tmp")
        try:
            with temp_path.open("w", encoding="utf-8", newline="") as f:
                writer = csv.DictWriter(f, fieldnames=EXPENSE_HEADERS)
                writer.writeheader()
                for e in expenses:
                    writer.writerow(
                        {
                            "expense_id": e.expense_id,
                            "amount": f"{e.amount:.2f}",
                            "category": e.category,
                            "description": e.description,
                            "expense_date": e.expense_date.isoformat(),
                            "payment_method": e.payment_method,
                            "created_at": e.created_at,
                            "updated_at": e.updated_at or "",
                        }
                    )
                f.flush()
                os.fsync(f.fileno())
            os.replace(temp_path, self.file_path)
        except (OSError, csv.Error) as exc:
            if temp_path.exists():
                try:
                    temp_path.unlink()
                except OSError:
                    pass
            raise StorageError("Could not save expense data. Original file preserved.") from exc
''',

    "repositories/csv_budget_repository.py": '''"""CSV repository for MonthlyBudget persistence with atomic temp-file writes."""

import csv
import os
from pathlib import Path
from typing import List, Tuple

from models.budget import MonthlyBudget
from utils.exceptions import DataFormatError, StorageError
from utils.validators import parse_amount, parse_positive_int, parse_year_month

BUDGET_HEADERS = [
    "budget_id",
    "year_month",
    "budget_amount",
    "created_at",
    "updated_at",
]


class CSVBudgetRepository:
    def __init__(self, file_path: Path):
        self.file_path = Path(file_path)

    def ensure_file_exists(self) -> None:
        try:
            self.file_path.parent.mkdir(parents=True, exist_ok=True)
            if not self.file_path.exists():
                with self.file_path.open("w", encoding="utf-8", newline="") as f:
                    writer = csv.DictWriter(f, fieldnames=BUDGET_HEADERS)
                    writer.writeheader()
        except (OSError, csv.Error) as exc:
            raise StorageError(f"Could not access budget file: {exc}") from exc

    def load_all(self) -> Tuple[List[MonthlyBudget], List[str]]:
        self.ensure_file_exists()
        budgets: List[MonthlyBudget] = []
        warnings: List[str] = []
        seen_months = set()

        try:
            with self.file_path.open("r", encoding="utf-8", newline="") as f:
                reader = csv.DictReader(f)
                if reader.fieldnames != BUDGET_HEADERS:
                    raise DataFormatError(
                        f"Invalid CSV header in {self.file_path.name}. "
                        f"Expected: {', '.join(BUDGET_HEADERS)}"
                    )
                for row_num, row in enumerate(reader, start=2):
                    try:
                        ym = parse_year_month(row.get("year_month", ""))
                        if ym in seen_months:
                            raise DataFormatError(f"Duplicate budget for {ym}.")
                        seen_months.add(ym)
                        budgets.append(
                            MonthlyBudget(
                                budget_id=parse_positive_int(row.get("budget_id", ""), "budget_id"),
                                year_month=ym,
                                budget_amount=parse_amount(row.get("budget_amount", "")),
                                created_at=(row.get("created_at") or "").strip(),
                                updated_at=(row.get("updated_at") or "").strip() or None,
                            )
                        )
                    except Exception as exc:
                        warnings.append(f"Row {row_num} skipped: {exc}")
        except DataFormatError:
            raise
        except (OSError, UnicodeDecodeError, csv.Error) as exc:
            raise StorageError(f"Could not read budget file: {exc}") from exc

        return budgets, warnings

    def save_all(self, budgets: List[MonthlyBudget]) -> None:
        self.ensure_file_exists()
        temp_path = self.file_path.with_suffix(".tmp")
        try:
            with temp_path.open("w", encoding="utf-8", newline="") as f:
                writer = csv.DictWriter(f, fieldnames=BUDGET_HEADERS)
                writer.writeheader()
                for b in budgets:
                    writer.writerow(
                        {
                            "budget_id": b.budget_id,
                            "year_month": b.year_month,
                            "budget_amount": f"{b.budget_amount:.2f}",
                            "created_at": b.created_at,
                            "updated_at": b.updated_at or "",
                        }
                    )
                f.flush()
                os.fsync(f.fileno())
            os.replace(temp_path, self.file_path)
        except (OSError, csv.Error) as exc:
            if temp_path.exists():
                try:
                    temp_path.unlink()
                except OSError:
                    pass
            raise StorageError("Could not save budget data. Original file preserved.") from exc
''',

    "services/expense_manager.py": '''"""Application service for expense CRUD, search, filtering, and summaries."""

import calendar
from collections import defaultdict
from datetime import date
from decimal import Decimal
from typing import Dict, List, Optional, Tuple

from models.expense import Expense
from repositories.csv_expense_repository import CSVExpenseRepository
from utils.exceptions import ExpenseNotFoundError
from utils.validators import (
    parse_amount,
    parse_date,
    parse_year_month,
    validate_category,
    validate_description,
    validate_payment_method,
)


class ExpenseManager:
    def __init__(self, repository: CSVExpenseRepository):
        self.repository = repository
        self.expenses, self.load_warnings = self.repository.load_all()

    def _next_id(self) -> int:
        if not self.expenses:
            return 1001
        return max(e.expense_id for e in self.expenses) + 1

    def add_expense(
        self,
        amount_raw: str,
        category_raw: str,
        description_raw: str,
        date_raw: str,
        payment_raw: str,
    ) -> Expense:
        expense = Expense(
            expense_id=self._next_id(),
            amount=parse_amount(amount_raw),
            category=validate_category(category_raw),
            description=validate_description(description_raw),
            expense_date=parse_date(date_raw, allow_blank_today=True),
            payment_method=validate_payment_method(payment_raw),
        )
        updated_list = self.expenses + [expense]
        self.repository.save_all(updated_list)
        self.expenses = updated_list
        return expense

    def get_expense(self, expense_id: int) -> Expense:
        for e in self.expenses:
            if e.expense_id == expense_id:
                return e
        raise ExpenseNotFoundError(f"No expense found with ID {expense_id}.")

    def view_expenses(self) -> List[Expense]:
        return sorted(self.expenses, key=lambda e: (e.expense_date, e.expense_id), reverse=True)

    def update_expense(
        self,
        expense_id: int,
        amount_raw: Optional[str] = None,
        category_raw: Optional[str] = None,
        description_raw: Optional[str] = None,
        date_raw: Optional[str] = None,
        payment_raw: Optional[str] = None,
    ) -> Expense:
        expense = self.get_expense(expense_id)
        new_amount = parse_amount(amount_raw) if amount_raw is not None and amount_raw.strip() != "" else None
        new_category = validate_category(category_raw) if category_raw is not None and category_raw.strip() != "" else None
        new_desc = validate_description(description_raw) if description_raw is not None and description_raw.strip() != "" else None
        new_date = parse_date(date_raw) if date_raw is not None and date_raw.strip() != "" else None
        new_payment = validate_payment_method(payment_raw) if payment_raw is not None and payment_raw.strip() != "" else None

        old_state = (expense.amount, expense.category, expense.description, expense.expense_date, expense.payment_method, expense.updated_at)
        expense.update_expense(amount=new_amount, category=new_category, description=new_desc, expense_date=new_date, payment_method=new_payment)
        try:
            self.repository.save_all(self.expenses)
        except Exception:
            expense.amount, expense.category, expense.description, expense.expense_date, expense.payment_method, expense.updated_at = old_state
            raise
        return expense

    def delete_expense(self, expense_id: int, confirmed: bool = True) -> bool:
        expense = self.get_expense(expense_id)
        if not confirmed:
            return False
        updated_list = [e for e in self.expenses if e.expense_id != expense.expense_id]
        self.repository.save_all(updated_list)
        self.expenses = updated_list
        return True

    def search_expenses(
        self,
        expense_id: Optional[int] = None,
        keyword: Optional[str] = None,
        category: Optional[str] = None,
        payment_method: Optional[str] = None,
        expense_date: Optional[date] = None,
    ) -> List[Expense]:
        results = self.expenses
        if expense_id is not None:
            results = [e for e in results if e.expense_id == expense_id]
        if keyword:
            kw = keyword.strip().lower()
            results = [
                e for e in results
                if kw in e.description.lower() or kw in e.category.lower() or kw == str(e.expense_id)
            ]
        if category:
            norm_cat = validate_category(category)
            results = [e for e in results if e.category == norm_cat]
        if payment_method:
            norm_pm = validate_payment_method(payment_method)
            results = [e for e in results if e.payment_method == norm_pm]
        if expense_date is not None:
            results = [e for e in results if e.expense_date == expense_date]
        return sorted(results, key=lambda e: (e.expense_date, e.expense_id), reverse=True)

    def calculate_total(self, expenses: Optional[List[Expense]] = None) -> Decimal:
        items = self.expenses if expenses is None else expenses
        return sum((e.amount for e in items), Decimal("0.00")).quantize(Decimal("0.01"))

    def category_summary(self, year_month: Optional[str] = None) -> Tuple[List[Tuple[str, Decimal, Decimal]], Decimal]:
        items = [e for e in self.expenses if e.year_month == parse_year_month(year_month)] if year_month else self.expenses
        totals: Dict[str, Decimal] = defaultdict(lambda: Decimal("0.00"))
        for e in items:
            totals[e.category] += e.amount
        grand_total = self.calculate_total(items)
        summary: List[Tuple[str, Decimal, Decimal]] = []
        for cat, amt in sorted(totals.items(), key=lambda x: x[1], reverse=True):
            pct = ((amt / grand_total) * Decimal("100")).quantize(Decimal("0.01")) if grand_total > 0 else Decimal("0.00")
            summary.append((cat, amt.quantize(Decimal("0.01")), pct))
        return summary, grand_total

    def monthly_summary(self, year_month: str) -> dict:
        ym = parse_year_month(year_month)
        year, month = int(ym[:4]), int(ym[5:7])
        days_in_month = calendar.monthrange(year, month)[1]
        items = [e for e in self.expenses if e.year_month == ym]
        total = self.calculate_total(items)
        count = len(items)
        avg_tx = (total / count).quantize(Decimal("0.01")) if count > 0 else Decimal("0.00")
        avg_daily = (total / days_in_month).quantize(Decimal("0.01"))
        highest = max(items, key=lambda e: e.amount) if items else None
        lowest = min(items, key=lambda e: e.amount) if items else None
        categories, _ = self.category_summary(ym)
        return {
            "year_month": ym,
            "total": total,
            "count": count,
            "avg_transaction": avg_tx,
            "avg_daily": avg_daily,
            "highest": highest,
            "lowest": lowest,
            "categories": categories,
        }
''',

    "services/budget_service.py": '''"""Application service for monthly budget management and alerts."""

from datetime import datetime
from decimal import Decimal
from typing import Optional

from models.budget import MonthlyBudget
from repositories.csv_budget_repository import CSVBudgetRepository
from utils.validators import parse_amount, parse_year_month


class BudgetService:
    def __init__(self, repository: CSVBudgetRepository):
        self.repository = repository
        self.budgets, self.load_warnings = self.repository.load_all()

    def _next_id(self) -> int:
        if not self.budgets:
            return 501
        return max(b.budget_id for b in self.budgets) + 1

    def get_budget(self, year_month: str) -> Optional[MonthlyBudget]:
        ym = parse_year_month(year_month)
        for b in self.budgets:
            if b.year_month == ym:
                return b
        return None

    def set_budget(self, year_month: str, amount_raw: str) -> MonthlyBudget:
        ym = parse_year_month(year_month, allow_blank_current=True)
        amount = parse_amount(amount_raw)
        existing = self.get_budget(ym)
        if existing:
            old_amt, old_upd = existing.budget_amount, existing.updated_at
            existing.budget_amount = amount
            existing.updated_at = datetime.now().isoformat(timespec="seconds")
            try:
                self.repository.save_all(self.budgets)
            except Exception:
                existing.budget_amount, existing.updated_at = old_amt, old_upd
                raise
            return existing
        new_budget = MonthlyBudget(budget_id=self._next_id(), year_month=ym, budget_amount=amount)
        updated_list = self.budgets + [new_budget]
        self.repository.save_all(updated_list)
        self.budgets = updated_list
        return new_budget

    def get_budget_status(self, year_month: str, spent: Decimal) -> dict:
        ym = parse_year_month(year_month, allow_blank_current=True)
        budget = self.get_budget(ym)
        spent_q = spent.quantize(Decimal("0.01"))
        if budget is None:
            return {
                "year_month": ym,
                "budget_set": False,
                "budget_amount": None,
                "spent": spent_q,
                "remaining": None,
                "usage_pct": None,
                "status": "Not Set",
                "message": "No budget has been set for this month.",
            }
        remaining = (budget.budget_amount - spent_q).quantize(Decimal("0.01"))
        usage_pct = ((spent_q / budget.budget_amount) * Decimal("100")).quantize(Decimal("0.01"))
        if usage_pct > Decimal("100.00"):
            status = "Exceeded"
            overspent = (spent_q - budget.budget_amount).quantize(Decimal("0.01"))
            message = f"ALERT: Budget exceeded! You are ₹{overspent:,.2f} over your monthly budget ({usage_pct}%)."
        elif usage_pct >= Decimal("80.00"):
            status = "Warning"
            message = f"WARNING: You have used {usage_pct}% of your budget! ₹{remaining:,.2f} remains."
        else:
            status = "On Track"
            message = f"You have used {usage_pct}% of your monthly budget. ₹{remaining:,.2f} remains."
        return {
            "year_month": ym,
            "budget_set": True,
            "budget_amount": budget.budget_amount,
            "spent": spent_q,
            "remaining": remaining,
            "usage_pct": usage_pct,
            "status": status,
            "message": message,
        }
''',
}

for rel_path, content in FILES.items():
    full = BASE / rel_path
    full.parent.mkdir(parents=True, exist_ok=True)
    full.write_text(content, encoding="utf-8")
    print(f"Created {rel_path}")

print("\nCore backend files created successfully!")