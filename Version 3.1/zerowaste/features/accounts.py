
"""
Handles customer and Store Owner registration and account login.

This module checks usernames, validates new passwords, creates accounts,
and verifies login credentials for customers, store owners, admins,
and the Super Admin.
"""

from typing import Optional

from services.changelog import log_activity
from core.config import DEFAULT_STAFF_PASSWORDS, MIN_PASSWORD_LENGTH
from core.helpers import all_accounts, next_id, timestamp
from core.models import AppState, Record
from services.security import hash_password, is_hashed, verify_password
from services.storage import save_state
from core.ui import show_error, show_header, show_info, show_success
from services.validation import prompt_phone


# ============================================================ REGISTRATION AND LOGIN ============================================================

def username_exists(state: AppState, username: str) -> bool:
    """
    Check whether a username is already used by any account.

    The comparison is case insensitive to prevent duplicate usernames
    with different letter casing.
    """
    return any(
        a.get("username", "").lower() == username.lower()
        for a in all_accounts(state)
    )


def prompt_new_password() -> Optional[str]:
    """
    Ask the user to enter and confirm a new password.

    Returns None if the user cancels by pressing Enter.
    """
    while True:
        password = input(
            f"Password (at least {MIN_PASSWORD_LENGTH} characters, Enter to cancel): "
        ).strip()

        if not password:
            return None

        # Check the minimum password length.
        if len(password) < MIN_PASSWORD_LENGTH:
            show_error(
                f"Password must be at least {MIN_PASSWORD_LENGTH} characters long."
            )
            continue

        # Prevent users from choosing the default staff passwords.
        if password in DEFAULT_STAFF_PASSWORDS:
            show_error("That password is too easy to guess. Choose another one.")
            continue

        # Require the user to enter the same password twice.
        if input("Confirm password: ").strip() != password:
            show_error("The passwords do not match. Please try again.")
            continue

        return password


def register_user(state: AppState) -> Optional[Record]:
    """
    Register a new Customer or Store Owner account.

    Store Owner accounts and their store records are initially marked
    as Pending until an Admin reviews the application.
    Returns the new account after successful registration.
    """
    show_header("CREATE ACCOUNT")
    print("1. Customer\n2. Store Owner")
    role_choice = input("\nSelect role: ").strip()

    # Accept only the two supported account roles.
    if role_choice not in ("1", "2"):
        show_error("Invalid role. Enter 1 for Customer or 2 for Store Owner.")
        return None

    role = "Customer" if role_choice == "1" else "Store Owner"

    # Get and validate the username.
    print()
    username = input("Username: ").strip()

    if not username or username in ("0", "1"):
        show_error("Username cannot be empty, 0, or 1.")
        return None

    if username_exists(state, username):
        show_error(
            f"The username '{username}' is already taken. Please choose another one."
        )
        return None

    # Request a valid password and confirm it.
    password = prompt_new_password()
    if not password:
        show_info("Registration cancelled.")
        return None

    # Validate the user's mobile number.
    phone = prompt_phone()
    if not phone:
        show_info("Registration cancelled.")
        return None

    # Save the user's city or area in uppercase.
    area = input("City/Area: ").strip().upper()
    if not area:
        show_error("City/Area cannot be empty.")
        return None

    # Store Owners must provide a store name during registration.
    store_name = ""
    if role == "Store Owner":
        store_name = input("Store name: ").strip()
        if not store_name:
            show_error("Store name cannot be empty. Registration cancelled.")
            return None

    # Create the account record with a hashed password.
    user = {
        "user_id": next_id(state.users, "user_id", "U"),
        "username": username,
        "password": hash_password(password),
        "role": role,
        "phone": phone,
        "area": area,
        "status": "Pending" if role == "Store Owner" else "Approved",
        "active": True,
        "trust_score": 0,
        "date_created": timestamp(),
        "verification_docs": {},
    }
    state.users.append(user)

    # Create a separate store record for Store Owner accounts.
    if role == "Store Owner":
        state.stores.append(
            {
                "store_id": next_id(state.stores, "store_id", "S"),
                "owner_id": user["user_id"],
                "store_name": store_name,
                "area": area,
                "status": "Pending",
                "trust_score": 0,
                "date_created": timestamp(),
            }
        )

        show_success(
            f"Account created. Your store '{store_name}' was submitted for review. "
            "You can post products once an admin approves it. Upload your documents "
            "under 'Account Verification' to speed up the review."
        )
    else:
        show_success("Customer account created.")

    # Save the new account and record the registration activity.
    save_state(state)
    log_activity(state, user, "REGISTER", f"Registered a new {role} account")

    return user

# ============================================================ HELPER FOR USER SESSION  ============================================================

def _login_accounts(state: AppState):
    """Return every account paired with its staff role (None for users)."""

    return (
        [(a, "Super Admin") for a in state.super_admins]
        + [(a, "Admin") for a in state.admins]
        + [(a, None) for a in state.users]
    )



def _to_session_user(account: Record, staff_role: Optional[str]) -> Record:
    """Prepare an account for the dashboard."""

    # Staff accounts need the extra fields that the dashboard displays.
    if staff_role:
        user = dict(account)
        user["role"] = account.get("role", staff_role)
        user["status"] = "Approved"
        user.setdefault("trust_score", 0)
        return user
    return account


def user_from_username(state: AppState, username: str) -> Optional[Record]:
    """Used for auto-login. No password check, since the session already proved it."""

    for account, staff_role in _login_accounts(state):
        if account.get("username", "").lower() == username.lower():
            if not account.get("active", True):
                return None  # deactivated since last login
            return _to_session_user(account, staff_role)
    return None


def login_user(state: AppState, username: str) -> Optional[Record]:
    """
    Authenticate an account using its username and password.

    Default staff passwords must be replaced before login can continue.
    """
    password = input("Password: ").strip()

    for account, staff_role in _login_accounts(state):
        if account.get("username", "").lower() != username.lower():
            continue

        # Verify the entered password against the stored password.
        if not verify_password(account.get("password", ""), password):
            break

        # Prevent deactivated accounts from accessing the system.
        if not account.get("active", True):
            show_error(
                "This account has been deactivated. Please contact the Super Admin."
            )
            return None

        # Require staff members using default passwords to create new ones.
        if staff_role and password in DEFAULT_STAFF_PASSWORDS:
            show_info(
                "You are using a default password. Set a new one to continue."
            )

            new_password = prompt_new_password()
            if not new_password:
                show_info("Login cancelled. The password was not changed.")
                return None

            account["password"] = hash_password(new_password)
            save_state(state)
            log_activity(
                state,
                account,
                "CHANGE_PASSWORD",
                "Replaced a default password",
            )

        # Upgrade older plain text passwords to hashed passwords after login.
        elif not is_hashed(account.get("password", "")):
            account["password"] = hash_password(password)
            save_state(state)

        user = _to_session_user(account, staff_role)
        show_success(f"Welcome, {user['username']} ({user['role']})!")
        return user

    show_error("Incorrect username or password. Please try again.")
    return None
