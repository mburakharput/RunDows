from rundows.services import device_type_label


def test_known_windows_classes():
    assert device_type_label({'class_name':'Display'}) == 'Ekran / görüntü'
    assert device_type_label({'class_name':'MEDIA'}) == 'Ses ve medya'
    assert device_type_label({'class_name':'Net'}) == 'Ağ / internet'
    assert device_type_label({'class_name':'Bluetooth'}) == 'Bluetooth'
    assert device_type_label({'class_name':'DiskDrive'}) == 'Disk / depolama'


def test_no_fabricated_category():
    assert device_type_label({'class_name':'MysteryClass'}) == 'Diğer (MysteryClass)'
    assert device_type_label({}) == 'Türü bilinmiyor'
    assert device_type_label({'instance_id':r'ACPI\PNP0C0C'}) == 'Sistem / ACPI (tahmini)'


def test_table_has_type_next_to_device():
    from pathlib import Path
    main=(Path(__file__).resolve().parents[1]/'main.py').read_text(encoding='utf-8')
    assert "['Aygıt','Aygıt türü','Üretici','Durum','Windows sınıfı']" in main
    assert 'device_type_label(d)' in main
