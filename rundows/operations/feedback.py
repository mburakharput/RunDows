"""Small, testable presentation helpers for operations and failures."""
import re
from rundows.operations.center import redact

def operation_result(success, failed, cancelled=False, language="tr"):
    success, failed = max(0,int(success)), max(0,int(failed))
    if language == "en":
        status = "Stopped" if cancelled else ("Completed with errors" if failed else "Completed")
        return f"{status}: {success} successful, {failed} failed"
    status = "Durduruldu" if cancelled else ("Hatalarla tamamlandı" if failed else "Tamamlandı")
    return f"{status}: {success} başarılı, {failed} başarısız"


def safe_failure_detail(error, limit=300):
    """Show bounded, single-line diagnostics without leaking multi-line output."""
    value = re.sub(r"[\x00-\x1f\x7f]+", " ", str(error or "")).strip()
    return redact(value)[:limit] or "Unknown error"


def installer_error_hint(exit_code, language="tr"):
    """Conservative guidance for well-known Windows Installer exit codes."""
    hints = {
        1603: (
            "Kurulum başarısız oldu. Uygulamayı kapatıp kurulum günlüğünü inceleyin; gerekirse yönetici iznini kontrol edin.",
            "Installation failed. Close the application, review the install log and check administrator permissions if needed.",
        ),
        1618: (
            "Başka bir Windows Installer işlemi sürüyor olabilir. Tamamlanmasını bekleyip yeniden deneyin.",
            "Another Windows Installer operation may be running. Wait for it to finish and try again.",
        ),
    }
    messages = hints.get(exit_code)
    return messages[1 if language == "en" else 0] if messages else ""
