# One container serves the website, the API and live notifications.
FROM node:20-slim AS web
WORKDIR /web
COPY frontend/package*.json ./
RUN npm ci --no-audit --no-fund
COPY frontend/ ./
RUN npm run build

FROM python:3.12-slim
WORKDIR /app
COPY backend/requirements.txt backend/
RUN pip install --no-cache-dir -r backend/requirements.txt
COPY backend/ backend/
COPY --from=web /web/dist frontend/dist
WORKDIR /app/backend
ENV DEBUG=False PYTHONUNBUFFERED=1
EXPOSE 8000
# Set SECRET_KEY, ALLOWED_HOSTS, DATABASE_URL and CIVICLINK_DEMO_PASSWORD.
CMD ["sh", "-c", "python manage.py migrate && python manage.py setup_civiclink --output /tmp/credentials && daphne -b 0.0.0.0 -p ${PORT:-8000} civiclink_backend.asgi:application"]
