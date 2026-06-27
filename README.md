# TeleSupport Hub

A cloud-ready **telecom customer support portal** built with Flask. Customers
raise and track tickets, agents work their assigned queue, and administrators
manage the whole operation — assignment, analytics and user accounts.

The same codebase runs on **SQLite** locally and **PostgreSQL (AWS RDS)** in
production by changing a single environment variable.

---

## Features

**Three roles, one portal**

- **Customer** — register, submit tickets (category + priority), track status, and message their agent.
- **Agent** — work a personal queue with status/category/priority filters and search, update tickets, post replies and internal notes.
- **Admin** — analytics dashboard, full ticket CRUD, one-click assignment, and agent/customer management (create, activate/deactivate).

**Ticketing**

- Auto-generated references (`TKT-2026-001`), sequential per year.
- Categories (Billing, Network, Technical, General), four priorities, four statuses.
- Per-ticket conversation thread with customer-visible replies and agent-only internal notes.
- `resolved_at` timestamping when a ticket is resolved or closed.

**Platform**

- Server-rendered Jinja2 UI with a clean, responsive design (mobile sidebar, keyboard focus, reduced-motion support).
- Session auth via **Flask-Login** for the web app, plus a **JWT API** (`/api/*`) for programmatic clients.
- CSRF protection on every form (Flask-WTF); CORS scoped to the API.
- Blueprint structure, application factory, and friendly 400/401/403/404/500 pages.

---

## Quick start (local, SQLite)

Requires **Python 3.11+**.

```bash
# 1. Create and activate a virtual environment
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate

# 2. Install dependencies
pip install -r requirements.txt

# 3. Configure environment
cp .env.example .env
#    then edit .env and set SECRET_KEY (and JWT_SECRET_KEY)
#    generate one with:  python -c "import secrets; print(secrets.token_hex(32))"

# 4. Create tables and load demo data
python seed.py

# 5. Run it
python app.py
```

Open **http://localhost:5000**.

### Demo accounts (created by `seed.py`)

| Role     | Email                     | Password       |
|----------|---------------------------|----------------|
| Admin    | admin@telesupport.com     | `Admin@123`    |
| Agent    | priya@telesupport.com     | `Agent@123`    |
| Agent    | marcus@telesupport.com    | `Agent@123`    |
| Customer | jordan@example.com        | `Customer@123` |

(Five customers are seeded; all use `Customer@123`.)

---

## Project structure

```
telesupport-hub/
├── app.py                # Application factory, error handlers, CLI, template helpers
├── config.py             # Env-driven configuration (Dev/Prod)
├── extensions.py         # Shared extension instances (db, login, jwt, csrf, cors, migrate)
├── seed.py               # Create tables + load demo data
├── requirements.txt
├── Procfile              # gunicorn entry point for deployment
├── .env.example
├── models/
│   ├── user.py           # User (roles, password hashing, Flask-Login)
│   ├── ticket.py         # Ticket (+ reference generation, status logic)
│   └── comment.py        # Conversation / notes
├── routes/
│   ├── auth.py           # login / register / logout
│   ├── tickets.py        # customer portal
│   ├── agent.py          # agent queue
│   ├── admin.py          # admin dashboard, CRUD, users
│   └── api.py            # JWT JSON API
├── templates/            # Jinja2 (base, shell, auth, customer/, agent/, admin/, errors/)
└── static/               # css/style.css, js/main.js
```

---

## JSON API (JWT)

The browser portal uses sessions; the API uses bearer tokens.

```bash
# Get a token
curl -X POST http://localhost:5000/api/auth/login \
  -H "Content-Type: application/json" \
  -d '{"email":"admin@telesupport.com","password":"Admin@123"}'

# Use it
curl http://localhost:5000/api/tickets \
  -H "Authorization: Bearer <access_token>"
```

| Method | Endpoint                | Access            |
|--------|-------------------------|-------------------|
| POST   | `/api/auth/login`       | public            |
| GET    | `/api/me`               | any authenticated |
| GET    | `/api/tickets`          | role-scoped       |
| GET    | `/api/tickets/<ref>`    | role-scoped       |
| GET    | `/api/stats`            | admin only        |

---

## Switching to PostgreSQL / AWS RDS

The app reads `DATABASE_URL`. Point it at your RDS instance — no code changes:

```bash
export DATABASE_URL="postgresql://user:password@your-db.rds.amazonaws.com:5432/telesupport"
```

`psycopg2-binary` is already in `requirements.txt`.

### Database migrations (Flask-Migrate)

`seed.py` and first run use `create_all()` for convenience. For schema changes
over time, use migrations instead:

```bash
flask db init        # once
flask db migrate -m "initial schema"
flask db upgrade
```

(`flask init-db` is also available to create tables without seeding.)

---

## Deploying to AWS EC2 (outline)

1. **Provision** an EC2 instance (Ubuntu) and an RDS PostgreSQL instance; allow the EC2 security group to reach RDS on 5432.
2. **Install** Python 3.11+, clone the project, create a venv, `pip install -r requirements.txt`.
3. **Configure** environment variables (`SECRET_KEY`, `JWT_SECRET_KEY`, `FLASK_ENV=production`, `DATABASE_URL` → RDS).
4. **Initialise** the schema: `flask db upgrade` (or `flask init-db`).
5. **Run** behind gunicorn (the `Procfile` is ready):
   ```bash
   gunicorn app:app --bind 0.0.0.0:8000 --workers 3
   ```
6. **Front** it with nginx as a reverse proxy on ports 80/443 (TLS via Let's Encrypt). In production, `SESSION_COOKIE_SECURE` switches on automatically so cookies are HTTPS-only.
7. Keep gunicorn alive with a systemd service (recommended).

---

## A note on authentication design

The spec calls for both session management and JWT. Because the interface is
**server-rendered**, the web app uses **Flask-Login sessions** — the natural,
secure fit for rendered pages (no tokens sitting in JavaScript). The **JWT
layer** lives alongside it under `/api/*` for programmatic or mobile clients.
Each mechanism is used where it's strongest rather than forcing one to do both
jobs.
