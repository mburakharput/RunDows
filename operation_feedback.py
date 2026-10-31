"""Small, testable presentation helpers for operations and failures."""
import re
from operation_center import redact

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
