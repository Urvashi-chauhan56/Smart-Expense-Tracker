"""Application service for monthly budget management and alerts."""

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
