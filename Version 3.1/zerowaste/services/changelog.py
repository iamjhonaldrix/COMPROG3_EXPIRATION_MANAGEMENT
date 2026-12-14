
"""Record and display important activities performed in the system."""

from core.config import CHANGELOG_FILE
from core.helpers import next_id, timestamp
from core.models import AppState, Record
from services.storage import JSONStorage
from core.ui import show_error, show_header, show_info


# ============================================================ CHANGELOG ============================================================

def log_activity(
    state: AppState,
    user: Record,
    action: str,
    description: str
) -> None:
    """Save an activity record without storing passwords or document contents."""

    # Use the available account identifier as the activity's actor ID.
    actor_id = (
        user.get("user_id")
        or user.get("admin_id")
        or user.get("username", "")
    )

    # Create and append a new changelog entry.
    state.changelogs.append(
        {
            "log_id": next_id(state.changelogs, "log_id", "LOG"),
            "user_id": actor_id,
            "username": user.get("username", ""),
            "role": user.get("role", ""),
            "action": action,
            "description": description,
            "date_created": timestamp(),
        }
    )

    # Save the updated changelog collection.
    JSONStorage.save(CHANGELOG_FILE, state.changelogs)


def view_changelogs(state: AppState) -> None:
    """Display recent or all recorded system activities."""
    show_header("SYSTEM CHANGELOG")

    if not state.changelogs:
        show_info("No activities have been recorded yet.")
        return

    # Ask how many recent entries the user wants to display.
    raw = input(
        "How many recent entries to show? "
        "(Enter for 20, 'all' for everything): "
    ).strip().lower()

    if raw == "all":
        entries = state.changelogs
    elif raw == "":
        entries = state.changelogs[-20:]
    elif raw.isdigit() and int(raw) > 0:
        entries = state.changelogs[-int(raw):]
    else:
        show_error("Enter a positive number or 'all'.")
        return

    # Display the newest activities first.
    for entry in reversed(entries):
        print(
            f"{entry['log_id']} | {entry['date_created']} | "
            f"{entry['username']} ({entry['role']}) | "
            f"{entry['action']} | {entry['description']}"
        )

    print(
        f"\nShowing {len(entries)} of "
        f"{len(state.changelogs)} entries (newest first)."
    )
