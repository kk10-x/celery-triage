from triage.fingerprint import compute_fingerprint, normalize_frames, normalize_message

TB_A = '''Traceback (most recent call last):
  File "/app/triage/tasks.py", line 42, in charge_customer
    raise PaymentGatewayTimeout(f"gateway timed out for {amount}")
PaymentGatewayTimeout: gateway timed out for 75000
'''

TB_A_DIFFERENT_LINE_AND_AMOUNT = '''Traceback (most recent call last):
  File "/app/triage/tasks.py", line 99, in charge_customer
    raise PaymentGatewayTimeout(f"gateway timed out for {amount}")
PaymentGatewayTimeout: gateway timed out for 120000
'''

TB_B = '''Traceback (most recent call last):
  File "/app/triage/tasks.py", line 10, in send_webhook
    raise WebhookDeliveryError("connection refused")
WebhookDeliveryError: connection refused
'''


def test_same_root_cause_produces_same_fingerprint_despite_line_and_value_drift():
    fp1 = compute_fingerprint("charge_customer", "PaymentGatewayTimeout", "gateway timed out for 75000", TB_A)
    fp2 = compute_fingerprint(
        "charge_customer", "PaymentGatewayTimeout", "gateway timed out for 120000", TB_A_DIFFERENT_LINE_AND_AMOUNT
    )
    assert fp1 == fp2


def test_different_root_cause_produces_different_fingerprint():
    fp1 = compute_fingerprint("charge_customer", "PaymentGatewayTimeout", "gateway timed out for 75000", TB_A)
    fp2 = compute_fingerprint("send_webhook", "WebhookDeliveryError", "connection refused", TB_B)
    assert fp1 != fp2


def test_normalize_frames_strips_line_numbers_and_paths():
    normalized = normalize_frames(TB_A)
    assert "line 42" not in normalized
    assert "/app/" not in normalized
    assert "tasks.py:charge_customer" in normalized


def test_normalize_message_strips_numbers_and_quoted_values():
    assert normalize_message("timed out for 75000") == "timed out for <num>"
    assert normalize_message("missing key 'region'") == "missing key <str>"


def test_fingerprint_is_deterministic_and_fixed_length():
    fp1 = compute_fingerprint("t", "E", "m", "tb")
    fp2 = compute_fingerprint("t", "E", "m", "tb")
    assert fp1 == fp2
    assert len(fp1) == 16
