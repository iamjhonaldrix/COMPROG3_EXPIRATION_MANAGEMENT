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
from core.models import AppState, Records
from core.ui import show_error, show_info
from services.documents import organize_verification_documents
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
    def save(filename: str | os.PathLike[str], records: Any) -> None:
        """Write JSON records to a temporary file, then atomically replace the target."""
        target = Path(filename)
        target.parent.mkdir(parents=True, exist_ok=True)
        temporary = target.with_name(f"{target.name}.tmp")

        try:
            with open(temporary, "w", encoding="utf-8") as file:
                json.dump(records, file, indent=4, ensure_ascii=False)
                file.flush()
                os.fsync(file.fileno())
            os.replace(temporary, target)
        except Exception:
            if temporary.exists():
                temporary.unlink(missing_ok=True)
            raise

    @staticmethod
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
            return records

        try:
            with open(target, "r", encoding="utf-8") as file:
                records = json.load(file)

            # Application collections must be stored as JSON lists.
            if not isinstance(records, list):
                raise ValueError("Expected a JSON list.")

            return records

        except (json.JSONDecodeError, ValueError, OSError):
            cls._backup_corrupted(target)
            records = cls._default_records(target)
            cls.save(target, records)
            return records

    @classmethod
    def load_state(cls) -> AppState:
        Path(DATA_DIR).mkdir(parents=True, exist_ok=True)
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