"""Driver Center reuses one panel area instead of stacking all sections vertically."""
import ast
from pathlib import Path

SOURCE=(Path(__file__).resolve().parents[1]/'main.py').read_text(encoding='utf-8')
TREE=ast.parse(SOURCE)

def method(name):
    return next(n for n in ast.walk(TREE) if isinstance(n,ast.FunctionDef) and n.name==name)

def test_driver_center_uses_single_stacked_area():
    body=ast.get_source_segment(SOURCE,method('drivers'))
    assert 'self.driver_sections=QStackedWidget()' in body
    assert 'self.driver_sections.addWidget(device_page)' in body
    assert 'self.driver_sections.addWidget(package_page)' in body
    assert 'self.driver_sections.addWidget(backup_page)' in body
    assert 'self.driver_sections.setCurrentIndex(0)' in body

def test_toolbar_buttons_switch_same_content_area():
    assert 'self.show_driver_section(0)' in ast.get_source_segment(SOURCE,method('scan_devices'))
    assert 'self.show_driver_section(0)' in ast.get_source_segment(SOURCE,method('focus_device_details'))
    assert 'self.show_driver_section(1)' in ast.get_source_segment(SOURCE,method('inspect_drivers'))
    assert 'self.show_driver_section(1)' in ast.get_source_segment(SOURCE,method('backup_drivers'))
    assert 'self.show_driver_section(2)' in ast.get_source_segment(SOURCE,method('review_driver_backup'))

def test_tables_remain_in_their_respective_panels():
    body=ast.get_source_segment(SOURCE,method('drivers'))
    assert 'device_layout.addWidget(self.device_table)' in body
    assert 'package_layout.addWidget(self.driver_packages_table)' in body
    assert 'backup_layout.addWidget(self.driver_backup_table)' in body
