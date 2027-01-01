import tempfile,unittest
from pathlib import Path
from rundows.services import write_profile,read_profile,list_profiles

class ProfilesTests(unittest.TestCase):
    def test_round_trip_and_folder_dedupe(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/'profiles'/'home.json'
            write_profile(p,{'name':'Ev','packages':['RARLab.WinRAR','7zip.7zip','RARLab.WinRAR'],'folders':['C:/Users/Name/Documents','C:/Users/Name/Documents']})
            d=read_profile(p)
            self.assertEqual(d['packages'],['7zip.7zip','RARLab.WinRAR'])
            self.assertEqual(d['folders'],['C:/Users/Name/Documents'])
            self.assertEqual(len(list_profiles(p.parent)),1)
    def test_reject_bad_packages_and_paths(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/'p.json'
            for data in [{'name':'X','packages':['bad id']}, {'name':'X','packages':[],'folders':['x\x00y']}, {'name':'X','packages':[],'folders':'C:/Temp'}]:
                with self.assertRaises(ValueError):write_profile(p,data)
    def test_skip_invalid_profiles(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/'broken.json';p.write_text('not json')
            self.assertEqual(list_profiles(tmp),[])
if __name__=='__main__':unittest.main()
