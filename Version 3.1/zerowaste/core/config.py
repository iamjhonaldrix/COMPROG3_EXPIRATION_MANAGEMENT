
"""Central configuration for application settings and constants."""

import os
import re
from pathlib import Path

# ============================================================ CONFIGURATION ============================================================

<<<<<<< HEAD
DATA_DIR = Path("data")
DATA_DIR.mkdir(parents=True, exist_ok=True)

# To add a new role, update: Configuration, AppState, JSONStorage, user_dashboard.

SUPER_ADMIN_FILE = DATA_DIR / "super_admin.json"
ADMIN_FILE = DATA_DIR / "admins.json"
USERS_FILE = DATA_DIR / "users.json"
STORES_FILE = DATA_DIR / "stores.json"
PRODUCTS_FILE = DATA_DIR / "products.json"
PURCHASES_FILE = DATA_DIR / "purchases.json"
REPORTS_FILE = DATA_DIR / "reports.json"
CHANGELOG_FILE = DATA_DIR / "changelogs.json"
=======
# When adding a new role, update the related configuration,
# AppState, JSONStorage, and dashboard logic.

# Set the main application directory and data directory.
# ZEROWASTE_DATA_DIR allows check.py to use temporary test data.
APP_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA_DIR = os.environ.get("ZEROWASTE_DATA_DIR") or os.path.join(APP_DIR, "data")

# JSON files used to store application records.
SUPER_ADMIN_FILE = "super_admin.json"
ADMIN_FILE = "admins.json"
USERS_FILE = "users.json"
STORES_FILE = "stores.json"
PRODUCTS_FILE = "products.json"
PURCHASES_FILE = "purchases.json"
REPORTS_FILE = "reports.json"
CHANGELOG_FILE = "changelogs.json"
>>>>>>> 888075b55bea219456949a5678de41e1a25b9c2b

# Directories for uploaded verification documents.
STORAGE_DIR = "Storage"
CUSTOMER_DIR = os.path.join(STORAGE_DIR, "Customer")
STORES_DIR = os.path.join(STORAGE_DIR, "Stores")

# Required documents for Store Owner verification.
STORE_REQUIRED_DOCUMENTS = [
    ("business_permit", "Business Permit"),
    ("food_inspection", "Food Inspection Permit"),
    ("inspection_records", "Inspection Record"),
    ("proof_ownership", "Proof of Ownership"),
    ("national_id", "National ID"),
]

# Available product categories.
CATEGORIES = [
    "FRESH PRODUCE",
    "DAIRY",
    "MEAT",
    "FROZEN",
    "PACKAGE",
    "CANNED",
    "DONATION",
    "OTHER",
]

# Prefix assigned to product IDs based on their category.
CATEGORY_PREFIXES = {
    "FRESH PRODUCE": "FP",
    "DAIRY": "DA",
    "MEAT": "MT",
    "FROZEN": "FZ",
    "PACKAGE": "PK",
    "CANNED": "CN",
    "DONATION": "DN",
    "OTHER": "OT",
}

# Units grouped by measurement type.
# Only Weight and Volume units allow decimal quantities.
UNITS = {
    "Weight": ["kg", "g"],
    "Volume": ["L", "mL"],
    "Count": ["piece", "pack", "box", "bottle", "can"],
    "Packaging": ["bag", "tray", "dozen", "jar", "tub", "bunch"],
}

DECIMAL_UNIT_TYPES = {"Weight", "Volume"}

# Flatten the unit groups for use in selection menus.
UNIT_OPTIONS = [
    (unit, kind)
    for kind, units in UNITS.items()
    for unit in units
]

# Default unit for older product records without a saved unit.
DEFAULT_UNIT = "piece"

# Discount percentages based on the remaining shelf life.
DISCOUNT_BY_DAYS = {
    "same_day": 80,
    "above_7_days": 10,
    7: 20,
    6: 25,
    5: 30,
    4: 35,
    3: 40,
    2: 45,
    1: 50,
}

# Maximum allowed product expiration period, approximately 10 years.
MAX_EXPIRY_DAYS = 3650

# Password requirements and hashing settings.
MIN_PASSWORD_LENGTH = 6
PASSWORD_ITERATIONS = 120_000

# Default passwords used when staff accounts are first created.
# These accounts should change their passwords after logging in.
DEFAULT_STAFF_PASSWORDS = {"admin", "superadmin"}

# Accepted Philippine mobile number formats:
# 09XXXXXXXXX, +639XXXXXXXXX, and 639XXXXXXXXX.
PHONE_PATTERN = re.compile(
    r"^(?:\+63|63|0)(9\d{2})[\s-]?(\d{3})[\s-]?(\d{4})$",
    re.ASCII
)
