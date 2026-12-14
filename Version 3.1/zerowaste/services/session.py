import json
import os

# Path to the session file. It is built from this file's location, so it always
# ends up in the project root (next to main.py), no matter which folder the
# program is launched from.
#   abspath(__file__)  -> full path of this file (services/session.py)
#   first dirname      -> the services/ folder
#   second dirname     -> the project root
SESSION_FILE = os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
    "session.json",
)


def save_session(username: str) -> None:
    """Remember who is logged in by writing the username to session.json.

    Called right after a successful login or registration.
    Only the username is stored, never the password.
    """
    with open(SESSION_FILE, "w", encoding="utf-8") as f:
        json.dump({"username": username}, f)


def load_session():
    """Return the saved username, or None if nobody is logged in.

    Called at startup to decide between auto-login and the login screen.
    """
    # No file means no one is logged in
    if not os.path.exists(SESSION_FILE):
        return None
    try:
        with open(SESSION_FILE, "r", encoding="utf-8") as f:
            return json.load(f).get("username")
    except (json.JSONDecodeError, OSError):
        # Corrupted or unreadable file: treat it as logged out instead of crashing
        return None


def clear_session() -> None:
    """Forget the logged-in user by deleting session.json.

    Called on logout, or when the saved account no longer exists or is deactivated.
    """
    if os.path.exists(SESSION_FILE):
        os.remove(SESSION_FILE)