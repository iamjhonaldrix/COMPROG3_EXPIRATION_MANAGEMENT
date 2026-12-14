
"""Data models used to organize application records."""

from dataclasses import dataclass
from typing import Any, Dict, List


# A single application record stored as a dictionary.
Record = Dict[str, Any]

# A collection of application records.
Records = List[Record]


@dataclass
class AppState:
    """Hold all application records in one in-memory object."""

    users: Records
    admins: Records
    super_admins: Records
    stores: Records
    products: Records
    purchases: Records
    reports: Records
    changelogs: Records
