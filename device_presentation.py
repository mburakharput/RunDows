"""Device detail presentation re-exports for backward compatibility."""

from rundows.localization.i18n import translate
from rundows.services.drivers import device_type_label

DETAIL_LABELS = (
    ("name", "Aygıt"),
    ("instance_id", "Aygıt örnek kimliği"),
    ("hardware_ids", "Donanım kimlikleri"),
    ("manufacturer", "Üretici"),
    ("class_name", "Sınıf"),
    ("status", "Durum"),
    ("problem", "Sorun"),
    ("driver", "Sürücü"),
    ("driver_version", "Sürüm"),
    ("driver_date", "Tarih"),
)


def format_device_details(device, language="tr"):
    """Translate UI labels, but preserve original device identifiers and metadata."""
    heading = translate("Aygıt türü", language)
    device_type = translate(device_type_label(device), language)
    lines = [f"{heading}: {device_type}"]
    for key, label in DETAIL_LABELS:
        value = device.get(key)
        if value:
            lines.append(f"{translate(label, language)}: {value}")
    return "\n".join(lines)


__all__ = ['format_device_details', 'device_type_label']
