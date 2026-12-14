
"""
Generate monthly and yearly purchase reports.

Store Owners can view reports for their own store.
Admins and the Super Admin can view reports across all stores.
"""

from datetime import date, datetime
from typing import Optional

from core.config import DEFAULT_UNIT
from core.helpers import find_record, get_owner_store
from core.models import AppState, Record, Records
from core.ui import show_error, show_header, show_info
from services.validation import format_quantity


# ============================================================ PURCHASE REPORTS ============================================================
# Requests are counted by the date they were submitted.
# Confirmed transactions and sales are counted by the date they were confirmed.

# These are the purchase statuses included in confirmed transaction reports.
CONFIRMED_STATUSES = ("Confirmed", "Completed")


def requests_in(purchases: Records, period: str) -> Records:
    """Return purchase requests created within the selected period."""
    return [
        p for p in purchases
        if str(p.get("created_at", "")).startswith(period)
    ]


def confirmed_in(purchases: Records, period: str) -> Records:
    """Return confirmed purchases based on their confirmation date."""
    return [
        p for p in purchases
        if p.get("status") in CONFIRMED_STATUSES
        and str(p.get("confirmed_at") or p.get("created_at", "")).startswith(period)
    ]


def total_sales(purchases: Records) -> float:
    """Calculate the total value of confirmed purchases."""
    return sum(p.get("total_price", 0) for p in purchases)


def print_summary(purchases: Records, period: str) -> None:
    """Display the request counts and confirmed sales for a period."""
    requests = requests_in(purchases, period)
    confirmed = confirmed_in(purchases, period)

    # Count requests according to their current status.
    def count(*statuses: str) -> int:
        return sum(1 for p in requests if p.get("status") in statuses)

    print(f"\nRequests made          : {len(requests)}")
    print(f"  Pending              : {count('Pending')}")
    print(f"  Confirmed            : {count(*CONFIRMED_STATUSES)}")
    print(f"  Rejected             : {count('Rejected')}")
    print(f"Confirmed transactions : {len(confirmed)}")
    print(f"Confirmed sales        : PHP {total_sales(confirmed):,.2f}")


def print_store_breakdown(state: AppState, purchases: Records, period: str) -> None:
    """Display request counts and confirmed sales for each store."""
    confirmed = confirmed_in(purchases, period)

    # Include stores with requests or confirmed transactions in the period.
    store_ids = sorted({
        p.get("store_id", "")
        for p in requests_in(purchases, period) + confirmed
    })

    if not store_ids:
        return

    print("\nBy store:")
    for store_id in store_ids:
        store = find_record(state.stores, "store_id", store_id)
        name = store["store_name"] if store else "Unknown store"

        # Separate each store's requests from its confirmed transactions.
        own_confirmed = [
            p for p in confirmed
            if p.get("store_id") == store_id
        ]
        own_requests = [
            p for p in requests_in(purchases, period)
            if p.get("store_id") == store_id
        ]

        print(
            f"  {store_id} {name} | Requests: {len(own_requests)} | "
            f"Confirmed: {len(own_confirmed)} | PHP {total_sales(own_confirmed):,.2f}"
        )


def monthly_report(state: AppState, purchases: Records, all_stores: bool) -> None:
    """Generate a report for a selected month."""
    raw = input("\nMonth (YYYY-MM, Enter for this month): ").strip() or date.today().strftime("%Y-%m")

    # Validate the month format and convert it into a date object.
    try:
        month = datetime.strptime(raw, "%Y-%m")
    except ValueError:
        show_error("Enter the month like 2026-12.")
        return

    period = month.strftime("%Y-%m")
    show_header(f"REPORT: {month.strftime('%B %Y').upper()}")

    print_summary(purchases, period)

    # Only system-wide reports include a store breakdown.
    if all_stores:
        print_store_breakdown(state, purchases, period)

    confirmed = confirmed_in(purchases, period)
    if not confirmed:
        show_info("No confirmed transactions in this month.")
        return

    print("\nConfirmed transactions:")

    # Sort transactions by their confirmation date.
    for p in sorted(
        confirmed,
        key=lambda item: item.get("confirmed_at") or item.get("created_at", "")
    ):
        when = str(p.get("confirmed_at") or p.get("created_at", ""))[:10]
        quantity = format_quantity(
            p.get("quantity", 0),
            p.get("unit", DEFAULT_UNIT)
        )

        print(
            f"  {when} | {p.get('purchase_id')} | {p.get('product_name')} | "
            f"{quantity} | PHP {p.get('total_price', 0):,.2f}"
        )


def yearly_report(state: AppState, purchases: Records, all_stores: bool) -> None:
    """Generate a report with monthly totals for a selected year."""
    year = input("\nYear (YYYY, Enter for this year): ").strip() or str(date.today().year)

    if not (len(year) == 4 and year.isdigit()):
        show_error("Enter the year like 2026.")
        return

    show_header(f"REPORT: {year}")
    print(f"\n{'Month':<10}{'Requests':>9}{'Confirmed':>11}{'Sales (PHP)':>14}")

    # Display request counts and confirmed sales for each month.
    for number in range(1, 13):
        period = f"{year}-{number:02d}"
        confirmed = confirmed_in(purchases, period)

        print(
            f"{date(2000, number, 1).strftime('%B'):<10}"
            f"{len(requests_in(purchases, period)):>9}"
            f"{len(confirmed):>11}"
            f"{total_sales(confirmed):>14,.2f}"
        )

    # Display the overall totals for the selected year.
    print_summary(purchases, year)

    if all_stores:
        print_store_breakdown(state, purchases, year)


def purchase_reports(user: Record, state: AppState) -> None:
    """Show purchase reports based on the user's account role."""
    role = user.get("role")
    store: Optional[Record] = None

    # Store Owners can only access reports for their own store.
    if role == "Store Owner":
        store = get_owner_store(user, state.stores)
        if not store:
            show_error("No store record found for your account.")
            return

    # Only Admins and the Super Admin can view reports for all stores.
    elif role not in ("Admin", "Super Admin"):
        show_error("Purchase reports are not available for your account.")
        return

    while True:
        show_header("PURCHASE REPORTS")
        print(f"Store: {store['store_name']}" if store else "All stores")
        print("\n1. Monthly report\n2. Yearly report\n0. Back")

        choice = input("\nChoice: ").strip()

        # Filter the records when a Store Owner opens the reports.
        purchases = state.purchases
        if store:
            purchases = [
                p for p in purchases
                if p.get("store_id") == store["store_id"]
            ]

        if choice == "0":
            return
        if choice == "1":
            monthly_report(state, purchases, all_stores=store is None)
        elif choice == "2":
            yearly_report(state, purchases, all_stores=store is None)
        else:
            show_error("Invalid choice. Enter 1, 2, or 0.")
