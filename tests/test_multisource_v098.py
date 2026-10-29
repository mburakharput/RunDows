import ast
import unittest
from pathlib import Path
from unittest.mock import patch
import io
import json
from urllib.request import Request

SOURCE = Path(__file__).resolve().parents[1] / 'main.py'


def get_search():
    tree=ast.parse(SOURCE.read_text(encoding='utf-8'))
    node=next(n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name=='search_github_repositories')
    code=compile(ast.Module(body=[node],type_ignores=[]),'<search>','exec')
    import re,urllib.parse,urllib.request
    namespace={'re':re,'urllib':urllib,'json':json}
    exec(code,namespace)
    return namespace['search_github_repositories']

class Response:
    def __init__(self,payload): self.payload=payload
    def __enter__(self): return self
    def __exit__(self,*args): return False
    def read(self,limit): return json.dumps(self.payload).encode()

class MultiSourceTests(unittest.TestCase):
    def test_github_results_validate_domains(self):
        search=get_search()
        seen=[]
        def opener(req,timeout):
            seen.append(req.full_url)
            return Response({'items':[
                {'full_name':'owner/tool','html_url':'https://github.com/owner/tool','description':'Open source'},
                {'full_name':'owner/other','html_url':'https://evil.test/owner/other'},
                {'full_name':'bad path','html_url':'https://github.com/bad path'},
            ]})
        result=search('WinRAR test',opener=opener)
        self.assertEqual(len(result),1)
        self.assertEqual(result[0]['url'],'https://github.com/owner/tool')
        self.assertIn('WinRAR+test',seen[0])

    def test_short_search_skips_network(self):
        self.assertEqual(get_search()('a',opener=lambda *a,**kw: self.fail('network called')),[])

    def test_external_results_not_installable(self):
        source=SOURCE.read_text(encoding='utf-8')
        self.assertIn("self.catalog.setCellWidget(index,5,open_button)",source)
        self.assertIn("self.catalog.setItem(index,4,QTableWidgetItem('Kurulum doğrulanmadı'))",source)
        self.assertIn('self.github_items=github_items',source)

if __name__=='__main__': unittest.main()
