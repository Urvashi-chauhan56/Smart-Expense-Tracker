"""Application service for expense CRUD, search, filtering, and summaries."""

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
