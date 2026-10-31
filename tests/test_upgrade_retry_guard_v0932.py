"""Retry failed upgrades only after scan completes and without duplicates."""
import ast
from pathlib import Path

TREE=ast.parse((Path(__file__).resolve().parents[1]/"main.py").read_text(encoding="utf-8"))


def test_retry_waits_for_scan_and_deduplicates_ids():
    method=next(node for node in ast.walk(TREE)
                if isinstance(node,ast.FunctionDef) and node.name=="retry_failed_upgrades")
    body=ast.unparse(method)
    assert "getattr(self, '_upgrade_busy', False)" in body
    assert "getattr(self, '_upgrade_scan_busy', False)" in body
    assert "dict.fromkeys(" in body
    assert "pid in available" in body
    assert "self.preview_upgrade()" in body
