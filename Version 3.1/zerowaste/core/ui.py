
"""Reusable console interface and message display functions."""


# Standard width used for console headings.
WIDTH = 42


# ============================================================ MESSAGE HELPERS ============================================================

def show_header(title: str) -> None:
    """Display a centered section heading."""
    print("\n" + "=" * WIDTH)
    print(title.center(WIDTH).rstrip())
    print("=" * WIDTH)


def show_success(message: str) -> None:
    """Display a success message."""
    print(f"\n[SUCCESS] {message}")


def show_error(message: str) -> None:
    """Display an error message."""
    print(f"\n[ERROR] {message}")


def show_info(message: str) -> None:
    """Display an informational message."""
    print(f"\n[INFO] {message}")

def show_login_screen() -> None:
    """Display the login screen with the register and exit options."""

    print("\n" + "=" * 42)
    print("              ZEROWASTE")
    print("=" * 42)
    print("1. No account yet? Register")
    print("0. Exit")
    print("=" * 42)
    print("Login with your username and password.")
    print("")
