"""Regression checks for translation preferences and setup wizard navigation."""
import ast
from pathlib import Path

ROOT=Path(__file__).resolve().parents[2]
SRC=(ROOT/'main.py').read_text(encoding='utf-8')
I18N=(ROOT/'rundows/localization/i18n.py').read_text(encoding='utf-8')
TREE=ast.parse(SRC)

def method(name):
    return ast.unparse(next(n for n in ast.walk(TREE) if isinstance(n,ast.FunctionDef) and n.name==name))

def test_language_selection_is_persisted_and_reversible():
    assert "self.prefs.setValue('language', language)" in method('set_language')
    assert "self.language_combo.addItem('English', 'en')" in SRC
    assert "self.language_combo.addItem('Türkçe', 'tr')" in SRC
    assert "setProperty('rundows_tr_text', original)" in method('apply_language')
    assert "translate(original, self.language)" in method('apply_language')
    ast.parse(I18N)

def test_wizard_is_real_navigable_persistent_checklist():
    body=method('wizard')
    assert "self.switch(n)" in body
    assert "self.save_wizard_state()" in body
    assert "self.update_wizard_progress()" in body
    assert "target.replace" not in method('save_wizard_state')
    assert "tmp.replace(target)" in method('save_wizard_state')

def test_brand_footer_is_clean():
    assert 'Winget entegrasyonu' not in method('_ui')
    assert 'Windows yönetim merkezi' in method('_ui')
    assert "label('mburakharput'" in method('_ui')

def test_wizard_activity_is_informational_not_automatic_completion():
    activity=method('refresh_wizard_activity')
    assert 'load_events()' in activity
    assert 'self.wizard_event_types[i]' in activity
    assert '.setChecked(' not in activity
    assert 'self.refresh_wizard_activity()' in method('switch')

def test_language_switch_updates_comboboxes_and_tables():
    body=method('apply_language')
    assert 'self.findChildren(QComboBox)' in body
    assert 'self.findChildren(QTableWidget)' in body
    assert 'combo.setItemText(' in body
    assert 'item.setText(translate(original, self.language))' in body

def test_runtime_translation_handles_changed_labels_and_input_hints():
    body=method('apply_language')
    assert "rundows_last_translation" in body
    assert "rundows_tr_placeholder" in body
    assert "rundows_tr_tooltip" in body
    assert "current != displayed" in body

def test_other_module_translations_are_present():
    from importlib.util import spec_from_file_location, module_from_spec
    spec=spec_from_file_location("rundows_i18n",ROOT/"rundows/localization/i18n.py")
    module=module_from_spec(spec)
    spec.loader.exec_module(module)
    assert module.translate("Donanımı tara / yenile","en")=="Scan / refresh hardware"
    assert module.translate("Klasör yedeği oluştur","en")=="Back up folder"
    assert module.translate("Sistem özeti henüz yenilenmedi.","en")!="Sistem özeti henüz yenilenmedi."

def test_sidebar_padding_and_live_installer_filter_translations():
    from importlib.util import spec_from_file_location, module_from_spec
    spec=spec_from_file_location("rundows_i18n2",ROOT/"rundows/localization/i18n.py")
    module=module_from_spec(spec)
    spec.loader.exec_module(module)
    assert module.translate("   Ana Sayfa","en")=="   Home"
    assert module.translate("Gerekli Programlar","en")=="Recommended Apps"
    assert module.translate("Program ara...","en")=="Search apps..."
    assert "self.original_combo_text(self.installer_view)" in method("change_installer_view")
    assert "self.original_combo_text(self.cat)" in method("refresh_catalog")

def test_translation_of_real_world_screenshot_cases():
    from importlib.util import spec_from_file_location, module_from_spec
    spec=spec_from_file_location("rundows_i18n_cases",ROOT/"rundows/localization/i18n.py")
    mod=module_from_spec(spec)
    spec.loader.exec_module(mod)
    assert mod.translate("01  Sistem kontrolü","en")=="01  System check"
    assert mod.translate("04  Güncellemeler","en")=="04  Updates"
    assert mod.translate("Tarandı","en")=="Scanned"
    assert mod.translate("Tamamlandı","en")=="Completed"
    assert mod.translate("1 başarılı / 0 başarısız","en")=="1 successful / 0 failed"
    assert mod.translate("23 sonuç · 0 aynı adla farklı kaynak eşleşmesi. Kaynak kimlikleri korunur; güvenlik veya sürüm eşitliği garanti edilmez.","en").startswith("23 results")
    assert mod.translate("0 kurulabilir Winget paketi seçildi","en")=="0 installable Winget packages selected"
    # The duplicate home history table was removed; status translations remain supported.
    main=(ROOT/"main.py").read_text(encoding="utf-8")
    assert "self.dashboard_recent" not in main
    assert "state_label(item.state,self.language)" in main

def test_dynamic_catalog_driver_text_localized():
    main=(ROOT/"main.py").read_text(encoding="utf-8")
    assert "QTableWidgetItem(translate(source_classification('winget'),self.language))" in main
    assert "self.compare_note.setText(translate(" in main
    assert "self.device_details.setPlaceholderText(translate(" in main
    assert "self.findChildren(QTextEdit)" in method("apply_language")
    from importlib.util import spec_from_file_location,module_from_spec
    spec=spec_from_file_location("i18n_last",ROOT/"rundows/localization/i18n.py")
    module=module_from_spec(spec)
    spec.loader.exec_module(module)
    assert module.translate("Donanımı, yüklü sürücü paketlerini ve yedeklerini aynı sayfada incele.","en").startswith("Review hardware")
    assert module.translate("Aygıt seçildiğinde bilgileri burada gösterilir.","en").startswith("Device details")
    assert module.translate("Paket yöneticisi · kurulum onaylı","en").startswith("Package manager")

def test_dashboard_last_checked_message_uses_selected_language():
    from importlib.util import spec_from_file_location,module_from_spec
    spec=spec_from_file_location("rundows_dashboard_i18n",ROOT/"rundows/localization/i18n.py")
    module=module_from_spec(spec)
    spec.loader.exec_module(module)
    assert module.translate("Son kontrol: ","en")=="Last checked: "
    assert module.translate(" · Sistem, disk, Winget ve işlem geçmişi yenilendi.","en").startswith(" · System")
    assert "translate('Son kontrol: ', self.language)" in method("refresh_dashboard")
