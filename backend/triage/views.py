from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.response import Response

from .models import FailedTask, FailureFingerprint
from .serializers import (
    FailedTaskSerializer,
    FailureFingerprintDetailSerializer,
    FailureFingerprintSerializer,
)
from .tasks import TaskNotRegistered, dispatch_for_replay, replay_fingerprint_task


class FailureFingerprintViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = FailureFingerprint.objects.all()
    serializer_class = FailureFingerprintSerializer

    def get_queryset(self):
        queryset = super().get_queryset()
        status_filter = self.request.query_params.get("status")
        if status_filter:
            queryset = queryset.filter(status=status_filter)
        return queryset

    def get_serializer_class(self):
        if self.action == "retrieve":
            return FailureFingerprintDetailSerializer
        return super().get_serializer_class()

    @action(detail=True, methods=["post"])
    def replay(self, request, pk=None):
        fingerprint = self.get_object()
        pending_ids = list(
            fingerprint.tasks.filter(replay_status=FailedTask.REPLAY_PENDING).values_list("id", flat=True)
        )
        if not pending_ids:
            return Response({"detail": "No pending failures to replay."}, status=status.HTTP_400_BAD_REQUEST)

        FailedTask.objects.filter(id__in=pending_ids).update(replay_status=FailedTask.REPLAY_QUEUED)
        rate_per_sec = request.data.get("rate_per_sec")
        async_result = replay_fingerprint_task.delay(fingerprint.id, rate_per_sec)
        return Response({"queued": len(pending_ids), "replay_job_id": async_result.id})

    @action(detail=True, methods=["post"])
    def resolve(self, request, pk=None):
        fingerprint = self.get_object()
        fingerprint.status = FailureFingerprint.STATUS_RESOLVED
        fingerprint.save(update_fields=["status"])
        return Response(FailureFingerprintSerializer(fingerprint).data)

    @action(detail=True, methods=["post"])
    def ignore(self, request, pk=None):
        fingerprint = self.get_object()
        fingerprint.status = FailureFingerprint.STATUS_IGNORED
        fingerprint.save(update_fields=["status"])
        return Response(FailureFingerprintSerializer(fingerprint).data)

    @action(detail=True, methods=["post"])
    def reopen(self, request, pk=None):
        fingerprint = self.get_object()
        fingerprint.status = FailureFingerprint.STATUS_OPEN
        fingerprint.save(update_fields=["status"])
        return Response(FailureFingerprintSerializer(fingerprint).data)


class FailedTaskViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = FailedTask.objects.all()
    serializer_class = FailedTaskSerializer

    def get_queryset(self):
        queryset = super().get_queryset()
        fingerprint_id = self.request.query_params.get("fingerprint")
        if fingerprint_id:
            queryset = queryset.filter(fingerprint_id=fingerprint_id)
        return queryset

    @action(detail=True, methods=["post"])
    def replay(self, request, pk=None):
        from django.utils import timezone

        failed_task = self.get_object()
        try:
            async_result = dispatch_for_replay(failed_task.task_name, failed_task.args, failed_task.kwargs)
        except TaskNotRegistered as exc:
            return Response({"detail": str(exc)}, status=status.HTTP_409_CONFLICT)

        failed_task.replay_status = FailedTask.REPLAY_REPLAYED
        failed_task.replayed_at = timezone.now()
        failed_task.replay_task_id = async_result.id
        failed_task.save(update_fields=["replay_status", "replayed_at", "replay_task_id"])
        return Response(FailedTaskSerializer(failed_task).data)
