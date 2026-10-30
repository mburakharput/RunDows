"""PnPUtil driver package date/version parsing regression tests."""
import ast
from pathlib import Path

SOURCE=(Path(__file__).resolve().parents[1]/"main.py").read_text(encoding="utf-8")
TREE=ast.parse(SOURCE)
PARSER=next(node for node in TREE.body if isinstance(node,ast.FunctionDef) and node.name=="parse_driver_package_output")
SCOPE={}
exec(compile(ast.Module(body=[PARSER],type_ignores=[]),"<parser>","exec"),SCOPE)
parse=SCOPE["parse_driver_package_output"]


def test_english_driver_date_and_version():
    output=("Published Name : oem42.inf\nOriginal Name : sample.inf\n"
            "Provider Name : Example Inc\nClass Name : Net\n"
            "Driver Version : 07/15/2023 31.0.101.4577\n")
    result=parse(output)
    assert result[0]["published"]=="oem42.inf"
    assert result[0]["date"]=="07/15/2023"
    assert result[0]["version"]=="31.0.101.4577"


def test_turkish_combined_driver_date_version():
    output=("Yayımlanan Adı : oem11.inf\nÖzgün Ad : sample.inf\n"
            "Sağlayıcı Adı : Üretici\nSınıf Adı : System\n"
            "Sürücü Tarihi ve Sürümü : 20.06.2024 1.2.3.4\n")
    result=parse(output)
    assert len(result)==1
    assert result[0]["version"]=="1.2.3.4"
    assert result[0]["date"]=="20.06.2024"


def test_driver_package_table_has_date_version_columns():
    assert "QTableWidget(0,6)" in SOURCE
    assert "['Yayımlanan INF','Özgün INF','Sağlayıcı','Sınıf','Tarih','Sürüm']" in SOURCE
