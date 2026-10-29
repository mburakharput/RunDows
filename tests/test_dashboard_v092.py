from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def test_dashboard_refresh_and_navigation():
    code=(ROOT/'main.py').read_text(encoding='utf-8')
    assert 'def dashboard_snapshot(self)' in code
    assert 'def refresh_dashboard(self)' in code
    assert 'if index == 0: self.refresh_dashboard()' in code
    assert 'if index == 8: self.refresh_history()' in code
    assert "self.switch(8)" in code
    assert "shutil.disk_usage" in code
    assert "load_events()" in code
