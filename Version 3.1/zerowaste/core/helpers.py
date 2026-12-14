
"""Reusable helper functions shared across application modules."""

import math
from datetime import date, datetime
from typing import Any, Optional, Tuple

from core.config import DISCOUNT_BY_DAYS
from core.models import AppState, Record, Records


# ============================================================ COMMON HELPERS ============================================================

def timestamp() -> str:
    """Return the current date and time as a formatted string."""
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")


def next_id(records: Records, field: str, prefix: str) -> str:
    """Generate the next available prefixed ID, such as U0001 or REP0001."""
    highest = 0

    # Find the highest existing number with the specified prefix.
    for record in records:
        value = str(record.get(field, ""))
        suffix = value[len(prefix):] if value.startswith(prefix) else ""

        if suffix.isdigit():
            highest = max(highest, int(suffix))

    # Return the next number using four digits.
    return f"{prefix}{str(highest + 1).zfill(4)}"


def find_record(records: Records, field: str, value: Any) -> Optional[Record]:
    """Find and return a record matching the specified field and value."""
    for record in records:
        if record.get(field) == value:
            return record

    return None


def get_remaining_days(expiration_date: str) -> int:
    """Calculate the number of days remaining before product expiration."""
    expiration = datetime.strptime(expiration_date, "%Y-%m-%d").date()
    return (expiration - date.today()).days


def calculate_discount(price: float, remaining_days: int) -> Tuple[float, int]:
    """Calculate the discounted price and percentage based on shelf life."""
    # Expired products cannot be sold.
    if remaining_days < 0:
        return 0.0, 0

    # Apply the same-day discount when the product expires today.
    if remaining_days == 0:
        percent = DISCOUNT_BY_DAYS["same_day"]

    # Apply the standard discount to products with more than seven days.
    elif remaining_days > 7:
        percent = DISCOUNT_BY_DAYS["above_7_days"]

    # Use the configured discount for the remaining days.
    else:
        percent = DISCOUNT_BY_DAYS.get(remaining_days, 10)

    discounted_price = round(price * (1 - percent / 100), 2)

    return discounted_price, percent


def get_owner_store(user: Record, stores: Records) -> Optional[Record]:
    """Find the store registered under a Store Owner's account."""
    return find_record(stores, "owner_id", user.get("user_id"))


def read_number(prompt: str, cast: type) -> Optional[Any]:
    """Read a number and return None if the input is invalid."""
    try:
        value = cast(input(prompt).strip())
    except ValueError:
        return None

    # Reject infinity and NaN when reading decimal numbers.
    if cast is float and not math.isfinite(value):
        return None

    return value


def all_accounts(state: AppState) -> Records:
    """Combine customer, admin, and super admin account records."""
    return state.users + state.admins + state.super_admins
