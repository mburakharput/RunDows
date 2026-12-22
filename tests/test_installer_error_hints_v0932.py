"""Installer hints are optional and do not replace technical diagnostics."""
from rundows.operations.feedback import installer_error_hint


def test_known_installer_codes_have_bilingual_guidance():
    assert "Kurulum" in installer_error_hint(1603, "tr")
    assert "Installation" in installer_error_hint(1603, "en")
    assert "Windows Installer" in installer_error_hint(1618, "tr")
    assert "Windows Installer" in installer_error_hint(1618, "en")


def test_unknown_or_missing_code_has_no_guessed_explanation():
    assert installer_error_hint(None) == ""
    assert installer_error_hint(999999) == ""
    assert installer_error_hint(0) == ""


def test_messages_do_not_claim_automatic_repair():
    for code in (1603, 1618):
        assert installer_error_hint(code)
