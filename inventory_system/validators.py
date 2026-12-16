"""Input validation and normalization helpers."""

from __future__ import annotations

from datetime import datetime
import math
from typing import Optional

from inventory_system.exceptions import ValidationError


def validate_non_blank(value: object, field_name: str, max_length: int = 200) -> str:
    """Ensure a string field is present, non-blank, and within length bounds."""
    if not isinstance(value, str):
        raise ValidationError(f"{field_name} must be a text value.")
    cleaned = value.strip()
    if not cleaned:
        raise ValidationError(f"{field_name} cannot be blank.")
    if len(cleaned) > max_length:
        raise ValidationError(f"{field_name} cannot exceed {max_length} characters.")
    return cleaned


def validate_sku(sku: object) -> str:
    """Validate product SKU (non-blank, no internal whitespace)."""
    cleaned = validate_non_blank(sku, "SKU", max_length=64)
    if any(ch.isspace() for ch in cleaned):
        raise ValidationError("SKU cannot contain spaces.")
    return cleaned


def validate_positive_price(value: object) -> float:
    """Validate unit price as a finite, strictly positive currency value."""
    if isinstance(value, bool):
        raise ValidationError("Unit price must be a positive number.")
    try:
        numeric = float(value)  # type: ignore[arg-type]
    except (TypeError, ValueError) as exc:
        raise ValidationError("Unit price must be a valid number.") from exc

    if not math.isfinite(numeric) or numeric <= 0:
        raise ValidationError("Unit price must be greater than 0.")

    rounded = round(numeric, 2)
    if rounded <= 0:
        raise ValidationError("Unit price must be at least 0.01.")
    return rounded


_SQLITE_INT_MAX = 9_223_372_036_854_775_807
_SQLITE_INT_MIN = -9_223_372_036_854_775_808


def _parse_whole_number(value: object, field_name: str) -> int:
    """Parse an integer value while rejecting booleans, decimals, and overflows."""
    if isinstance(value, bool):
        raise ValidationError(f"{field_name} must be a whole number.")
    if isinstance(value, float):
        if not math.isfinite(value) or not value.is_integer():
            raise ValidationError(f"{field_name} must be a whole number.")
        parsed = int(value)
    elif isinstance(value, int):
        parsed = value
    elif isinstance(value, str):
        stripped = value.strip()
        if not stripped:
            raise ValidationError(f"{field_name} cannot be blank.")
        if "_" in stripped:
            raise ValidationError(f"{field_name} must be a valid whole number.")
        try:
            parsed = int(stripped)
        except ValueError as exc:
            raise ValidationError(f"{field_name} must be a valid whole number.") from exc
    else:
        raise ValidationError(f"{field_name} must be a whole number.")

    if parsed < _SQLITE_INT_MIN or parsed > _SQLITE_INT_MAX:
        raise ValidationError(f"{field_name} is outside the supported integer range.")
    return parsed


def validate_positive_quantity(value: object, field_name: str = "Quantity") -> int:
    """Validate stock movement quantity as a strictly positive integer."""
    parsed = _parse_whole_number(value, field_name)
    if parsed <= 0:
        raise ValidationError(f"{field_name} must be greater than 0.")
    return parsed


def validate_non_negative_int(value: object, field_name: str) -> int:
    """Validate an integer field that must be zero or positive."""
    parsed = _parse_whole_number(value, field_name)
    if parsed < 0:
        raise ValidationError(f"{field_name} cannot be negative.")
    return parsed


def validate_non_zero_int(value: object, field_name: str) -> int:
    """Validate an integer adjustment delta that cannot be zero."""
    parsed = _parse_whole_number(value, field_name)
    if parsed == 0:
        raise ValidationError(f"{field_name} cannot be 0.")
    return parsed


def validate_reorder_level(value: object) -> int:
    """Validate reorder threshold as a non-negative integer."""
    return validate_non_negative_int(value, "Reorder level")


def validate_date_str(date_value: object) -> str:
    """Validate YYYY-MM-DD calendar date string."""
    cleaned = validate_non_blank(date_value, "Date", max_length=20)
    try:
        parsed = datetime.strptime(cleaned, "%Y-%m-%d")
    except ValueError as exc:
        raise ValidationError(
            f"Invalid date '{cleaned}'. Expected format YYYY-MM-DD."
        ) from exc
    return parsed.strftime("%Y-%m-%d")


def normalize_timestamp(value: Optional[datetime | str] = None) -> str:
    """Normalize optional timestamp to ISO-8601 YYYY-MM-DDTHH:MM:SS string."""
    if value is None:
        return datetime.now().replace(microsecond=0).isoformat()
    if isinstance(value, datetime):
        return value.replace(microsecond=0).isoformat()
    if isinstance(value, str):
        cleaned = value.strip()
        if not cleaned:
            raise ValidationError("Timestamp cannot be blank.")
        try:
            parsed = datetime.fromisoformat(cleaned)
        except ValueError as exc:
            raise ValidationError(
                f"Invalid timestamp '{cleaned}'. Use ISO format YYYY-MM-DDTHH:MM:SS."
            ) from exc
        return parsed.replace(microsecond=0).isoformat()
    raise ValidationError("Timestamp must be a datetime or ISO-8601 string.")
