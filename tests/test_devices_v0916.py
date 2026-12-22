from rundows.services import parse_pnp_devices

def test_device_blocks():
    raw="""Instance ID: PCI\\VEN_8086&DEV_1234\nDevice Description: Example Device\nClass Name: Net\nManufacturer Name: Example\nStatus: Started\n\nInstance ID: USB\\VID_1234\nDevice Description: Other\nProblem Code: 28\n"""
    results=parse_pnp_devices(raw)
    assert len(results)==2
    assert results[0]['name']=='Example Device'
    assert results[1]['problem']=='28'

def test_no_fake_device():
    assert parse_pnp_devices('Status: OK\n\nDevice Description: X')==[]
