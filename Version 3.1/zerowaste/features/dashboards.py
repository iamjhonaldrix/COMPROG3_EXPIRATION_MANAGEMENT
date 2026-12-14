from features.verification import update_phone, verification_menu
from services.changelog import view_changelogs
from core.helpers import get_owner_store
from core.models import AppState, Record
from features.moderation import (
    admin_panel,
    create_report,
    remove_product,
    resubmit_store_application,
    review_reports,
)
from features.monitoring import manage_admin_accounts, system_dashboard, view_users_and_stores
from features.products import browse_products, edit_product, post_product, view_my_products
from features.purchase_reports import purchase_reports
from features.purchases import review_purchase_requests, view_my_purchases
from core.ui import show_error, show_header, show_info


# ============================================================ ROLE DASHBOARDS ============================================================

def choose(options: list) -> str:
    """Print a numbered menu and return the choice."""
    print()
    for number, label in enumerate(options, start=1):
        print(f"{number}. {label}")
    print("0. Logout")
    return input("\nChoice: ").strip()


def user_dashboard(user: Record, state: AppState) -> None:
    while True:
        role = user["role"]
        show_header(f"{role.upper()} MENU")
        print(
            f"User: {user['username']} | Status: {user.get('status', 'Approved')} | "
            f"Trust: {user.get('trust_score', 0)}"
        )

        if role == "Super Admin":
            options = ["System dashboard", "Manage admin accounts", "View users and stores", "View changelog",
                       "Purchase reports"]
        elif role == "Admin":
            options = ["Review store applications", "Review reports", "Remove a product listing",
                       "View users and stores", "Purchase reports"]
        elif role == "Store Owner":
            store = get_owner_store(user, state.stores)
            if not store:
                show_error("Store application not found.")
                return

            print(f"Store: {store['store_name']} | Approval: {store['status']}")
            options = ["Post product", "View my products", "Edit a product", "Review purchase requests",
                       "Update phone number", "Verification documents", "Purchase reports"]
            if store.get("status") == "Rejected":
                show_info(
                    f"Application feedback: {store.get('rejection_reason', 'No reason provided.')}"
                )
            print(
                "1. Post product\n"
                "2. View my products\n"
                "3. Edit a product\n"
                "4. Review purchase requests\n"
                "5. Account verification\n"
                + ("6. Resubmit store application\n" if store.get("status") == "Rejected" else "")
                + "7. Exit (stay logged in)\n"
                "0. Logout"
            )
            choice = input("Choice: ").strip()

            if choice == "1":
                post_product(user, state)
            elif choice == "2":
                view_my_products(user, state)
            elif choice == "3":
                edit_product(user, state)
            elif choice == "4":
                review_purchase_requests(user, state)
            elif choice == "5":
                verification_menu(user, state)
            elif choice == "6" and store.get("status") == "Rejected":
                resubmit_store_application(user, state)
            elif choice == "7":
                return "exit"
            elif choice == "0":
                show_info("You have been logged out.")
                return "logout"
            else:
                max_choice = 6 if store.get("status") == "Rejected" else 5
                show_error(f"Invalid choice. Enter a number from 0 to {max_choice}.")

        elif role == "Customer":
            print(
                "1. Browse and request products\n"
                "2. View purchases/receipts\n"
                "3. Report product\n"
                "4. Account verification\n"
                "5. Exit (stay logged in)\n"
                "0. Logout"
            )
            choice = input("Choice: ").strip()

            if choice == "1":
                browse_products(user, state)
            elif choice == "2":
                view_my_purchases(user, state.purchases)
            elif choice == "3":
                create_report(user, state)
            elif choice == "4":
                verification_menu(user, state)
            elif choice == "5":
                return "exit"
            elif choice == "0":
                show_info("You have been logged out.")
                return 
            else:
                show_error("Invalid choice. Enter a number from 0 to 4.")

        else:
            show_error("Unrecognized account role.")
            return

        choice = choose(options)

        if choice == "0":
            show_info("You have been logged out.")
            return
        if not choice.isdigit() or not 1 <= int(choice) <= len(options):
            show_error(f"Invalid choice. Enter a number from 0 to {len(options)}.")
            continue

        selected = options[int(choice) - 1]
        actions = {
            "System dashboard": lambda: system_dashboard(state),
            "Manage admin accounts": lambda: manage_admin_accounts(user, state),
            "View users and stores": lambda: view_users_and_stores(state),
            "View changelog": lambda: view_changelogs(state),
            "Review store applications": lambda: admin_panel(user, state),
            "Review reports": lambda: review_reports(user, state),
            "Remove a product listing": lambda: remove_product(user, state),
            "Post product": lambda: post_product(user, state),
            "View my products": lambda: view_my_products(user, state),
            "Edit a product": lambda: edit_product(user, state),
            "Review purchase requests": lambda: review_purchase_requests(user, state),
            "Resubmit store application": lambda: resubmit_store_application(user, state),
            "Browse and request products": lambda: browse_products(user, state),
            "View purchases/receipts": lambda: view_my_purchases(user, state.purchases),
            "Report product": lambda: create_report(user, state),
            "Update phone number": lambda: update_phone(user, state),
            "Verification documents": lambda: verification_menu(user, state),
            "Purchase reports": lambda: purchase_reports(user, state),
        }
        actions[selected]()
