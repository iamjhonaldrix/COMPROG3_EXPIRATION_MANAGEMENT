# ============================================================ MESSAGE HELPERS ============================================================

WIDTH = 42


def show_header(title: str) -> None:
    print("\n" + "=" * WIDTH)
    print(title.center(WIDTH).rstrip())
    print("=" * WIDTH)


def show_success(message: str) -> None:
    print(f"\n[SUCCESS] {message}")


def show_error(message: str) -> None:
    print(f"\n[ERROR] {message}")


def show_info(message: str) -> None:
    print(f"\n[INFO] {message}")
