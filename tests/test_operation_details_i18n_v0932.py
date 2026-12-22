"""The operation details panel respects the selected language and keeps safe logs."""
from rundows.operations.center import OperationCenter


def test_diagnostics_headings_follow_language():
    c = OperationCenter()
    task = c.add("install", "Example")
    c.update(task, state="failed", stage="Stopped", percent=33, exit_code=1603)
    tr = c.details(task)
    en = c.details(task, "en")
    assert "Durum: Başarısız" in tr
    assert "Aşama: Stopped" in tr
    assert "Yüzde: 33%" in tr
    assert "Çıkış kodu: 1603" in tr
    assert "Status: Failed" in en
    assert "Stage: Stopped" in en
    assert "Progress: 33%" in en
    assert "Exit code: 1603" in en


def test_localized_details_still_redact_logs():
    c = OperationCenter()
    task = c.add("upgrade", "Example")
    c.log(task, "token=abc123")
    for lang in ("tr", "en"):
        output = c.details(task, lang)
        assert "abc123" not in output
        assert "[REDACTED]" in output


def test_missing_operation_returns_empty_in_both_languages():
    c = OperationCenter()
    assert c.details(1234) == ""
    assert c.details(1234, "en") == ""
