import unittest
from rundows.services.packages import SEARCH_PROVIDERS, discovery_url, is_external_unverified

class TestThirdParty(unittest.TestCase):
    def test_group_exists(self):
        self.assertGreaterEqual(len([k for k in SEARCH_PROVIDERS if k.startswith('3. kaynak')]), 5)
    def test_group_unverified(self):
        for name in SEARCH_PROVIDERS:
            if name.startswith('3. kaynak'):
                self.assertTrue(is_external_unverified(name))
                self.assertTrue(discovery_url(name,'WinRAR').startswith('https://'))
    def test_search_encodes_untrusted_input(self):
        url = discovery_url('3. kaynak · Gezginler (Türkiye)','bir & iki')
        self.assertIn('%26', url)
        self.assertNotIn('bir &', url)
