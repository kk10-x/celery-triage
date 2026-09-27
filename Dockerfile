# Multi-stage: build the SPA, then serve it from the Django app so the whole
# tool ships as one image on one port (matches how bella-ingress fronts
# tagsmith/dub-qc/polyscribe — one backend port per project).
FROM node:20-slim AS frontend
WORKDIR /fe
COPY frontend/package*.json ./
RUN npm ci
COPY frontend/ ./
RUN npm run build

FROM python:3.12-slim AS runtime
WORKDIR /app

RUN apt-get update && apt-get install -y --no-install-recommends gcc libpq-dev && rm -rf /var/lib/apt/lists/*

COPY backend/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY backend/ .
# Serve the built SPA from the backend's static dir (see settings.FRONTEND_DIST).
COPY --from=frontend /fe/dist ./frontend_dist

EXPOSE 8000
CMD ["sh", "-c", "python manage.py migrate --noinput && gunicorn config.wsgi:application --bind 0.0.0.0:8000 --workers 3"]
