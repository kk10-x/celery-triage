import traceback as tb_module

from celery.signals import task_failure
from django.db import models as db_models
from django.utils import timezone

from .fingerprint import compute_fingerprint
from .models import FailedTask, FailureFingerprint


@task_failure.connect
def record_task_failure(sender=None, task_id=None, exception=None, args=None, kwargs=None, traceback=None, einfo=None, **_extra):
    task_name = getattr(sender, "name", None) or "unknown"
    exception_type = type(exception).__name__ if exception is not None else "UnknownError"
    exception_message = str(exception) if exception is not None else ""

    if traceback is not None:
        traceback_text = "".join(tb_module.format_tb(traceback))
    elif einfo is not None:
        traceback_text = str(einfo)
    else:
        traceback_text = ""

    fingerprint_id = compute_fingerprint(task_name, exception_type, exception_message, traceback_text)

    fingerprint, _created = FailureFingerprint.objects.get_or_create(
        id=fingerprint_id,
        defaults={
            "task_name": task_name,
            "exception_type": exception_type,
            "sample_traceback": traceback_text,
            "occurrence_count": 0,
        },
    )

    fingerprint.occurrence_count = db_models.F("occurrence_count") + 1
    fingerprint.last_seen = timezone.now()
    fingerprint.save(update_fields=["occurrence_count", "last_seen"])

    FailedTask.objects.create(
        celery_task_id=task_id or "",
        task_name=task_name,
        args=list(args or []),
        kwargs=dict(kwargs or {}),
        exception_type=exception_type,
        exception_message=exception_message,
        traceback=traceback_text,
        fingerprint=fingerprint,
    )
