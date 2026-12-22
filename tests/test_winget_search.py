import unittest
import ast, re
from pathlib import Path
code = ast.parse((Path(__file__).resolve().parents[1] / "main.py").read_text(encoding="utf-8"))
fn = next(node for node in code.body if isinstance(node, ast.FunctionDef) and node.name == "parse_winget_search")
namespace = {"re": re, "PACKAGE_ID_RE": re.compile(r"[A-Za-z0-9][A-Za-z0-9._+\-]{1,180}\Z")}
exec(compile(ast.Module(body=[fn], type_ignores=[]), "main.py", "exec"), namespace)
parse_winget_search = namespace["parse_winget_search"]

class TestWingetSearch(unittest.TestCase):
    def test_table_ids_and_duplicate(self):
        table=('Name                      Id                         Version  Source\n'
               '------------------------- -------------------------- -------- -------\n'
               'Some Utility              Vendor.Utility             1.0      winget\n'
               'Another Utility           Vendor.Other               2.0      winget\n'
               'Duplicate                 Vendor.Utility             1.0      winget\n')
        self.assertEqual([row[2] for row in parse_winget_search(table)], ['Vendor.Utility','Vendor.Other'])
    def test_reject_invalid_and_empty(self):
        self.assertEqual(parse_winget_search('No package found'),[])
        self.assertEqual(parse_winget_search('Name       Id          Version\n----------- ----------- --------\nBad Entry  !bad_id     1.0'),[])
