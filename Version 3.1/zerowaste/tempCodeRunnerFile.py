from features.accounts import login_user, register_user, user_from_username
from features.auth_flow import run_session
from features.products import expiry_guard
from services.storage import JSONStorage, save_state
from services.session import load_session, clear_session
from core.ui import show_error, show_info, show_success


def main() -> None:
    state = JSONStorage.load_state()
    expiry_guard(state)
    logged_in = False

    try:
        username = load_session()
        if username:
            user = user_from_username(state, username)
            if user:
                print()
                show_info(f"Welcome back, {user['username']}")
                logged_in = True
                if run_session(user, state):
                    show_success("All data saved. Exiting the application now.")
                    return
                logged_in = False
            else:
                clear_session()

        while True:
            expiry_guard(state)

            print("\n" + "=" * 42)
            print("              ZEROWASTE")
            print("=" * 42)
            print("1. Login\n2. Register\n0. Exit")
            choice = input("Select: ").strip()

            if choice == "1":
                user = login_user(state)
                if user:
                    logged_in = True
                    if run_session(user, state):
                        show_success("All data saved. Exiting the application now.")
                        break
                    logged_in = False

            elif choice == "2":
                user = register_user(state)
                if user:
                    show_info("You are now logged in. No need to log in again.")
                    logged_in = True
                    if run_session(user, state):
                        show_success("All data saved. Exiting the application now.")
                        break
                    logged_in = False

            elif choice == "0":
                show_success("All data saved. Exiting the application now.")
                break

            else:
                show_error("Invalid choice. Enter 1, 2, or 0.")

    except (KeyboardInterrupt, EOFError):
        print()
        if logged_in:
            show_info("Interrupted. Your session was kept, so you will be logged in next time.")

    finally:
        save_state(state)


if __name__ == "__main__":
    main()