
"""
Handles product listing, editing, browsing, and expiration management.

Store Owners can post and update products.
Customers can browse available products and submit purchase requests.
The system automatically updates product statuses based on expiration
dates and available stock.
"""

from datetime import date, timedelta

from services.changelog import log_activity
from core.config import CATEGORY_PREFIXES, DEFAULT_UNIT, MAX_EXPIRY_DAYS
from core.helpers import (
    calculate_discount,
    find_record,
    get_owner_store,
    get_remaining_days,
    next_id,
    read_number,
    timestamp,
)
from core.models import AppState, Record
from services.storage import save_state
from core.ui import show_error, show_header, show_info, show_success
from services.validation import (
    choose_category,
    format_quantity,
    parse_quantity,
    prompt_unit,
    quantity_rule,
)


# ============================================================ PRODUCT LISTING AND EXPIRATION ============================================================

def refresh_product_status(product: Record) -> None:
    """
    Update the product status based on its expiration date and stock.

    A product can be Available, Sold Out, Expired, or Removed.
    Removed products remain removed even when this function is called.
    """
    if product.get("status") == "Removed":
        return

    # Check whether the product has a valid expiration date.
    try:
        remaining = get_remaining_days(product["expiration_date"])
    except (KeyError, TypeError, ValueError):
        product["status"] = "Removed"
        return

    # Determine the product's current availability.
    if remaining < 0:
        product["status"] = "Expired"
    elif product.get("quantity", 0) <= 0:
        product["status"] = "Sold Out"
    else:
        product["status"] = "Available"


def expiry_guard(state: AppState) -> None:
    """
    Check all product expiration dates and update their statuses.

    Expired products are marked as Expired.
    Products with invalid expiration dates are marked as Removed.
    Existing records are not deleted.
    """
    changed = False

    for product in state.products:
        try:
            remaining = get_remaining_days(product["expiration_date"])

            # Mark products that have passed their expiration date.
            if remaining < 0 and product.get("status") not in ("Expired", "Removed"):
                product["status"] = "Expired"
                product["last_updated"] = timestamp()
                changed = True

        except (KeyError, TypeError, ValueError):
            # Remove listings with missing or invalid expiration dates.
            if product.get("status") != "Removed":
                product["status"] = "Removed"
                product["last_updated"] = timestamp()
                changed = True

    # Save only when at least one product status has changed.
    if changed:
        save_state(state)


def describe_price(product: Record, remaining_days: int) -> str:
    """
    Calculate and format the discounted price of a product.

    The discount depends on the number of days remaining before expiration.
    """
    unit = product.get("unit", DEFAULT_UNIT)

    price, percent = calculate_discount(
        product["original_price"],
        remaining_days,
    )

    return (
        f"PHP {price:.2f} per {unit} ({percent}% off, "
        f"original PHP {product['original_price']:.2f})"
    )


# ============================================================ POST PRODUCT ============================================================

def post_product(user: Record, state: AppState) -> None:
    """
    Allow an approved Store Owner to post a new product listing.

    The product receives an ID based on its selected category.
    The Store Owner must confirm the product details before saving.
    """
    store = get_owner_store(user, state.stores)

    # Only approved stores are allowed to post products.
    if not store or store.get("status") != "Approved":
        current = store.get("status") if store else "not registered"

        show_error(
            f"Your store status is '{current}'. Only approved stores can post products. "
            "Please wait for an admin to approve your application."
        )
        return

    show_header("POST PRODUCT")

    # Get the product name.
    name = input("Product name: ").strip()

    if not name:
        show_error("Product name cannot be empty.")
        return

    # Let the Store Owner select a product category.
    valid, category = choose_category()

    if not valid or category is None:
        return

    # Select the unit used to measure the product.
    unit = prompt_unit()

    if not unit:
        show_info("Posting cancelled.")
        return

    # Get and validate the original price per unit.
    price = read_number(f"Original price per {unit} (PHP): ", float)

    if price is None or round(price, 2) <= 0:
        show_error(
            f"Enter a price greater than 0 for one {unit}, such as 100 or 49.50."
        )
        return

    # Get and validate the available product quantity.
    quantity = parse_quantity(
        input(f"Available stock in {unit}: ").strip(),
        unit,
    )

    if quantity is None:
        show_error(
            f"Invalid quantity. It must be greater than 0. {quantity_rule(unit)}"
        )
        return

    # Get the number of days remaining before expiration.
    days = read_number("Days until expiration (0 = expires today): ", int)

    if days is None or not 0 <= days <= MAX_EXPIRY_DAYS:
        show_error(
            f"Enter the days until expiration as a whole number from 0 to {MAX_EXPIRY_DAYS}."
        )
        return

    # Calculate the expiration date and applicable discount.
    expiration_date = (
        date.today() + timedelta(days=days)
    ).strftime("%Y-%m-%d")

    final_price, percent = calculate_discount(price, days)

    # Display the product details before saving.
    print("\nProduct summary")
    print(f"  Name       : {name} ({category})")
    print(f"  Stock      : {format_quantity(quantity, unit)}")
    print(f"  Expires    : {expiration_date} ({days} day(s) left)")
    print(f"  Discount   : {percent}%")
    print(
        f"  Price      : PHP {final_price:.2f} per {unit} "
        f"(original PHP {price:.2f})"
    )

    # Require confirmation before creating the product listing.
    if input("Confirm post? (y/n): ").strip().lower() != "y":
        show_info("Posting cancelled. Nothing was saved.")
        return

    # Create the product record with its category-based ID.
    product = {
        "product_id": next_id(
            state.products,
            "product_id",
            CATEGORY_PREFIXES[category],
        ),
        "store_id": store["store_id"],
        "name": name,
        "category": category,
        "unit": unit,
        "original_price": round(price, 2),  # Price per unit.
        "quantity": quantity,
        "expiration_date": expiration_date,
        "status": "Available",
        "date_posted": timestamp(),
        "last_updated": timestamp(),
    }

    state.products.append(product)

    # Save the new listing and record the activity.
    save_state(state)
    log_activity(
        state,
        user,
        "POST_PRODUCT",
        f"Posted {name} ({product['product_id']})",
    )

    show_success(
        f"{name} was posted as {product['product_id']} and is now visible to customers."
    )


# ============================================================ VIEW MY PRODUCTS ============================================================

def view_my_products(user: Record, state: AppState) -> None:
    """
    Display all product listings belonging to the Store Owner.

    Includes product IDs, stock quantities, expiration dates,
    original prices, and current statuses.
    """
    store = get_owner_store(user, state.stores)

    # Retrieve only products belonging to the current Store Owner.
    own_products = [
        p for p in state.products
        if store and p.get("store_id") == store["store_id"]
    ]

    if not own_products:
        show_info("You have not posted any products yet.")
        return

    show_header("MY PRODUCTS")

    # Display the details of each product listing.
    for product in own_products:
        unit = product.get("unit", DEFAULT_UNIT)

        print(
            f"{product['product_id']} | {product['name']} | "
            f"Stock: {format_quantity(product['quantity'], unit)} | "
            f"Expires: {product['expiration_date']} | "
            f"PHP {product['original_price']:.2f}/{unit} | {product['status']}"
        )


# ============================================================ EDIT PRODUCT ============================================================

def edit_product(user: Record, state: AppState) -> None:
    """
    Allow a Store Owner to update their existing product listings.

    Store Owners can change the product name, category, original price,
    stock quantity, and expiration date.
    """
    store = get_owner_store(user, state.stores)

    if not store:
        show_error("No store record found for your account.")
        return

    # Retrieve the Store Owner's products that have not been removed.
    editable = [
        p for p in state.products
        if p.get("store_id") == store["store_id"]
        and p.get("status") != "Removed"
    ]

    if not editable:
        show_info("You have no editable products. Removed listings cannot be edited.")
        return

    # Display the Store Owner's products before selecting one.
    view_my_products(user, state)

    product_id = input("\nProduct ID to edit (Enter to cancel): ").strip().upper()

    if not product_id:
        return

    # Make sure the selected product belongs to the current Store Owner.
    product = next(
        (p for p in editable if p["product_id"] == product_id),
        None,
    )

    if not product:
        show_error(f"{product_id} is not one of your editable products.")
        return

    unit = product.get("unit", DEFAULT_UNIT)

    # Keep displaying the edit menu until the user finishes.
    while True:
        print(
            f"\nEditing {product['product_id']} - {product['name']} | "
            f"Stock: {format_quantity(product['quantity'], unit)} | "
            f"PHP {product['original_price']:.2f}/{unit} | "
            f"Expires: {product['expiration_date']}"
        )

        print(
            "1. Name\n2. Category\n3. Original price per unit\n"
            "4. Stock quantity\n5. Expiration\n0. Done"
        )

        choice = input("Edit which field: ").strip()

        if choice == "0":
            return

        # Update the product name.
        if choice == "1":
            name = input("New product name: ").strip()

            if not name:
                show_error("Product name cannot be empty.")
                continue

            product["name"] = name

        # Update the product category.
        elif choice == "2":
            valid, category = choose_category()

            if not valid:
                continue

            product["category"] = category

        # Update the original price per unit.
        elif choice == "3":
            price = read_number(
                f"New original price per {unit} (PHP): ",
                float,
            )

            if price is None or round(price, 2) <= 0:
                show_error("Enter a price greater than 0.")
                continue

            product["original_price"] = round(price, 2)

        # Update the available stock quantity.
        elif choice == "4":
            text = input(f"New stock in {unit} (0 = sold out): ").strip()

            quantity = 0 if text == "0" else parse_quantity(text, unit)

            if quantity is None:
                show_error(f"Invalid quantity. {quantity_rule(unit)}")
                continue

            product["quantity"] = quantity

        # Update the product expiration date.
        elif choice == "5":
            days = read_number("New days until expiration (0 = today): ", int)

            if days is None or not 0 <= days <= MAX_EXPIRY_DAYS:
                show_error(
                    f"Enter a whole number from 0 to {MAX_EXPIRY_DAYS}."
                )
                continue

            product["expiration_date"] = (
                date.today() + timedelta(days=days)
            ).strftime("%Y-%m-%d")

        else:
            show_error("Invalid choice. Enter a number from 0 to 5.")
            continue

        # Update the product status after changing its details.
        product["last_updated"] = timestamp()
        refresh_product_status(product)

        # Save the changes and record the update.
        save_state(state)
        log_activity(
            state,
            user,
            "UPDATE_PRODUCT",
            f"Updated {product['name']} ({product['product_id']})",
        )

        show_success(
            f"{product['product_id']} was updated. "
            f"Current status: {product['status']}."
        )


# ============================================================ BROWSE PRODUCTS AND PURCHASE REQUESTS ============================================================

def browse_products(user: Record, state: AppState) -> None:
    """
    Allow Customers to browse available products and submit purchase requests.

    Customers can filter products by area, name, and category.
    Pending requests do not reserve stock. Stock is deducted only
    after the Store Owner confirms the purchase request.
    """
    # Update expired product statuses before displaying listings.
    expiry_guard(state)

    show_header("BROWSE PRODUCTS")

    print(
        f"Your area: {user.get('area', '')}. "
        "Leave area blank to search all areas."
    )

    # Get the customer's preferred search filters.
    area_filter = input("Area filter: ").strip().upper()
    name_filter = input("Product name filter (blank for all): ").strip().lower()

    valid, selected_category = choose_category(allow_all=True)

    if not valid:
        return

    matches = []

    # Find products that meet the selected search conditions.
    for product in state.products:

        # Skip unavailable products and listings without stock.
        if (
            product.get("status") != "Available"
            or product.get("quantity", 0) <= 0
        ):
            continue

        # Skip products that are expired or have invalid expiration dates.
        try:
            if get_remaining_days(product["expiration_date"]) < 0:
                continue
        except (KeyError, TypeError, ValueError):
            continue

        # Only display products from approved stores.
        store = find_record(
            state.stores,
            "store_id",
            product.get("store_id"),
        )

        if not store or store.get("status") != "Approved":
            continue

        # Apply the area, product name, and category filters.
        if area_filter and store.get("area", "").upper() != area_filter:
            continue

        if name_filter and name_filter not in product.get("name", "").lower():
            continue

        if selected_category and product.get("category") != selected_category:
            continue

        matches.append((product, store))

    # Show products from the customer's own area first.
    matches.sort(
        key=lambda item: (
            item[1].get("area", "").upper()
            != user.get("area", "").upper()
        )
    )

    if not matches:
        show_info(
            "No products matched your search. Try a different area, name, or category."
        )
        return

    # Display matching products with their stock and discounted prices.
    for product, store in matches:
        unit = product.get("unit", DEFAULT_UNIT)
        remaining = get_remaining_days(product["expiration_date"])

        print(
            f"\n{product['product_id']} | {product['name']} | "
            f"{product['category']}"
        )

        print(
            f"Store: {store['store_name']} | Area: {store['area']} | "
            f"Stock: {format_quantity(product['quantity'], unit)}"
        )

        print(
            f"Expires: {product['expiration_date']} "
            f"({remaining} day(s) left)"
        )

        print(describe_price(product, remaining))

    # Ask the Customer to select a product from the displayed results.
    product_id = input("\nProduct ID to request (Enter to cancel): ").strip().upper()

    if not product_id:
        return

    # Prevent requests for products that were not included in the search results.
    chosen = next(
        (m for m in matches if m[0]["product_id"] == product_id),
        None,
    )

    if not chosen:
        show_error(
            f"{product_id} was not in the search results above. "
            "Please choose a listed product."
        )
        return

    product, store = chosen
    unit = product.get("unit", DEFAULT_UNIT)
    available_stock = product["quantity"]

    # Ask for the requested quantity.
    text = input(
        f"Quantity to request in {unit} "
        f"(up to {format_quantity(available_stock, unit)}): "
    ).strip()

    quantity = parse_quantity(text, unit)

    if quantity is None:
        show_error(f"Invalid quantity. {quantity_rule(unit)}")
        return

    # Make sure the requested quantity does not exceed available stock.
    if quantity > available_stock:
        show_error(
            f"You requested {format_quantity(quantity, unit)}, but only "
            f"{format_quantity(available_stock, unit)} is available."
        )
        return

    # Let the Customer choose the fulfillment method.
    print("1. Store Pickup\n2. Same-Day Express (arranged with store)")
    fulfillment_choice = input("Choose fulfillment: ").strip()

    if fulfillment_choice not in ("1", "2"):
        show_error("Invalid fulfillment option. Enter 1 or 2.")
        return

    fulfillment = (
        "Store Pickup"
        if fulfillment_choice == "1"
        else "Same-Day Express"
    )

    # Calculate the discounted unit price and total purchase amount.
    remaining_days = get_remaining_days(product["expiration_date"])

    unit_price, percent = calculate_discount(
        product["original_price"],
        remaining_days,
    )

    total = round(unit_price * quantity, 2)

    # Display the request details before submission.
    print(
        f"\nRequest summary: {format_quantity(quantity, unit)} of "
        f"{product['name']} x PHP {unit_price:.2f} = "
        f"PHP {total:.2f} ({fulfillment})"
    )

    if input("Submit this request? (y/n): ").strip().lower() != "y":
        show_info("Request cancelled. Nothing was submitted.")
        return

    # Create a pending purchase request.
    # Stock is not deducted at this stage.
    purchase = {
        "purchase_id": next_id(state.purchases, "purchase_id", "R"),
        "customer_id": user["user_id"],
        "store_id": store["store_id"],
        "product_id": product["product_id"],
        "product_name": product["name"],
        "category": product["category"],
        "unit": unit,
        "quantity": quantity,
        "unit_price": unit_price,
        "discount_percent": percent,
        "total_price": total,
        "fulfillment": fulfillment,
        "status": "Pending",
        "created_at": timestamp(),
        "updated_at": timestamp(),
    }

    state.purchases.append(purchase)

    # Save the purchase request and record the customer's activity.
    save_state(state)

    log_activity(
        state,
        user,
        "REQUEST_PURCHASE",
        f"Requested {format_quantity(quantity, unit)} of "
        f"{product['name']} ({purchase['purchase_id']})",
    )

    show_success(
        f"Request {purchase['purchase_id']} was sent to {store['store_name']}. "
        "Stock is not reserved until the store confirms, so the request may still be "
        "rejected. Your receipt will be issued after confirmation."
    )
