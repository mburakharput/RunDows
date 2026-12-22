import tempfile
import unittest
from pathlib import Path
from rundows.services.drivers import list_backup_infs, inspect_inf, match_connected_hardware, install_matched_inf

class DriverBackupTests(unittest.TestCase):
    def test_inspect_and_match(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'device.inf'
            p.write_text('[Manufacturer]\n%Name%=Install, PCI\\VEN_8086&DEV_1234\n',encoding='utf-8')
            self.assertEqual(list_backup_infs(Path(d)),[p])
            record=inspect_inf(p,Path(d))
            self.assertIn('PCI\\VEN_8086&DEV_1234',record['hardware_ids'])
            self.assertEqual(match_connected_hardware(record['hardware_ids'],[{'instance_id':'PCI\\VEN_8086&DEV_1234&SUBSYS_0000'}]),['PCI\\VEN_8086&DEV_1234'])
            self.assertEqual(match_connected_hardware(record['hardware_ids'],[{'instance_id':'USB\\VID_ABCD&PID_1234'}]),[])
    def test_reject_outside_root(self):
        with tempfile.TemporaryDirectory() as d:
            r=Path(d);(r/'safe').mkdir();p=r/'other.inf';p.write_text('abc')
            with self.assertRaises(ValueError):inspect_inf(p,r/'safe')
    def test_no_unsupported_platform_install(self):
        import sys
        if sys.platform=='win32':self.skipTest('No real driver install in tests')
        with self.assertRaises(OSError):install_matched_inf(Path('x.inf'),Path('.'),[],[])
if __name__=='__main__':unittest.main()
