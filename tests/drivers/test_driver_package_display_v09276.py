import ast
from pathlib import Path

def test_driver_package_parser_exists():
    source = (Path(__file__).resolve().parents[2] / "main.py").read_text(encoding="utf-8")
    tree = ast.parse(source)
    assert any(isinstance(n, ast.FunctionDef) and n.name == "parse_driver_package_output" for n in tree.body)
    assert "self.driver_packages_table.setRowCount(len(entries))" in source

def test_inventory_uses_bytes_decoder():
    source=(Path(__file__).resolve().parents[2]/"rundows/services/drivers/devices.py").read_text(encoding="utf-8")
    tree=ast.parse(source)
    fn=next(n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name=="driver_inventory")
    body=ast.get_source_segment(source,fn)
    assert "decode_windows_tool_output(p.stdout)" in body
    assert "p.returncode" in body
