
"""
Manage account phone numbers and verification documents.

Customers can update their phone number and upload their National ID.
Store Owners can upload the documents required for store approval.
Updated documents may require another Admin review.
"""

import os
import re
from datetime import datetime
from typing import Optional

from services.changelog import log_activity
from core.config import STORE_REQUIRED_DOCUMENTS
from services.documents import upload_document, verification_upload_status
from core.helpers import get_owner_store, timestamp
from core.models import AppState, Record
from services.storage import save_state
from core.ui import show_error, show_header, show_info, show_success
from services.validation import prompt_phone


# ============================================================ PHONE NUMBER ============================================================
# Allow users to update their registered mobile number separately
# from their verification documents.


def update_phone(user: Record, state: AppState) -> None:
    """Prompt the user to update their registered phone number."""

    show_header("UPDATE PHONE NUMBER")
    print(f"Current phone number: {user.get('phone', 'not set')}\n")

    phone = prompt_phone()
    if not phone:
        show_info("Phone number was not changed.")
        return

    # Save the new number and record the account activity.
    user["phone"] = phone
    save_state(state)
    log_activity(state, user, "UPDATE_PHONE", "Updated the account phone number")
    show_success(f"Phone number updated to {phone}.")


# ============================================================ VERIFICATION DOCUMENTS ============================================================
# Handle required document uploads and display their verification status.


def required_documents(user: Record) -> list:
    """Return the documents required for the user's account role."""

    # Store Owners must submit all business documents.
    if user.get("role") == "Store Owner":
        return STORE_REQUIRED_DOCUMENTS

    # Customers only need to submit their National ID.
    return [("national_id", "National ID")]


def upload_details(user: Record, key: str) -> tuple:
    """Return the upload date and file name for a verification document.

    Older uploads can have their upload date extracted from the saved file name.
    """

    path = user.get("verification_docs", {}).get(key, "")
    saved = user.get("verification_info", {}).get(key, {})
    name = os.path.basename(path)
    uploaded_at = saved.get("uploaded_at", "")

    # Check whether the file name contains a timestamp from an older upload.
    match = re.search(r"(\d{8}_\d{6})_\d{6}_(.+)$", name)
    if match:
        name = match.group(2)

        # Use the timestamp from the file name if no upload date was saved.
        if not uploaded_at:
            try:
                stamp = datetime.strptime(match.group(1), "%Y%m%d_%H%M%S")
                uploaded_at = stamp.strftime("%Y-%m-%d %H:%M:%S")
            except ValueError:
                pass

    return uploaded_at, name


def document_status(user: Record, key: str, store: Optional[Record]) -> str:
    """Determine the current upload and review status of a document."""

    status = verification_upload_status(user.get("verification_docs", {}).get(key))

    # Return the upload status if the document is missing or the user has no store.
    if status != "UPLOADED" or not store:
        return status

    uploaded_at = upload_details(user, key)[0]
    reviewed_at = store.get("reviewed_at", "")

    # A pending store application means the documents are awaiting Admin review.
    if store.get("status") == "Pending":
        return "UPLOADED - waiting for review"

    # Detect documents uploaded after the Admin's previous review.
    if reviewed_at and uploaded_at > reviewed_at:
        return "UPLOADED - changed after the last review"

    if store.get("status") == "Approved":
        return "APPROVED"

    return "UPLOADED - application was rejected"


def show_documents(user: Record, store: Optional[Record]) -> None:
    """Display required documents and their current verification status."""

    show_header("VERIFICATION DOCUMENTS")

    if store:
        print(f"Store application: {store.get('status')}")

        if store.get("status") == "Rejected":
            print(f"Reason: {store.get('rejection_reason', 'No reason provided.')}")

    missing = []

    # Display each required document and check whether its file is available.
    for number, (key, label) in enumerate(required_documents(user), start=1):
        print(f"\n[{number}] {label}")
        print(f"    Status  : {document_status(user, key, store)}")

        if verification_upload_status(user.get("verification_docs", {}).get(key)) != "UPLOADED":
            missing.append(label)
            continue

        uploaded_at, name = upload_details(user, key)
        print(f"    Uploaded: {uploaded_at or 'date not recorded'}")
        print(f"    File    : {name}")

    # Show any documents that the user still needs to submit.
    print("\nMissing requirements: " + (", ".join(missing) if missing else "none"))


def verification_menu(user: Record, state: AppState) -> None:
    """Allow users to upload or replace their required verification documents."""

    documents = required_documents(user)

    # Ensure the document dictionary exists before accessing it.
    user.setdefault("verification_docs", {})

    while True:
        # Retrieve the Store Owner's application status when applicable.
        store = get_owner_store(user, state.stores) if user.get("role") == "Store Owner" else None
        show_documents(user, store)

        selected = input(f"\nDocument to upload or replace [1-{len(documents)}], 0 to go back: ").strip()

        if selected == "0":
            return

        if not selected.isdigit() or not 1 <= int(selected) <= len(documents):
            show_error(f"Invalid choice. Enter a number from 0 to {len(documents)}.")
            continue

        key, label = documents[int(selected) - 1]
        replacing = verification_upload_status(user["verification_docs"].get(key)) == "UPLOADED"

        # An approved store must undergo another review if a document is changed.
        needs_review = bool(store) and store.get("status") == "Approved"

        if needs_review:
            question = (
                "Your store will be Pending until an Admin reviews this document. "
                "You cannot post products and your listings will be hidden. Continue? (y/n): "
            )
        else:
            question = f"Replace your current {label}? (y/n): "

        # Ask for confirmation before replacing an existing document
        # or changing documents for an approved store.
        if (needs_review or replacing) and input(question).strip().lower() != "y":
            show_info("The document was not changed.")
            continue

        path = upload_document(label, user)
        if not path:
            continue

        # Save the uploaded file path and its upload date.
        user["verification_docs"][key] = path
        user.setdefault("verification_info", {})[key] = {"uploaded_at": timestamp()}

        if needs_review and store:
            # Return the store application to Pending until an Admin reviews it.
            store["status"] = "Pending"
            store["resubmitted_at"] = timestamp()
            user["status"] = "Pending"

        save_state(state)

        # Record whether the document was newly uploaded or replaced.
        action = "REPLACE_DOCUMENT" if replacing else "UPLOAD_DOCUMENT"
        verb = "Replaced" if replacing else "Uploaded"
        log_activity(state, user, action, f"{verb} {label}")

        show_success(f"{label} was {verb.lower()}.")

        if needs_review:
            show_info("Your store is now Pending and was sent to the Admin for review.")
