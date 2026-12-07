#!/usr/bin/env sh
# macOS / Linux launcher
set -e
cd "$(dirname "$0")"
[ -x .venv/bin/python ] || python3 -m venv .venv
.venv/bin/python -m pip install -q -r backend/requirements.txt
.venv/bin/python backend/manage.py migrate -v0
.venv/bin/python backend/manage.py setup_civiclink
[ -f frontend/dist/index.html ] || (cd frontend && npm ci --no-audit --no-fund && npm run build)
echo "CivicLink: http://127.0.0.1:8000"
exec .venv/bin/python backend/manage.py runserver 127.0.0.1:8000
