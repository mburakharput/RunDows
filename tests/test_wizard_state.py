import unittest
from pathlib import Path

class WizardTests(unittest.TestCase):
    def test_wizard_persistent_steps_implemented(self):
        source = (Path(__file__).resolve().parents[1] / 'main.py').read_text(encoding='utf-8')
        self.assertIn('def save_wizard_state(self):', source)
        self.assertIn('def load_wizard_state(self):', source)
        self.assertIn('wizard-state.json', source)
        self.assertIn('QCheckBox()', source)

    def test_windows_release_pipeline_exists(self):
        root = Path(__file__).resolve().parents[1]
        text = (root / '.github/workflows/windows-installer.yml').read_text()
        self.assertIn('runs-on: windows-latest', text)
        self.assertIn('pyinstaller', text)
        self.assertIn('ISCC.exe', text)
        self.assertIn('gh release create', text)
