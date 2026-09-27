from django.db import models
from django.utils import timezone


class FailureFingerprint(models.Model):
    STATUS_OPEN = "open"
    STATUS_RESOLVED = "resolved"
    STATUS_IGNORED = "ignored"
    STATUS_CHOICES = [
        (STATUS_OPEN, "Open"),
        (STATUS_RESOLVED, "Resolved"),
        (STATUS_IGNORED, "Ignored"),
    ]

    id = models.CharField(max_length=32, primary_key=True)
    task_name = models.CharField(max_length=255)
    exception_type = models.CharField(max_length=255)
    sample_traceback = models.TextField()
    status = models.CharField(max_length=16, choices=STATUS_CHOICES, default=STATUS_OPEN)
    occurrence_count = models.PositiveIntegerField(default=0)
    first_seen = models.DateTimeField(default=timezone.now)
    last_seen = models.DateTimeField(default=timezone.now)

    class Meta:
        ordering = ["-last_seen"]

    def __str__(self):
        return f"{self.task_name} / {self.exception_type} ({self.id})"

    @property
    def pending_count(self):
        return self.tasks.filter(replay_status=FailedTask.REPLAY_PENDING).count()


class FailedTask(models.Model):
    REPLAY_PENDING = "pending"
    REPLAY_QUEUED = "queued"
    REPLAY_REPLAYED = "replayed"
    REPLAY_CHOICES = [
        (REPLAY_PENDING, "Pending"),
        (REPLAY_QUEUED, "Queued for replay"),
        (REPLAY_REPLAYED, "Replayed"),
    ]

    celery_task_id = models.CharField(max_length=255, db_index=True, blank=True, default="")
    task_name = models.CharField(max_length=255)
    args = models.JSONField(default=list, blank=True)
    kwargs = models.JSONField(default=dict, blank=True)
    exception_type = models.CharField(max_length=255)
    exception_message = models.TextField(blank=True, default="")
    traceback = models.TextField(blank=True, default="")
    fingerprint = models.ForeignKey(FailureFingerprint, related_name="tasks", on_delete=models.CASCADE)
    created_at = models.DateTimeField(default=timezone.now)
    replay_status = models.CharField(max_length=16, choices=REPLAY_CHOICES, default=REPLAY_PENDING)
    replayed_at = models.DateTimeField(null=True, blank=True)
    replay_task_id = models.CharField(max_length=255, blank=True, default="")

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.task_name} [{self.exception_type}] @ {self.created_at:%Y-%m-%d %H:%M}"
