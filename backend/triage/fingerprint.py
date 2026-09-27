"""Groups Celery failures that share a root cause under one stable id.

A fingerprint is derived from the task name, exception type, and the call
chain in the traceback (file:function per frame) — deliberately excluding
line numbers, memory addresses and literal values, which vary between
otherwise-identical failures and would otherwise split one root cause into
many one-off entries.
"""

import hashlib
import re

_FRAME_RE = re.compile(r'File "(?:.*[/\\])?([^/\\]+)", line \d+, in (\S+)')
_HEX_RE = re.compile(r"0x[0-9a-fA-F]+")
_QUOTED_RE = re.compile(r"'[^']*'|\"[^\"]*\"")
_NUM_RE = re.compile(r"\b\d+\b")

FINGERPRINT_LENGTH = 16


def normalize_frames(traceback_text: str) -> str:
    frames = [f"{filename}:{func}" for filename, func in _FRAME_RE.findall(traceback_text or "")]
    return "|".join(frames)


def normalize_message(message: str) -> str:
    message = _HEX_RE.sub("<hex>", message or "")
    message = _QUOTED_RE.sub("<str>", message)
    message = _NUM_RE.sub("<num>", message)
    return message


def compute_fingerprint(task_name: str, exception_type: str, exception_message: str, traceback_text: str) -> str:
    signature = "::".join(
        [
            task_name or "unknown",
            exception_type or "Unknown",
            normalize_frames(traceback_text),
            normalize_message(exception_message),
        ]
    )
    return hashlib.sha256(signature.encode("utf-8")).hexdigest()[:FINGERPRINT_LENGTH]
