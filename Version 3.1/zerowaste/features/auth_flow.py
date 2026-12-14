from features.dashboards import user_dashboard
from services.session import save_session, clear_session
from services.storage import save_state


def run_session(user, state) -> bool:
    """Run one logged-in period for a user, from login until they leave.

    Returns True if the user chose to exit the app (the session is kept, so the
    next launch auto-logs in). Returns False on logout (the session is deleted,
    so the next launch shows the login screen).
    """
    # 1. Remember who is logged in (creates session.json)
    save_session(user["username"])

    # 2. Show the dashboard. The program waits here until the user leaves.
    #    user_dashboard returns "exit" or "logout".
    result = user_dashboard(user, state)

    # 3. Anything other than "exit" counts as a logout, so forget the user.
    #    This also covers error returns (for example, an unrecognized role).
    if result != "exit":
        clear_session()   # logout (or error) -> must log in again

    # 4. Save any changes the user made during the session
    save_state(state)

    # 5. Tell main.py whether to close the app or go back to the login screen
    return result == "exit"