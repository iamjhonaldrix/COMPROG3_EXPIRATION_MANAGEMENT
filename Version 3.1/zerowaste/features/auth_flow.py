from features.dashboards import user_dashboard
from services.session import save_session, clear_session
from services.storage import save_state


def run_session(user, state) -> bool:
    """Returns True if the user chose to exit the app (session kept)."""
    save_session(user["username"])
    result = user_dashboard(user, state)

    if result != "exit":
        clear_session()   # logout (or error) -> must log in again

    save_state(state)
    return result == "exit"