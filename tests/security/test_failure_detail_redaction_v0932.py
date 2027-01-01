"""Sensitive diagnostics must be redacted before appearing in Qt dialogs."""
from rundows.operations.feedback import safe_failure_detail


def test_failure_detail_redacts_credentials_and_bearer_tokens():
    message = "Authorization: Bearer abc123\npassword=private123 api_key=mykey token:secret42"
    shown = safe_failure_detail(message)
    assert "abc123" not in shown
    assert "private123" not in shown
    assert "mykey" not in shown
    assert "secret42" not in shown
    assert "[REDACTED]" in shown
    assert "\n" not in shown


def test_failure_detail_still_limits_long_text():
    shown = safe_failure_detail("X" * 1000, limit=80)
    assert len(shown) == 80


def test_failure_detail_keeps_meaningful_error_codes():
    assert "1603" in safe_failure_detail("Winget exited with code 1603")
