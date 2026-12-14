
"""Handle password security and staff account preparation."""

import hashlib
import hmac
import os

from core.config import PASSWORD_ITERATIONS
from core.helpers import next_id, timestamp
from core.models import AppState, Record


# ============================================================ PASSWORD SECURITY ============================================================

def hash_password(password: str) -> str:
    """Hash a password using PBKDF2 with a randomly generated salt."""

    # Generate a unique random salt for the password.
    salt = os.urandom(16).hex()

    # Derive a secure password hash using the configured iteration count.
    digest = hashlib.pbkdf2_hmac(
        "sha256",
        password.encode("utf-8"),
        bytes.fromhex(salt),
        PASSWORD_ITERATIONS
    ).hex()

    # Store the algorithm identifier, salt, and password hash.
    return f"pbkdf2${salt}${digest}"


def is_hashed(stored: str) -> bool:
    """Check whether a stored password uses the PBKDF2 format."""
    return isinstance(stored, str) and stored.startswith("pbkdf2$")


def verify_password(stored: str, entered: str) -> bool:
    """Verify a password against a hash or an older plain-text value."""

    # Support older accounts that still contain plain-text passwords.
    if not is_hashed(stored):
        return hmac.compare_digest(str(stored), entered)

    try:
        # Separate the saved salt and password hash.
        _, salt, digest = stored.split("$")

        # Hash the entered password using the same salt and settings.
        check = hashlib.pbkdf2_hmac(
            "sha256",
            entered.encode("utf-8"),
            bytes.fromhex(salt),
            PASSWORD_ITERATIONS
        ).hex()

    except ValueError:
        # Reject incorrectly formatted password hashes.
        return False

    # Compare both hashes safely.
    return hmac.compare_digest(digest, check)


# ============================================================ STAFF ACCOUNTS ============================================================

def new_staff_account(
    admin_id: str,
    username: str,
    password: str,
    role: str
) -> Record:
    """Create a new staff account with a hashed password."""

    return {
        "admin_id": admin_id,
        "username": username,
        "password": hash_password(password),
        "role": role,
        "active": True,
        "date_created": timestamp(),
    }


def normalize_staff_accounts(state: AppState) -> bool:
    """Add missing account fields to older staff records."""

    changed = False

    # Maintain separate ID prefixes for Super Admin and Admin accounts.
    for records, prefix in (
        (state.super_admins, "SA"),
        (state.admins, "A")
    ):
        for account in records:

            # Activate older accounts that do not have an active field.
            if "active" not in account:
                account["active"] = True
                changed = True

            # Assign an ID to older staff accounts without one.
            if not account.get("admin_id"):
                account["admin_id"] = next_id(records, "admin_id", prefix)
                changed = True

    return changed
