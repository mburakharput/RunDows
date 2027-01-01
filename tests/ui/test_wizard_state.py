import unittest
from pathlib import Path

class WizardTests(unittest.TestCase):
    def test_wizard_persistent_steps_implemented(self):
        source = (Path(__file__).resolve().parents[2] / 'main.py').read_text(encoding='utf-8')
        self.assertIn('def save_wizard_state(self):', source)
        self.assertIn('def load_wizard_state(self):', source)
        self.assertIn('wizard-state.json', source)
        self.assertIn('QCheckBox()', source)

    def test_windows_release_pipeline_exists(self):
        root = Path(__file__).resolve().parents[2]
        text = (root / '.github/workflows/windows-build.yml').read_text()
        self.assertIn('runs-on: windows-latest', text)
        # The workflow delegates to the verified local builder rather than duplicating build steps.
        self.assertIn('build-windows.ps1', text)
        builder = (root / 'build-windows.ps1').read_text(encoding='utf-8')
        self.assertIn('PyInstaller', builder)
        self.assertNotIn('ISCC.exe', builder)
        self.assertIn('workflow_dispatch:', text)
        self.assertNotIn('push:', text)
        self.assertNotIn('pull_request:', text)
        # Build runs produce private artifacts only; publishing happens locally
        # after Ed25519 signing and signature verification.
        self.assertIn('actions/upload-artifact@v4', text)
        self.assertNotIn('gh release create', text)
        publisher = (root / 'release_tools/Publish-RunDows.ps1').read_text(encoding='utf-8')
        self.assertIn('gh release create', publisher)
        self.assertIn('$LocalInstaller', publisher)
        self.assertIn('sign --key-file', publisher)
        self.assertIn('verify --installer', publisher)
        self.assertIn('if (-not $Publish)', publisher)
