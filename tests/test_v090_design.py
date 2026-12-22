from pathlib import Path
import unittest
ROOT=Path(__file__).resolve().parents[1]
class DesignTests(unittest.TestCase):
    def test_icons_exist(self):
        for n in ['package','refresh','cpu','folder','layers','checklist']:
            self.assertTrue((ROOT/'assets'/'nav'/(n+'-idle.svg')).exists())
    def test_styles_defined(self):
        s=(ROOT/'main.py').read_text(encoding='utf8')
        self.assertIn('CARD_ICONS',s)
        self.assertIn('QPushButton#quick',s)
        self.assertIn('APP_VERSION = ',s)
if __name__=='__main__':unittest.main()
