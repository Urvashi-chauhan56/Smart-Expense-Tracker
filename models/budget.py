"""Domain model for a MonthlyBudget."""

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
