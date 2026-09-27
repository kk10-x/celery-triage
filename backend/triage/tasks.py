"""Celery tasks.

Includes a handful of intentionally-flaky demo tasks used to populate the
dashboard with realistic, recurring failures (see the `seed_demo_failures`
management command) — a reviewer can see grouped clusters without wiring up
their own Celery app first.
"""

import time

from celery import shared_task
from django.conf import settings
from django.utils import timezone


class TaskNotRegistered(Exception):
    """Raised when a failed task's originating task name is no longer
    registered with this Celery app (e.g. the task was renamed or removed
    after the failure was recorded)."""


def dispatch_for_replay(task_name: str, args: list, kwargs: dict):
    """Re-enqueues a task by name via the shared Celery app's task registry.

    Deliberately not `app.send_task(name, ...)` — that call always goes
    through the broker and ignores `task_always_eager`, which breaks local/
    dev/test runs that rely on eager mode. Looking the task up in the
    registry and calling `.apply_async()` on it honors eager mode like any
    other in-process task call.
    """
    from config.celery import app as celery_app

    task = celery_app.tasks.get(task_name)
    if task is None:
        raise TaskNotRegistered(f"'{task_name}' is not registered with this Celery app.")
    return task.apply_async(args=args, kwargs=kwargs)


# --- Demo tasks (fail in a handful of realistic, recurring ways) ------------

class PaymentGatewayTimeout(Exception):
    pass


class WebhookDeliveryError(ConnectionError):
    pass


@shared_task(name="triage.demo.charge_customer")
def charge_customer(customer_id: int, amount_cents: int):
    if amount_cents > 50_000:
        raise PaymentGatewayTimeout(f"gateway timed out authorizing {amount_cents} cents for customer {customer_id}")
    return {"customer_id": customer_id, "charged_cents": amount_cents}


@shared_task(name="triage.demo.send_webhook")
def send_webhook(url: str, payload: dict):
    if "internal" in url:
        raise WebhookDeliveryError(f"connection refused delivering webhook to {url}")
    return {"url": url, "delivered": True}


@shared_task(name="triage.demo.generate_report")
def generate_report(report_config: dict):
    if "region" not in report_config:
        raise KeyError("region")
    return {"report": "generated", "region": report_config["region"]}


@shared_task(name="triage.demo.sync_inventory")
def sync_inventory(sku: str, warehouse_id: int):
    if warehouse_id == 0:
        raise ValueError(f"warehouse_id 0 is not a valid warehouse for sku {sku}")
    return {"sku": sku, "warehouse_id": warehouse_id, "synced": True}


# --- Replay ------------------------------------------------------------------

@shared_task(name="triage.replay_fingerprint")
def replay_fingerprint_task(fingerprint_id: str, rate_per_sec: int | None = None):
    """Re-enqueues every pending failed task under a fingerprint, throttled to
    `rate_per_sec` per second so a bad replay batch can't hammer downstream
    systems the same way the original failure spike might have.
    """
    from .models import FailedTask, FailureFingerprint

    rate_per_sec = rate_per_sec or settings.TRIAGE_REPLAY_RATE_PER_SEC
    delay_between = (1.0 / rate_per_sec) if rate_per_sec > 0 else 0

    fingerprint = FailureFingerprint.objects.get(id=fingerprint_id)
    # The view marks tasks REPLAY_QUEUED (not REPLAY_PENDING) right before
    # dispatching this task, precisely so this query picks up "the batch the
    # view just queued" rather than every still-pending failure, including
    # ones that arrived after the replay was requested.
    queued = list(fingerprint.tasks.filter(replay_status=FailedTask.REPLAY_QUEUED))

    replayed_ids = []
    for index, failed_task in enumerate(queued):
        try:
            async_result = dispatch_for_replay(failed_task.task_name, failed_task.args, failed_task.kwargs)
        except TaskNotRegistered:
            # Don't leave it stuck in "queued" with no way to retry later.
            failed_task.replay_status = FailedTask.REPLAY_PENDING
            failed_task.save(update_fields=["replay_status"])
            continue
        failed_task.replay_status = FailedTask.REPLAY_REPLAYED
        failed_task.replayed_at = timezone.now()
        failed_task.replay_task_id = async_result.id
        failed_task.save(update_fields=["replay_status", "replayed_at", "replay_task_id"])
        replayed_ids.append(failed_task.id)
        if delay_between and index < len(queued) - 1:
            time.sleep(delay_between)

    return replayed_ids
