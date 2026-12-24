"""Display formatting utilities for currency, dates, and CLI tables."""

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
    return "\n".join(lines)
