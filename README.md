# TrustVault — Zero-Trust Document Sharing & Immutable Audit Platform

TrustVault is a full-stack secure document-sharing web application built with **Python Django**, **PostgreSQL**, and **Bootstrap 5**, designed for the **Snovasys Fresher Hiring Challenge 2026**.

## Key Security & Architecture Features

- **Zero Public Document URLs:** Uploaded documents are stored directly in PostgreSQL binary storage (`bytea` via `BinaryField`) with UUID identifiers, `is_private=True` by default, and no public `MEDIA_URL` / `MEDIA_ROOT`.
- **Server-Side Access Control:** Every request evaluates `can_view()`, `can_download()`, `can_manage()`, and `can_share()` directly against the PostgreSQL database inside transactions.
- **Immediate Revocation:** Revoking a share updates `is_active=False` immediately; all subsequent view, inline stream, and download requests using previously working URLs are rejected with HTTP `403`.
- **Tamper-Evident Audit Chain:** Every `LOGIN`, `UPLOAD`, `SHARE`, `REVOKE`, `VIEW`, `DOWNLOAD`, and `DELETE` event generates exactly one immutable record in `audit_auditevent` linked via **HMAC-SHA256** hash chaining over canonical JSON, serialized with PostgreSQL `pg_advisory_xact_lock` + `SELECT ... FOR UPDATE` on `AuditChainHead`, and protected by PostgreSQL triggers preventing `UPDATE`, `DELETE`, and `TRUNCATE`. Audit trails remain intact even after document deletion.
- **Authentication & Hardening:** Argon2id password hashing, server-side DB sessions, `HttpOnly` & `SameSite=Lax` cookies, CSRF enforcement, login rate limiting, magic-byte & extension upload validation, and strict CSP / `X-Content-Type-Options: nosniff` / `X-Frame-Options` headers.

## Project Structure

```text
TrustVault/
├── accounts/          # Custom User model, registration, login rate limiting, profile
├── documents/         # Document & DocumentShare models, permissions, validators, services
├── audit/             # AuditEvent & AuditChainHead models, HMAC chain services, DB triggers
├── trustvault/        # Django settings, root URLs, SecurityHeadersMiddleware, WSGI
├── templates/         # HTML5 + Bootstrap 5 responsive UI templates
├── static/            # CSS3 design system and CSP-safe JS interactions
├── build.sh           # Render build script
├── render.yaml        # Render Blueprint (Web + Managed PostgreSQL)
├── requirements.txt   # Pinned Python dependencies
├── .env.example       # Environment variable template
├── README.md
├── THREATS.md
└── PROMPTS.md
```

## Local Setup

1. **Create and activate a virtual environment:**
   ```bash
   python -m venv .venv
   # Windows PowerShell:
   .\.venv\Scripts\Activate.ps1
   # Linux/macOS:
   source .venv/bin/activate
   ```

2. **Install dependencies:**
   ```bash
   pip install -r requirements.txt
   ```

3. **Configure environment variables:**
   Copy `.env.example` to `.env` and set your PostgreSQL credentials and secrets:
   ```bash
   cp .env.example .env
   ```
   Set `DATABASE_URL` (e.g. `postgresql://trustvault:password@localhost:5432/trustvault_db`) or `POSTGRES_DB`, `POSTGRES_USER`, `POSTGRES_PASSWORD`, `POSTGRES_HOST`, `POSTGRES_PORT`.
   *(When `DJANGO_DEBUG=True` and no PostgreSQL variables are set, Django falls back to local SQLite for quick offline testing; production requires PostgreSQL.)*

4. **Apply database migrations and run tests:**
   ```bash
   python manage.py migrate
   python manage.py collectstatic --noinput
   python manage.py test -v 2
   ```

5. **Run the development server:**
   ```bash
   python manage.py runserver
   ```

## Deploying to Render

1. Push this repository to GitHub.
2. In Render, choose **New Blueprint Instance** and connect your repository containing `render.yaml`.
3. Render automatically provisions the managed PostgreSQL database (`trustvault-db`), generates `DJANGO_SECRET_KEY` and `AUDIT_HMAC_SECRET`, runs `./build.sh` (`collectstatic` + `migrate`), and starts Gunicorn.

