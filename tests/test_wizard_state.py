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
        # The workflow delegates to the verified local builder rather than duplicating build steps.
        self.assertIn('Windows_Kurulum_Olustur.ps1', text)
        builder = (root / 'Windows_Kurulum_Olustur.ps1').read_text(encoding='utf-8')
        self.assertIn('PyInstaller', builder)
        self.assertIn('ISCC.exe', builder)
        # Build runs produce private artifacts only; publishing happens locally
        # after Ed25519 signing and signature verification.
        self.assertIn('actions/upload-artifact@v4', text)
        self.assertNotIn('gh release create', text)
        publisher = (root / 'release_tools/Publish-VerifiedInstaller.ps1').read_text(encoding='utf-8')
        self.assertIn('gh release create', publisher)
        self.assertIn('sign --key-file', publisher)
        self.assertIn('verify --installer', publisher)
        self.assertIn('if (-not $Publish)', publisher)
