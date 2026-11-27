from decimal import Decimal, InvalidOperation

from fastapi import HTTPException

MINOR_UNITS_PER_MAJOR_UNIT = 100


def to_minor_units(amount: Decimal) -> int:
    """Convert a positive amount with at most two decimal places to cents."""
    try:
        amount = Decimal(str(amount))
    except (InvalidOperation, ValueError, TypeError):
        raise HTTPException(422, "Invalid monetary amount")

    if not amount.is_finite() or amount <= 0:
        raise HTTPException(422, "Amount must be a finite positive number")

    scaled = amount * MINOR_UNITS_PER_MAJOR_UNIT

    if scaled != scaled.to_integral_value():
        raise HTTPException(422, "Amount supports at most two decimal places")

    return int(scaled)


def from_minor_units(amount: int) -> str:
    """Format integer minor units as a two-decimal monetary string."""
    return f"{Decimal(amount) / MINOR_UNITS_PER_MAJOR_UNIT:.2f}"
