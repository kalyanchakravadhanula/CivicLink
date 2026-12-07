# CivicLink - Civic Complaint and Governance Platform

Citizens report civic problems. Department staff fix them. Government authorities
watch their own area and issue directives. All people, districts and offices in
the demo data are fictional.

## Run it (Windows)

1. Install Python 3.10 or newer (tick "Add Python to PATH").
2. Unzip the project and double-click `run_app.bat`.
3. Open http://127.0.0.1:8000

The first run needs internet to install packages. macOS / Linux: `sh run_app.sh`.

The ZIP already contains the built website in `frontend/dist`, so Node.js is not
needed to run it. If you change anything in `frontend/src`, install Node.js 18+,
delete `frontend/dist` and run the launcher again.

## Accounts

* Government accounts are created automatically by `setup_civiclink` (144 of them).
* Usernames and passwords: `demo_credentials/demo_credentials.txt` (and `.csv`).
* Demo account password: Set locally using the CIVICLINK_DEMO_PASSWORD environment variable before running the setup command.
* Citizens are not pre-built. Register them on the website.
* Only the Technical Administrator can create or change government accounts.

## Where your data is stored

SQLite, outside the project folder, so replacing the folder keeps your data:

* Windows: `%LOCALAPPDATA%\CivicLink\civiclink_v2.sqlite3`
* macOS / Linux: `~/.local/share/CivicLink/civiclink_v2.sqlite3`

Uploaded photos are inside the project at `backend/media/`. Copy that folder when
you move the project. Data from the earlier version of CivicLink is left where it
was and is not imported.

## Technology

| Layer | Used |
| :--- | :--- |
| Frontend | React 18, Vite, React Router, Recharts, Leaflet + OpenStreetMap, custom CSS |
| Backend | Python, Django 5, Django REST Framework, JWT (SimpleJWT) |
| Live updates | Django Channels WebSocket for notifications, plus timed refresh on dashboards |
| Database | SQLite locally; PostgreSQL by setting `DATABASE_URL` |
| ML | scikit-learn (TF-IDF, logistic regression); no paid API |

Maps need internet (OpenStreetMap tiles).

## Folder guide

    backend/
      accounts/       users, roles, permissions, scoping, account setup
      locations/      districts, constituencies, areas
      departments/    the 7 civic departments
      complaints/     complaint workflow, routing, evidence
      sla/            deadlines and overdue escalation
      aiengine/       priority and department suggestion, duplicate check
      analytics/      dashboard figures and CSV export
      feedback/ voting/ notifications/ moderation/ chatbot/ realtime/
    frontend/src/     pages (one folder per role), components, services
    docs/             demo guide, viva notes, API, test results

## Development

    cd backend && python manage.py runserver      # API on :8000
    cd frontend && npm install && npm run dev     # live frontend on :5173
    cd backend && python manage.py test           # automated tests

Useful commands (run inside `backend/`):

| Command | What it does |
| :--- | :--- |
| `python manage.py setup_civiclink` | Creates missing government accounts; safe to repeat |
| `python manage.py setup_civiclink --reset-passwords` | Puts demo passwords back |
| `python manage.py make_overdue CLK-XXXXXXXX` | Moves a deadline into the past to demonstrate escalation |
| `python manage.py evaluate_ai` | Scores the suggestions on 20 unseen sentences |

## Deployment (not yet tried on a real host)

The `Dockerfile` builds one container with the website, API and WebSocket. Set
`SECRET_KEY`, `ALLOWED_HOSTS`, `DATABASE_URL` and `CIVICLINK_DEMO_PASSWORD`
(your own strong password; the default one is refused when `DEBUG=False`). Use
HTTPS and set `SECURE_SSL_REDIRECT=True`. Uploaded photos need a persistent
volume at `/app/backend/media`.

Before real use also needed: Redis for the WebSocket layer when running more than
one process, a scheduled job for overdue checks, and backups.
#