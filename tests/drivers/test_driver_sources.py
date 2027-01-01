from rundows.services.drivers import suitable_hardware_id, catalog_search_url, manufacturer_support

def test_hardware_id_search_encodes():
    device={'hardware_ids':'PCI\\VEN_8086&DEV_1234\nPCI\\VEN_8086'}
    assert suitable_hardware_id(device)=='PCI\\VEN_8086&DEV_1234'
    assert 'VEN_8086%26DEV_1234' in catalog_search_url(device)

def test_unknown_hardware_rejected():
    assert catalog_search_url({'hardware_ids':'https://bad.example/evil'}) is None
    assert catalog_search_url({'hardware_ids':''}) is None

def test_manufacturer_is_official_and_unknown_safe():
    assert 'intel.com' in manufacturer_support({'manufacturer':'Intel Corporation'})[1]
    assert manufacturer_support({'manufacturer':'Unknown Thing'}) is None
