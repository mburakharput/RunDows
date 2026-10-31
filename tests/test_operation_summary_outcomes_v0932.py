"""Operation summary must distinguish externally launched tools from proven success."""
import ast
from pathlib import Path

SOURCE = (Path(__file__).resolve().parents[1] / "main.py").read_text(encoding="utf-8")
TREE = ast.parse(SOURCE)


def test_summary_reports_cancelled_and_launched_separately():
    method = next(n for n in ast.walk(TREE)
                  if isinstance(n, ast.FunctionDef) and n.name == "refresh_operations")
    code = ast.unparse(method)
    assert "'cancelled', 'launched'" in code
    assert "Cancelled:" in code and "Launched:" in code
    assert "İptal:" in code and "Başlatıldı:" in code
    assert "counts['success']" in code
    assert "counts['launched']" in code
