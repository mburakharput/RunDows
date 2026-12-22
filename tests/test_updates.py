import ast
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
src=(ROOT/'main.py').read_text(encoding='utf-8')
ns={'re':__import__('re')}
node=next(n for n in ast.parse(src).body if isinstance(n,ast.FunctionDef) and n.name=='parse_winget_upgrades')
exec(compile(ast.Module(body=[node],type_ignores=[]),'<extracted>','exec'),ns)
parse=ns['parse_winget_upgrades']
def test_upgrade_columns():
    columns=[('Name',30),('Id',38),('Version',16),('Available',16),('Source',12)]
    head=''.join(t.ljust(w) for t,w in columns)
    dash=''.join(('-'*(w-1)).ljust(w) for _,w in columns)
    row=''.join(t.ljust(w) for t,w in [('Visual Studio Code',30),('Microsoft.VisualStudioCode',38),('1.92.0',16),('1.93.0',16),('winget',12)])
    found=parse(head+'\n'+dash+'\n'+row+'\n1 upgrades available.')
    assert len(found)==1 and found[0]['id']=='Microsoft.VisualStudioCode'
    assert found[0]['available']=='1.93.0'
def test_no_false_positive():
    assert parse('No applicable update found.')==[]
