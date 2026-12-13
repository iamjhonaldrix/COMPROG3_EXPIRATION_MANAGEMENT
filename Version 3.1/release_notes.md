# ZeroWaste Changelog

## Version 3.2 - December 14, 2026

### Added
- Confirm Password at registration and when replacing a default password.
- Category-based product IDs (FP, DA, MT, FZ, PK, CN, DN, OT). Existing `P0001` IDs are kept.
- Monthly and yearly purchase reports. Store Owners see their own store; Admins and the Super Admin see all stores.
- Separate "Update phone number" and "Verification documents" menu options.
- Document status, upload date, file name and missing requirements.

### Changed
- The program opens at the login screen and offers account creation.
- An approved store that uploads or replaces a required document returns to Pending until an Admin reviews it.
- Default `admin` and `superadmin` passwords must be changed at first login.
- Mobile numbers must start with `09`, `639` or `+639`.
- Clearer headers, menus and spacing. Admin logout no longer says the application is exiting.
- Records and uploaded documents are stored in the `data` folder.

### Fixed
- An unreadable data file now stops the program instead of being replaced with default records.
- Saving writes a temporary file first, to avoid half-written data files.
- Very large expiration values no longer crash the program (limit: 3650 days).
- Quantities and prices that round to zero are rejected.

## Version 3.1 - November 2, 2026

### Added
- Modular architecture: `core`, `features`, `services` and `main.py`.
- System dashboard and Admin account management for the Super Admin.
- Activity changelog.
- Product editing for Store Owners and product removal for Admins.
- Product units, with decimal quantities for weight and volume units. Prices are per unit.
- Store application resubmission.
- Product search by area, name and category.
- Store Pickup and Same-Day Express options.

### Improved
- "Verification Details" renamed to "Account Verification".
- Phone number validation with retry prompts and one saved format.
- Automatic login after registration.
- Stock checking during purchase confirmation.
- Required documents are checked before store approval.
- Clearer system messages.

### Security and data handling
- Password hashing with PBKDF2-SHA256; plain-text passwords are upgraded at login.
- Deactivated accounts cannot log in.
- Backups of corrupted JSON files.
- Default unit for older product records.

## Notes
- Stock is not reserved by a purchase request. It is deducted when the Store Owner confirms.
- Same-Day Express is arranged with the Store Owner. There is no delivery tracking.
