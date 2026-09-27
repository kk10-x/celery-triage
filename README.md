# celery-triage

[![demo](https://img.shields.io/badge/demo-live-brightgreen)](https://bella.taile86535.ts.net:10000/celery-triage/)

Groups failed Celery tasks by root cause instead of by timestamp, so a backend team can see "one payment gateway timeout, 13 occurrences" instead of scrolling 13 identical-looking log lines. Django admin and Flower show you *that* a task failed; this shows you *which failures are actually the same bug*.

![Dashboard](assets/dashboard.png)

## Why this exists

[Flower](https://github.com/mher/flower), [Leek](https://github.com/kodless/leek) and [Clearly](https://github.com/rsalmei/clearly) all monitor Celery in real time, but none of them group failures by root cause or let you replay a whole cluster at once — you triage one task at a time. This adds a fingerprinting layer on top: a hash of the exception type and the normalized call chain (file:function per frame, with line numbers, memory addresses and literal values stripped out), so three failures with different args/timestamps/line numbers still land in the same bucket if they're the same bug.

## Tech Stack

- **Backend:** Django + Django REST Framework, Celery, PostgreSQL (SQLite for local dev)
- **Frontend:** React + TypeScript + Vite, Tailwind CSS v4
- **Infra:** Docker Compose (Postgres + Redis + Django + Celery worker + Vite)

## Architecture

```
Celery task raises  ─▶  task_failure signal  ─▶  fingerprint(task, exception, traceback)
                                                          │
                                                          ▼
                                          FailureFingerprint (grouped) ─┬─▶ FailedTask (instance)
                                                          │             ├─▶ FailedTask (instance)
                                                          │             └─▶ FailedTask (instance)
                                                          ▼
                                    DRF API  ◀── React dashboard (poll every 5s)
                                        │
                                        ▼
                      replay one task, or replay a whole cluster
                      (rate-limited, runs as its own Celery task)
```

- **Fingerprinting** (`backend/triage/fingerprint.py`) hashes `task_name + exception_type + normalized_frames + normalized_message`. Frame normalization keeps `file:function` per stack frame but drops line numbers and paths; message normalization strips hex addresses, quoted values and bare numbers. That's what lets `PaymentGatewayTimeout` on customer 1 for $900 and customer 2 for $950 collapse into one fingerprint instead of two.
- **Capture** happens via Celery's `task_failure` signal (`backend/triage/signals.py`) — no changes needed to the tasks themselves, so this drops into an existing Celery app without touching task code.
- **Replay** is itself a Celery task (`replay_fingerprint_task`), not a blocking view — replaying a cluster of 50 failures at 5/sec doesn't tie up the request or hammer whatever downstream system was struggling in the first place. It looks the task up in the shared Celery app's task registry and calls `.apply_async()` on it directly, rather than `app.send_task()` by name, which (non-obviously) ignores `task_always_eager` and always requires a live broker.
- **Why Django, specifically:** this is meant to sit inside an existing Django + Celery codebase (the most common pairing for Celery in the wild), registering signal handlers and admin actions the same way any other Django app would, rather than being a separate standalone service to wire up.
- Django defaults to SQLite and `CELERY_TASK_ALWAYS_EAGER=True`, so the whole thing — including the demo failure generator — runs with zero external services for local dev. `docker-compose.yml` flips both off in favor of real Postgres + Redis + a separate worker process, which is how replay-as-a-background-task is actually meant to run.

## Key Features

- Groups failures by root cause via traceback + exception fingerprinting, not by timestamp or task name alone
- One-click replay of an entire failure cluster, rate-limited and run as a background Celery task
- Per-task replay and full traceback inspection inline in the dashboard
- Open / Resolved / Ignored triage workflow, filterable in the UI
- Django admin integration with a "Retry selected failed tasks" bulk action
- Demo data generator (`seed_demo_failures`) that fails in a handful of realistic, recurring ways so the dashboard is populated without wiring up your own Celery app first

## Demo

![Replay flow](assets/replay-demo.gif)

Replaying a cluster whose root cause hasn't been fixed yet creates *new* failure records under the same fingerprint — this is intentional. It's the fastest way to tell "fixed" from "still broken" from inside the dashboard.

## Setup

Requires Python 3.11+ and Node 20+.

```bash
# Backend
cd backend
python -m venv venv
venv\Scripts\activate        # or `source venv/bin/activate` on macOS/Linux
pip install -r requirements.txt
python manage.py migrate
python manage.py seed_demo_failures   # populate a few realistic fingerprint clusters
python manage.py runserver

# Frontend (separate terminal)
cd frontend
npm install
npm run dev
```

Open http://localhost:5173. No Postgres or Redis needed for this — Celery runs tasks synchronously in-process (`CELERY_TASK_ALWAYS_EAGER=True`) and Django defaults to SQLite.

To run it closer to production (real broker, separate worker process, Postgres), with the frontend and backend still as separate dev servers:

```bash
docker-compose up --build
```

Run the backend tests with:

```bash
cd backend
pytest
```

### Deploying as a single service

`docker-compose.deploy.yml` builds one image (`Dockerfile`, repo root) that bundles the built React app into Django itself via WhiteNoise — one process, one port, API and frontend same-origin. This is the shape a reverse proxy expects: one backend port per project.

```bash
cp .env.example .env   # set DJANGO_SECRET_KEY and POSTGRES_PASSWORD
docker compose -f docker-compose.deploy.yml up -d --build
```

Serves on `127.0.0.1:8180` by default — put your own reverse proxy in front of it. This is exactly how the [live demo](https://bella.taile86535.ts.net:10000/celery-triage/) runs, path-routed through [bella-ingress](https://github.com/kk10-x/bella-ingress).

## Why I built this

I already had a fingerprint-grouped triage tool for RabbitMQ dead-letter queues ([dlq-pilot](https://github.com/kk10-x/dlq-pilot)); this is the same idea applied to Celery, which is the queue most Django backends actually run in production. I wanted a project that used Django directly rather than FastAPI, and this gave me a real reason to.
