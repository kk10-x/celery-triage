import pytest

from triage.models import FailedTask, FailureFingerprint
from triage.tasks import charge_customer, generate_report

pytestmark = pytest.mark.django_db


def test_task_failure_creates_fingerprint_and_failed_task():
    assert FailureFingerprint.objects.count() == 0

    charge_customer.apply(args=[1, 90_000], throw=False)

    assert FailureFingerprint.objects.count() == 1
    fingerprint = FailureFingerprint.objects.first()
    assert fingerprint.task_name == "triage.demo.charge_customer"
    assert fingerprint.exception_type == "PaymentGatewayTimeout"
    assert fingerprint.occurrence_count == 1
    assert FailedTask.objects.filter(fingerprint=fingerprint).count() == 1


def test_repeated_failures_with_varying_values_group_under_one_fingerprint():
    charge_customer.apply(args=[1, 60_000], throw=False)
    charge_customer.apply(args=[2, 999_999], throw=False)
    charge_customer.apply(args=[3, 51_000], throw=False)

    assert FailureFingerprint.objects.count() == 1
    fingerprint = FailureFingerprint.objects.first()
    assert fingerprint.occurrence_count == 3
    assert FailedTask.objects.filter(fingerprint=fingerprint).count() == 3


def test_different_failure_types_create_separate_fingerprints():
    charge_customer.apply(args=[1, 90_000], throw=False)
    generate_report.apply(args=[{"format": "pdf"}], throw=False)

    assert FailureFingerprint.objects.count() == 2


def test_successful_task_creates_no_failure_records():
    charge_customer.apply(args=[1, 1_000], throw=False)
    assert FailureFingerprint.objects.count() == 0
    assert FailedTask.objects.count() == 0
