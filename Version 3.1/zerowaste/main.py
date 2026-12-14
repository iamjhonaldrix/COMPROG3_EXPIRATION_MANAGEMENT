"""
Start the ZeroWaste application.

Restores a saved session when there is one, otherwise shows the login screen.
"""

import os
import sys

from core.config import APP_DIR, DATA_DIR, USERS_FILE
from features.accounts import login_user, register_user, user_from_username
from features.auth_flow import run_session
from features.products import expiry_guard
from services.storage import DataFileError, JSONStorage, save_state
from services.session import load_session, clear_session
from core.ui import show_error, show_info, show_success, show_login_screen


# ============================================================ MAIN ============================================================

def open_data_folder() -> bool:
    """Work inside the data folder. Stop if old records have not been moved there."""
    users_filename = os.path.basename(USERS_FILE)

    if not os.path.isfile(os.path.join(DATA_DIR, users_filename)) and not os.environ.get("ZEROWASTE_DATA_DIR"):
        parent = os.path.dirname(APP_DIR)
        for folder in (os.getcwd(), APP_DIR, parent, os.path.dirname(parent)):
            if os.path.isfile(os.path.join(folder, users_filename)):
                show_error(
                    f"Saved records were found in {folder}. Move the .json files and the "
                    f"Storage folder into {DATA_DIR}, then start again."
                )
                return False

    os.makedirs(DATA_DIR, exist_ok=True)
    os.chdir(DATA_DIR)
    return True


def main() -> None:
    """Run the application until the user exits."""

    if not open_data_folder():
        sys.exit(1)

    # Stop with a clear message instead of overwriting an unreadable file.
    try:
        state = JSONStorage.load_state()
    except DataFileError as error:
        show_error(str(error))
        sys.exit(1)

    expiry_guard(state)

    try:
        # 1. Saved session? Auto-login.
        username = load_session()
        if username:
            user = user_from_username(state, username)
            if user:
                show_info(f"Welcome back, {user['username']} ({user['role']})!")
                if run_session(user, state):
                    show_success("All data saved. Exiting the application now.")
                    return
            else:
                clear_session()  # deleted or deactivated account

        # 2. No session: show the login screen.
        while True:
            expiry_guard(state)
            show_login_screen()

            username = input("Username: ").strip()

            if not username:
                continue

            # Exit is checked first, before any login is attempted.
            if username == "0":
                show_success("All data saved. Exiting the application now.")
                break

            if username == "1":
                user = register_user(state)
                if user:
                    show_info("You are now logged in. No need to log in again.")
            else:
                user = login_user(state, username)

            if user and run_session(user, state):
                show_success("All data saved. Exiting the application now.")
                break

    except (KeyboardInterrupt, EOFError):
        print()

    finally:
        save_state(state)


if __name__ == "__main__":
    main()
