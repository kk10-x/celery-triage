from django.contrib import admin
from django.utils import timezone

from .models import FailedTask, FailureFingerprint
from .tasks import TaskNotRegistered, dispatch_for_replay


@admin.action(description="Retry selected failed tasks")
def retry_selected_tasks(modeladmin, request, queryset):
    retried = 0
    skipped = 0
    for failed_task in queryset:
        try:
            async_result = dispatch_for_replay(failed_task.task_name, failed_task.args, failed_task.kwargs)
        except TaskNotRegistered:
            skipped += 1
            continue
        failed_task.replay_status = FailedTask.REPLAY_REPLAYED
        failed_task.replayed_at = timezone.now()
        failed_task.replay_task_id = async_result.id
        failed_task.save(update_fields=["replay_status", "replayed_at", "replay_task_id"])
        retried += 1

    message = f"Retried {retried} task(s)."
    if skipped:
        message += f" Skipped {skipped} whose task is no longer registered."
    modeladmin.message_user(request, message)


@admin.register(FailedTask)
class FailedTaskAdmin(admin.ModelAdmin):
    list_display = ["task_name", "exception_type", "fingerprint", "replay_status", "created_at"]
    list_filter = ["replay_status", "task_name", "exception_type"]
    search_fields = ["task_name", "exception_type", "celery_task_id"]
    actions = [retry_selected_tasks]


@admin.register(FailureFingerprint)
class FailureFingerprintAdmin(admin.ModelAdmin):
    list_display = ["id", "task_name", "exception_type", "status", "occurrence_count", "last_seen"]
    list_filter = ["status", "task_name"]
    search_fields = ["id", "task_name", "exception_type"]
