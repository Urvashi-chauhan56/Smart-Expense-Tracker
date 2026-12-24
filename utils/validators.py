"""Reusable parsing and validation helpers."""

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

MONTH_RE = re.compile(r"^\d{4}-(0[1-9]|1[0-2])$")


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
