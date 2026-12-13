# PROMPTS.md — Development & Engineering Log

This log documents the incremental engineering process used to build TrustVault cleanly and verify each stage with automated tests.

## Stage 1: Project Initialization & Environment Inspection
- Inspected the workspace directory, Python runtime (`3.13.2`), and local PostgreSQL availability (PostgreSQL was not installed locally, so `psycopg[binary]` and `dj-database-url` were configured for PostgreSQL in production/Render and `DATABASE_URL` / `POSTGRES_*` environments, with a gated `DEBUG`/`TESTING` SQLite fallback for offline local verification).
- Created `.venv`, installed `Django 5.2.20`, `psycopg[binary]`, `dj-database-url`, `python-dotenv`, `whitenoise`, `gunicorn`, and `argon2-cffi`.
- Scaffolded the `trustvault` project and `accounts`, `documents`, `audit` Django apps.

## Stage 2: Core Data Models & Immutability Triggers
- Implemented `accounts.User` (`UUIDField` primary key, unique normalized `email`, server-enforced `role`), `documents.Document` (`BinaryField` storage, `is_private=True` default, SHA-256 checksum), `documents.DocumentShare` (partial `UniqueConstraint` on active `(document, recipient)` pairs), `audit.AuditChainHead` (singleton lock row), and `audit.AuditEvent`.
- **Design decision:** Stored `document_id`, `document_owner_id`, and `document_title` as immutable snapshots on `AuditEvent` rather than cascading/nullable foreign keys so deleting a `Document` never violates the `AuditEvent` immutability triggers and preserves full audit trails for deleted documents.
- Added `audit/migrations/0002_audit_immutability_triggers.py` creating PostgreSQL triggers blocking `UPDATE`, `DELETE`, and `TRUNCATE` (and SQLite fallback triggers blocking `UPDATE` and `DELETE`).

## Stage 3: Authentication, Rate Limiting & Authorization
- Implemented `accounts/services.py`, `accounts/forms.py`, and `accounts/views.py` with Argon2id password hashing, server-side database sessions, `HttpOnly`/`SameSite=Lax` cookies, login rate limiting, and non-writable privilege fields.
- Implemented reusable authorization helpers (`can_view`, `can_download`, `can_manage`, `can_share`) in `documents/permissions.py` querying the live database on every request.
- Implemented strict file upload validation (`documents/validators.py`) checking size, sanitized filenames, allowlisted extensions, declared MIME types, and binary magic bytes/archive structures.

## Stage 4: Sharing, Immediate Revocation & Tamper-Evident Audit Chain
- Implemented atomic `upload_document`, `view_document`, `download_document`, `share_document`, `revoke_share`, and `delete_document` workflows in `documents/services.py`.
- Implemented canonical JSON serialization, HMAC-SHA256 chaining, transaction-level locking (`pg_advisory_xact_lock` + `select_for_update()`), and `verify_audit_chain()` in `audit/services.py`.

## Stage 5: Frontend UI & Security Header Alignment
- Consulted Modern Web Guidance best practices for native `<dialog>` confirmation modals, accessible responsive tables, and form accessibility.
- Built the white & dark navy SaaS templates with Bootstrap 5, external CSP-safe JavaScript (`static/js/app.js`), and custom CSS (`static/css/trustvault.css`).
- **Issue caught & resolved:** `SecurityHeadersMiddleware` globally enforces `X-Frame-Options: DENY` and `frame-ancestors 'none'`, which would block same-origin `<iframe>` PDF previews on `/documents/<uuid>/view/`. Applied `@xframe_options_sameorigin` and a tailored `frame-ancestors 'self'` CSP specifically on `document_stream_view` while keeping `DENY` / `'none'` everywhere else.

## Stage 6: Security Test Suite & Verification
- Authored 20 automated tests across `accounts/tests.py`, `documents/tests.py`, and `audit/tests.py` covering G1–G5, authentication, rate limiting, file upload validation, duplicate share prevention, and security headers.
- **Issue caught & resolved during testing:** `ConcurrentAuditChainTests(TransactionTestCase)` initially failed during teardown `flush` because the database immutability trigger blocked Django's test runner from deleting `audit_auditevent` rows—confirming the trigger works even against raw table flushes. Updated `_post_teardown` in the test class to suspend and restore the triggers around test database cleanup.
- Re-ran `python manage.py test -v 2` and verified all 20 tests pass cleanly.

## Stage 7: Deployment Configuration & Documentation
- Added `render.yaml`, `build.sh`, `README.md`, `THREATS.md`, `PROMPTS.md`, `.env.example`, and `.gitignore`.

