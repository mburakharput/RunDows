import unittest
from rundows.services.packages import discovery_url, SEARCH_PROVIDERS, is_external_unverified

class TestDiscovery(unittest.TestCase):
    def test_all_web_links_https(self):
        for provider, template in SEARCH_PROVIDERS.items():
            if template:
                self.assertTrue(discovery_url(provider,'WinRAR').startswith('https://'))
    def test_unicode_encoded(self):
        url=discovery_url('Microsoft Store','Türkçe ofis')
        self.assertIn('%C3%BC',url)
        self.assertIn('%20',url)
    def test_bad_input(self):
        with self.assertRaises(ValueError): discovery_url('Microsoft Store','x')
        with self.assertRaises(ValueError): discovery_url('Invalid provider','WinRAR')
    def test_unverified_flag(self):
        self.assertTrue(is_external_unverified('Fullindir.com (üçüncü taraf)'))
        self.assertFalse(is_external_unverified('Microsoft Store'))
if __name__ == '__main__': unittest.main()
