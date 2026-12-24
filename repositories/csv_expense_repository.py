"""CSV repository for Expense persistence with atomic temp-file writes."""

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
