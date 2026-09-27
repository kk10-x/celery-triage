from rest_framework import serializers

from .models import FailedTask, FailureFingerprint


class FailedTaskSerializer(serializers.ModelSerializer):
    class Meta:
        model = FailedTask
        fields = [
            "id",
            "celery_task_id",
            "task_name",
            "args",
            "kwargs",
            "exception_type",
            "exception_message",
            "traceback",
            "created_at",
            "replay_status",
            "replayed_at",
            "replay_task_id",
        ]


class FailureFingerprintSerializer(serializers.ModelSerializer):
    pending_count = serializers.IntegerField(read_only=True)

    class Meta:
        model = FailureFingerprint
        fields = [
            "id",
            "task_name",
            "exception_type",
            "sample_traceback",
            "status",
            "occurrence_count",
            "pending_count",
            "first_seen",
            "last_seen",
        ]


class FailureFingerprintDetailSerializer(FailureFingerprintSerializer):
    tasks = FailedTaskSerializer(many=True, read_only=True)

    class Meta(FailureFingerprintSerializer.Meta):
        fields = FailureFingerprintSerializer.Meta.fields + ["tasks"]
