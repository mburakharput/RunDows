import tempfile, unittest, zipfile
from pathlib import Path
from rundows.services import restore_backup, read_profile, write_profile
class SourceSecurityTests(unittest.TestCase):
    def test_duplicate_paths_case_insensitive(self):
        with tempfile.TemporaryDirectory() as d:
            d=Path(d);z=d/'a.zip'
            with zipfile.ZipFile(z,'w') as f:
                f.writestr('Folder/Name.txt','a')
                f.writestr('folder/name.TXT','b')
            with self.assertRaises(ValueError):restore_backup(z,d/'out')
            self.assertFalse((d/'out').exists())
    def test_existing_file_not_overwritten(self):
        with tempfile.TemporaryDirectory() as d:
            d=Path(d);z=d/'a.zip';target=d/'target';target.mkdir()
            (target/'keep.txt').write_text('original')
            with zipfile.ZipFile(z,'w') as f:f.writestr('keep.txt','overwrite')
            with self.assertRaises(ValueError):restore_backup(z,target)
            self.assertEqual((target/'keep.txt').read_text(),'original')
    def test_profile_preserves_external_ids(self):
        with tempfile.TemporaryDirectory() as d:
            file=Path(d)/'p.json';write_profile(file,{'name':'Profil','packages':['Vendor.Tool','Google.Chrome']})
            self.assertEqual(set(read_profile(file)['packages']),{'Vendor.Tool','Google.Chrome'})
if __name__=='__main__':unittest.main()
