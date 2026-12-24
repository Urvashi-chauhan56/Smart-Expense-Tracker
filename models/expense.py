"""Domain model for an Expense."""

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
            f"Expense ID    : {self.expense_id}\n"
            f"Amount        : {format_currency(self.amount)}\n"
            f"Category      : {self.category}\n"
            f"Description   : {self.description}\n"
            f"Date          : {format_display_date(self.expense_date)} ({self.expense_date.isoformat()})\n"
            f"Payment Method: {self.payment_method}\n"
            f"Created At    : {self.created_at}\n"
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
