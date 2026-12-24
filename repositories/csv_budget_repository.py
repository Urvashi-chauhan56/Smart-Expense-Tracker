"""CSV repository for MonthlyBudget persistence with atomic temp-file writes."""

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
