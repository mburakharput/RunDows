import unittest
from main import parse_choco_search,parse_scoop_search,extra_package_search
class TestOtherSourceDiscovery(unittest.TestCase):
    def test_choco(self):
        rows=parse_choco_search('winrar|7.13.0\n7zip|24.0\ninvalid line\n')
        self.assertEqual([x['id'] for x in rows],['winrar','7zip'])
        self.assertTrue(all(x['url'].startswith('https://community.chocolatey.org/') for x in rows))
    def test_scoop(self):
        self.assertEqual(parse_scoop_search('7zip (main)\nfirefox (extras)\n')[0]['id'],'7zip')
    def test_not_installed(self):
        rows,notes=extra_package_search('winrar',which=lambda _:None)
        self.assertEqual(rows,[])
        self.assertIn('kurulu değil',notes)
    def test_no_unverified_install(self):
        self.assertFalse(any('install' in x for x in parse_choco_search('foo|1.2')))
if __name__=='__main__': unittest.main()
