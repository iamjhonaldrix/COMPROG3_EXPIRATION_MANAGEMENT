
"""Load, save, and manage the application's JSON data."""

import json
import os
import shutil
from datetime import datetime
from typing import Any

from core.config import (
    ADMIN_FILE,
    CHANGELOG_FILE,
    PRODUCTS_FILE,
    PURCHASES_FILE,
    REPORTS_FILE,
    STORES_FILE,
    SUPER_ADMIN_FILE,
    USERS_FILE,
)
from services.documents import organize_verification_documents
from core.models import AppState, Records
from services.security import new_staff_account, normalize_staff_accounts


# ============================================================ JSON STORAGE ============================================================

class DataFileError(Exception):
    """Raised when an existing application data file cannot be read."""


class JSONStorage:
    """Provide methods for loading and saving application JSON records."""

    # Map AppState attributes to their corresponding JSON filenames.
    FILES = {
        "users": USERS_FILE,
        "admins": ADMIN_FILE,
        "super_admins": SUPER_ADMIN_FILE,
        "stores": STORES_FILE,
        "products": PRODUCTS_FILE,
        "purchases": PURCHASES_FILE,
        "reports": REPORTS_FILE,
        "changelogs": CHANGELOG_FILE,
    }

    @staticmethod
    def save(filename: str, records: Any) -> None:
        """Save records using a temporary file before replacing the original."""

        # Write to a temporary file to reduce the risk of incomplete JSON data.
        temporary = f"{filename}.tmp"

        with open(temporary, "w", encoding="utf-8") as file:
            json.dump(records, file, indent=4, ensure_ascii=False)

        # Replace the original file after the temporary file is written.
        os.replace(temporary, filename)

    @staticmethod
    def _default_records(filename: str) -> Records:
        """Create default staff accounts when their data files are missing."""

        # Seed the default Super Admin account.
        if filename == SUPER_ADMIN_FILE:
            return [
                new_staff_account(
                    "SA0001",
                    "superadmin",
                    "superadmin",
                    "Super Admin"
                )
            ]

        # Seed the default Admin account.
        if filename == ADMIN_FILE:
            return [
                new_staff_account(
                    "A0001",
                    "admin",
                    "admin",
                    "Admin"
                )
            ]

        # Other data collections start empty.
        return []

    @staticmethod
    def _backup_corrupted(filename: str) -> str:
        """Create a backup of an unreadable data file."""

        stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        backup = f"{filename}.corrupt_{stamp}.bak"

        try:
            shutil.copy2(filename, backup)
            return f"A copy was saved as {backup}."

        except OSError:
            return "No backup copy could be made."

    @classmethod
    def load(cls, filename: str) -> Records:
        """Load a JSON collection or create it when the file is missing."""

        # Create the file with default records if it does not exist.
        if not os.path.exists(filename):
            records = cls._default_records(filename)
            cls.save(filename, records)
            return records

        try:
            with open(filename, "r", encoding="utf-8") as file:
                records = json.load(file)

            # Application collections must be stored as JSON lists.
            if not isinstance(records, list):
                raise ValueError("Expected a JSON list.")

            return records

        except (ValueError, OSError) as error:
            # Preserve the original file instead of replacing unreadable data.
            note = cls._backup_corrupted(filename)

            raise DataFileError(
                f"{os.path.abspath(filename)} could not be read. {note} "
                "Fix or restore the file, then start the program again."
            ) from error

    @classmethod
    def load_state(cls) -> AppState:
        """Load all application records and prepare the initial app state."""

        # Load each JSON collection into the AppState object.
        state = AppState(
            users=cls.load(USERS_FILE),
            admins=cls.load(ADMIN_FILE),
            super_admins=cls.load(SUPER_ADMIN_FILE),
            stores=cls.load(STORES_FILE),
            products=cls.load(PRODUCTS_FILE),
            purchases=cls.load(PURCHASES_FILE),
            reports=cls.load(REPORTS_FILE),
            changelogs=cls.load(CHANGELOG_FILE),
        )

        # Organize older document files and update legacy staff records.
        changed = organize_verification_documents(state.users)
        changed = normalize_staff_accounts(state) or changed

        # Save the state if any records were updated.
        if changed:
            cls.save_state(state)

        return state

    @classmethod
    def save_state(cls, state: AppState) -> None:
        """Save every application collection to its corresponding JSON file."""

        for attribute, filename in cls.FILES.items():
            cls.save(filename, getattr(state, attribute))


def save_state(state: AppState) -> None:
    """Save all application records through JSONStorage."""
    JSONStorage.save_state(state)
