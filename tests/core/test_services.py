import json, tempfile, unittest, zipfile
from pathlib import Path
from rundows.services import read_profile, write_profile, safe_backup, restore_backup, system_report

class TestServices(unittest.TestCase):
    def test_profile(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'profile.json'
            write_profile(p,{'name':'Ev','packages':['Git.Git','Google.Chrome','Git.Git']})
            self.assertEqual(read_profile(p)['packages'],['Git.Git','Google.Chrome'])
            p.write_text('{"application":"RunDows","schema":2,"packages":[";danger"]}')
            with self.assertRaises(ValueError):read_profile(p)
    def test_backup_restore(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);src=root/'source';src.mkdir();(src/'text.txt').write_text('Türkçe')
            z=root/'backup.zip';self.assertEqual(safe_backup(src,z),1)
            dest=root/'target';self.assertEqual(restore_backup(z,dest),1)
            self.assertEqual((dest/'text.txt').read_text(),'Türkçe')
            with self.assertRaises(ValueError):restore_backup(z,dest)
    def test_path_escape(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);z=root/'bad.zip'
            with zipfile.ZipFile(z,'w') as f:f.writestr('../outside.txt','bad')
            with self.assertRaises(ValueError):restore_backup(z,root/'target')
            self.assertFalse((root/'outside.txt').exists())
    def test_report(self):self.assertIn('system',system_report())
if __name__=='__main__':unittest.main()
