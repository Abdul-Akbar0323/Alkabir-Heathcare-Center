# Verification and limitations

## Executed in the build environment

- Python dependencies installed; Flask application factory and all routes imported successfully.
- Fresh Alembic migration to a disposable SQLite database, then synthetic seed. Repeat seed skipped without deleting records.
- **18 automated tests passed; 2 MySQL-only tests skipped.** The tests cover root/login/logout redirects, all department lists and creation forms, record detail rendering, server-side permission rejection, CSRF rejection, patient creation, overlapping appointments, walk-in billing, idempotent stock posting, expired/insufficient stock rejection, partial payments and overpayment, invalid diagnostic references, released report protection, amendment history, salary uniqueness, exactly-one bill source, private attachments, specimen transitions, financial immutability and pharmacy bill arithmetic.
- Node syntax check for the local JavaScript and Python compile checks completed.
- MySQL dialect DDL export generated from SQLAlchemy metadata. This is compilation, not successful execution against MySQL.

## Not verified here

- No MySQL server or Docker was available. The OS package-manager attempt failed due to system permission restrictions. Actual MySQL migration/seed, concurrent locking tests and backup/restore were **not run**. The two concurrency tests are included and runnable against a disposable alkabir_test database. MySQL is the intended runtime; SQLite test results must not be treated as concurrency evidence.
- A browser QA capability was unavailable in this managed environment. No desktop/mobile screenshots, keyboard interaction checks or browser console checks were performed. All major pages rendered through Flask's test client; CSS includes responsive breakpoints, focus states and reduced-motion rules, but visual behaviour remains to be checked in a browser.
- The proposal's text across all five pages was read. Embedded ER-diagram images were returned as opaque image references and were not visually inspected. Implementation relationships follow the full written entity list and business rules. The included ER diagram is generated from the implemented foreign keys.

## Deliberate scope and remaining limitations

- This is a demonstrable academic application; it has not undergone clinical validation, penetration testing or regulatory assessment.
- Main lists are paginated on the server. Relationship selectors currently load the latest 500 records; linked-history sections show at most 50 entries. Large datasets need searchable paginated selectors and full linked-history pagination. The supplied demo fits within those limits.
- Roles are facility-wide. There is no doctor-to-user linkage or per-assigned-patient access boundary. Diagnostic assignment validates the role, while viewing is department-based.
- Reports contain structured lab results and ultrasound narrative measurements. There is no PACS, imaging viewer, electronic signature or malware scanner. Files are size/signature checked and downloaded privately.
- There is no refund/return workflow, inventory valuation, purchase-order subsystem, accrual accounting or accounting-profit claim. Paid expenses and salaries are cash outflows.
- A posted sale is created atomically from the sales form. The schema has a draft status, but there is no save-and-resume draft-sale interface.
- No separate right activity drawer is implemented; the overview has a recent-activity panel. No decorative charts are included.
- Basic role-aware HTML forms are used instead of a bespoke modal for every entity. Workflow changes are audited; clinical/financial deletes are blocked. Internal privileged raw SQL can bypass service-only cross-record rules and must not be used as an application write path.
- The MySQL image and backup commands are supplied for local execution but were not exercised here. Treat successful MySQL integration and browser QA as the remaining acceptance gates before presenting the project as fully verified.
