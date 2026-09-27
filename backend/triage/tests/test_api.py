import pytest
from rest_framework.test import APIClient

from triage.models import FailedTask, FailureFingerprint
from triage.tasks import charge_customer

pytestmark = pytest.mark.django_db


@pytest.fixture
def client():
    return APIClient()


def test_list_fingerprints(client):
    charge_customer.apply(args=[1, 90_000], throw=False)

    response = client.get("/api/fingerprints/")
    assert response.status_code == 200
    assert response.data["count"] == 1
    assert response.data["results"][0]["exception_type"] == "PaymentGatewayTimeout"
    assert response.data["results"][0]["occurrence_count"] == 1


def test_retrieve_fingerprint_includes_its_tasks(client):
    charge_customer.apply(args=[1, 90_000], throw=False)
    charge_customer.apply(args=[2, 95_000], throw=False)
    fingerprint = FailureFingerprint.objects.first()

    response = client.get(f"/api/fingerprints/{fingerprint.id}/")
    assert response.status_code == 200
    assert len(response.data["tasks"]) == 2


def test_replay_single_task_marks_it_replayed(client):
    charge_customer.apply(args=[1, 90_000], throw=False)
    failed_task = FailedTask.objects.first()

    response = client.post(f"/api/tasks/{failed_task.id}/replay/")
    assert response.status_code == 200

    failed_task.refresh_from_db()
    assert failed_task.replay_status == FailedTask.REPLAY_REPLAYED
    assert failed_task.replayed_at is not None


def test_replay_fingerprint_queues_all_pending_tasks(client):
    charge_customer.apply(args=[1, 90_000], throw=False)
    charge_customer.apply(args=[2, 95_000], throw=False)
    fingerprint = FailureFingerprint.objects.first()
    original_task_ids = list(
        FailedTask.objects.filter(fingerprint=fingerprint).values_list("id", flat=True)
    )

    response = client.post(f"/api/fingerprints/{fingerprint.id}/replay/", {"rate_per_sec": 100}, format="json")
    assert response.status_code == 200
    assert response.data["queued"] == 2

    # Regression check: the view marks tasks REPLAY_QUEUED before dispatching
    # the background replay task, so this asserts the whole pipeline
    # actually ran end to end (replay task picked them up, called the real
    # task, and flipped them to REPLAYED) rather than just checking they
    # left the PENDING state, which the queued-marking alone would satisfy.
    #
    # Note: charge_customer's failure is deterministic, so replaying it
    # re-triggers the same failure and legitimately creates *new* FailedTask
    # rows under this fingerprint — this only checks the original two.
    original_tasks = FailedTask.objects.filter(id__in=original_task_ids)
    assert original_tasks.count() == 2
    for task in original_tasks:
        assert task.replay_status == FailedTask.REPLAY_REPLAYED
        assert task.replayed_at is not None
        assert task.replay_task_id != ""


def test_replay_skips_tasks_whose_task_name_is_no_longer_registered(client):
    charge_customer.apply(args=[1, 90_000], throw=False)
    fingerprint = FailureFingerprint.objects.first()
    FailedTask.objects.filter(fingerprint=fingerprint).update(task_name="triage.demo.removed_task")

    response = client.post(f"/api/fingerprints/{fingerprint.id}/replay/", {"rate_per_sec": 100}, format="json")
    assert response.status_code == 200

    task = FailedTask.objects.get(fingerprint=fingerprint)
    assert task.replay_status == FailedTask.REPLAY_PENDING


def test_replay_with_no_pending_tasks_returns_400(client):
    charge_customer.apply(args=[1, 90_000], throw=False)
    fingerprint = FailureFingerprint.objects.first()
    FailedTask.objects.update(replay_status=FailedTask.REPLAY_REPLAYED)

    response = client.post(f"/api/fingerprints/{fingerprint.id}/replay/")
    assert response.status_code == 400


@pytest.mark.parametrize(
    "action_name,expected_status",
    [("resolve", FailureFingerprint.STATUS_RESOLVED), ("ignore", FailureFingerprint.STATUS_IGNORED)],
)
def test_status_transitions(client, action_name, expected_status):
    charge_customer.apply(args=[1, 90_000], throw=False)
    fingerprint = FailureFingerprint.objects.first()

    response = client.post(f"/api/fingerprints/{fingerprint.id}/{action_name}/")
    assert response.status_code == 200
    assert response.data["status"] == expected_status

    response = client.post(f"/api/fingerprints/{fingerprint.id}/reopen/")
    assert response.data["status"] == FailureFingerprint.STATUS_OPEN


def test_fingerprint_list_filters_by_status(client):
    charge_customer.apply(args=[1, 90_000], throw=False)
    fingerprint = FailureFingerprint.objects.first()
    client.post(f"/api/fingerprints/{fingerprint.id}/resolve/")

    response = client.get("/api/fingerprints/?status=open")
    assert response.data["count"] == 0

    response = client.get("/api/fingerprints/?status=resolved")
    assert response.data["count"] == 1
