import ast,re
from pathlib import Path
source=ast.parse((Path(__file__).resolve().parents[1]/'main.py').read_text(encoding='utf-8'))
def fn(name):
    node=next(n for n in source.body if isinstance(n,ast.FunctionDef) and n.name==name)
    ns={'re':re};exec(compile(ast.Module(body=[node],type_ignores=[]),'main.py','exec'),ns)
    return ns[name]
def test_winget_search_continuous_rule_and_winrar():
    data=('Name                 Id                   Version  Source\n'
          '------------------------------------------------------------\n'
          'WinRAR               RARLab.WinRAR        7.23     winget\n')
    assert fn('parse_winget_search')(data)[0][2]=='RARLab.WinRAR'
def test_winget_upgrade_continuous_rule():
    data=('Name                 Id                   Version  Available  Source\n'
          '--------------------------------------------------------------------\n'
          'WinRAR               RARLab.WinRAR        7.22     7.23       winget\n')
    matches=fn('parse_winget_upgrades')(data)
    assert matches and matches[0]['available']=='7.23'
def test_winget_no_updates_not_fake():
    assert fn('parse_winget_upgrades')('No available upgrade found.') == []
