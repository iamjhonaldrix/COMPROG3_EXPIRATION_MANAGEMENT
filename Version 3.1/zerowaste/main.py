import os
import sys

from core.config import APP_DIR, DATA_DIR, USERS_FILE
from features.accounts import login_user, register_user, username_exists
from features.dashboards import user_dashboard
from features.products import expiry_guard
from services.storage import DataFileError, JSONStorage, save_state
from core.ui import show_error, show_header, show_info, show_success


# ============================================================ MAIN ============================================================

def open_data_folder() -> bool:
    """Work inside the data folder. Stop if old records have not been moved there."""
    if not os.path.isfile(os.path.join(DATA_DIR, USERS_FILE)) and not os.environ.get("ZEROWASTE_DATA_DIR"):
        parent = os.path.dirname(APP_DIR)
        for folder in (os.getcwd(), APP_DIR, parent, os.path.dirname(parent)):
            if os.path.isfile(os.path.join(folder, USERS_FILE)):
                show_error(
                    f"Saved records were found in {folder}. Move the .json files and the "
                    f"Storage folder into {DATA_DIR}, then start again."
                )
                return False

    os.makedirs(DATA_DIR, exist_ok=True)
    os.chdir(DATA_DIR)
    return True


def offer_registration(state) -> None:
    if input("\nCreate a new account? (y/n): ").strip().lower() != "y":
        return

    user = register_user(state)
    if user:
        show_info("You are now logged in. No need to log in again.")
        user_dashboard(user, state)


def main() -> None:
    if not open_data_folder():
        sys.exit(1)

    try:
        state = JSONStorage.load_state()
    except DataFileError as error:
        show_error(str(error))
        sys.exit(1)

    while True:
        expiry_guard(state)

        show_header("ZEROWASTE LOGIN")
        print("No account yet? Just press Enter.")
        print("Type 0 to exit.\n")
        username = input("Username: ").strip()

        if username == "0":
            save_state(state)
            show_success("All data saved successfully. Exiting the application now.")
            break

        if not username:
            offer_registration(state)
        elif not username_exists(state, username):
            show_info(f"No account named '{username}' was found.")
            offer_registration(state)
        else:
            user = login_user(state, username)
            if user:
                user_dashboard(user, state)


if __name__ == "__main__":
    main()
