
"""Load, save, and manage the application's JSON data."""

import json
import os
import shutil
from datetime import datetime
from pathlib import Path
from typing import Any

from core.config import (
    ADMIN_FILE,
    CHANGELOG_FILE,
    DATA_DIR,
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
<<<<<<< HEAD
    def save(filename: str | os.PathLike[str], records: Any) -> None:
        target = Path(filename)
        target.parent.mkdir(parents=True, exist_ok=True)
        with open(target, "w", encoding="utf-8") as file:
=======
    def save(filename: str, records: Any) -> None:
        """Save records using a temporary file before replacing the original."""

        # Write to a temporary file to reduce the risk of incomplete JSON data.
        temporary = f"{filename}.tmp"

        with open(temporary, "w", encoding="utf-8") as file:
>>>>>>> 888075b55bea219456949a5678de41e1a25b9c2b
            json.dump(records, file, indent=4, ensure_ascii=False)

        # Replace the original file after the temporary file is written.
        os.replace(temporary, filename)

    @staticmethod
<<<<<<< HEAD
    def _default_records(filename: str | os.PathLike[str]) -> Records:
        """Fixed default accounts are seeded for the staff files only."""
        path = Path(filename)
        if path == Path(SUPER_ADMIN_FILE):
            return [new_staff_account("SA0001", "superadmin", "superadmin", "Super Admin")]
        if path == Path(ADMIN_FILE):
            return [new_staff_account("A0001", "admin", "admin", "Admin")]
        return []

    @staticmethod
    def _backup_corrupted(filename: str | os.PathLike[str]) -> None:
        """Keep a copy of an unreadable file before it is replaced."""
        source = Path(filename)
        stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        backup = source.with_name(f"{source.name}.corrupt_{stamp}.bak")
        try:
            shutil.copy2(source, backup)
            show_info(f"{source} could not be read. A backup was saved as {backup}.")
        except OSError:
            show_error(f"{source} could not be read and no backup could be made.")

    @classmethod
    def load(cls, filename: str | os.PathLike[str]) -> Records:
        target = Path(filename)
        if not target.exists():
            records = cls._default_records(target)
            cls.save(target, records)
=======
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
>>>>>>> 888075b55bea219456949a5678de41e1a25b9c2b
            return records

        try:
            with open(target, "r", encoding="utf-8") as file:
                records = json.load(file)

            # Application collections must be stored as JSON lists.
            if not isinstance(records, list):
                raise ValueError("Expected a JSON list.")

            return records

<<<<<<< HEAD
        except (json.JSONDecodeError, ValueError, OSError):
            cls._backup_corrupted(target)
            records = cls._default_records(target)
            cls.save(target, records)
            return records

    @classmethod
    def load_state(cls) -> AppState:
        Path(DATA_DIR).mkdir(parents=True, exist_ok=True)
=======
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
>>>>>>> 888075b55bea219456949a5678de41e1a25b9c2b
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
<<<<<<< HEAD
    JSONStorage.save_state(state)
=======
    """Save all application records through JSONStorage."""
    JSONStorage.save_state(state)
>>>>>>> 888075b55bea219456949a5678de41e1a25b9c2b
