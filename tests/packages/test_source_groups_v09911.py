import unittest
from rundows.services.packages import SOURCE_GROUPS, SEARCH_PROVIDERS, providers_in_group, discovery_url, is_external_unverified

class SourceGroupsTest(unittest.TestCase):
    def test_groups(self):
        self.assertEqual(len(SOURCE_GROUPS), 3)
        self.assertIn('Winget (uygulama içi)',providers_in_group('Paket yöneticileri'))
    def test_user_sites(self):
        for domain in ('fullprogramlarindir.net','warezturkey.me'):
            name=next(k for k in SEARCH_PROVIDERS if domain.split('.')[0].casefold() in k.casefold())
            self.assertTrue(is_external_unverified(name))
            self.assertIn(domain,discovery_url(name,'win rar'))
    def test_encoded(self):
        name=next(k for k in SEARCH_PROVIDERS if 'FileHorse' in k)
        self.assertIn('%26',discovery_url(name,'a & b'))
    def test_no_unverified_install(self):
        for name in providers_in_group('Üçüncü taraf kataloglar'):
            self.assertTrue(is_external_unverified(name))
