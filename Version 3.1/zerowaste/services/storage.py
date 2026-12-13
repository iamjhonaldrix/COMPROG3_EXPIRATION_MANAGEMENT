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
    """A saved data file exists but cannot be read."""


class JSONStorage:
    """Loads and saves the application's JSON collections."""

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
        # Write a temporary file first, so a crash cannot leave a half-written file.
        temporary = f"{filename}.tmp"
        with open(temporary, "w", encoding="utf-8") as file:
            json.dump(records, file, indent=4, ensure_ascii=False)
        os.replace(temporary, filename)

    @staticmethod
    def _default_records(filename: str) -> Records:
        """Fixed default accounts are seeded for the staff files only."""
        if filename == SUPER_ADMIN_FILE:
            return [new_staff_account("SA0001", "superadmin", "superadmin", "Super Admin")]
        if filename == ADMIN_FILE:
            return [new_staff_account("A0001", "admin", "admin", "Admin")]
        return []

    @staticmethod
    def _backup_corrupted(filename: str) -> str:
        """Keep a copy of an unreadable file. Returns a note for the user."""
        stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        backup = f"{filename}.corrupt_{stamp}.bak"
        try:
            shutil.copy2(filename, backup)
            return f"A copy was saved as {backup}."
        except OSError:
            return "No backup copy could be made."

    @classmethod
    def load(cls, filename: str) -> Records:
        if not os.path.exists(filename):
            records = cls._default_records(filename)
            cls.save(filename, records)
            return records

        try:
            with open(filename, "r", encoding="utf-8") as file:
                records = json.load(file)

            if not isinstance(records, list):
                raise ValueError("Expected a JSON list.")

            return records

        except (ValueError, OSError) as error:
            # Never overwrite a file we could not read.
            note = cls._backup_corrupted(filename)
            raise DataFileError(
                f"{os.path.abspath(filename)} could not be read. {note} "
                "Fix or restore the file, then start the program again."
            ) from error

    @classmethod
    def load_state(cls) -> AppState:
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

        changed = organize_verification_documents(state.users)
        changed = normalize_staff_accounts(state) or changed

        if changed:
            cls.save_state(state)

        return state

    @classmethod
    def save_state(cls, state: AppState) -> None:
        for attribute, filename in cls.FILES.items():
            cls.save(filename, getattr(state, attribute))


def save_state(state: AppState) -> None:
    JSONStorage.save_state(state)
