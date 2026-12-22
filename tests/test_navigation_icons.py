import sys, unittest
from pathlib import Path
from xml.etree import ElementTree as ET
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
class Icons(unittest.TestCase):
 def test_all_states(self):
  base=Path(__file__).resolve().parents[1]/"assets"/"nav"
  for name in ("house","package","refresh","layers","folder","cpu","wrench","checklist","history","settings"):
   for state in ("idle","active","light"):
    p=base/(name+"-"+state+".svg")
    self.assertTrue(p.is_file(),str(p))
    ET.parse(p)
 def test_menu_uses_files(self):
  source=(Path(__file__).resolve().parents[1]/"main.py").read_text(encoding="utf-8")
  self.assertIn("_refresh_nav_icons",source)
  self.assertIn("setIconSize(QSize(26,26))",source)
if __name__=="__main__":unittest.main()
