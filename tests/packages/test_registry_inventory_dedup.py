"""Inventory deduplication must never merge distinct uninstall targets."""
from rundows.services import registry_inventory_key


def item(name="Example", command=r"C:\\Apps\\Example\\uninstall.exe", version="1.0"):
    return {"name": name, "version": version, "publisher": "Vendor",
            "uninstall_string": command}


def test_mirrored_registry_views_share_identity():
    record = item()
    assert registry_inventory_key("Tüm kullanıcılar", "ExampleGuid", record) == registry_inventory_key(
        "Tüm kullanıcılar", "ExampleGuid", dict(record))


def test_distinct_uninstall_targets_remain_separate():
    first = registry_inventory_key("Tüm kullanıcılar", "ExampleGuid", item())
    second = registry_inventory_key("Tüm kullanıcılar", "ExampleGuid", item(command=r"D:\\Other\\uninstall.exe"))
    assert first != second


def test_user_and_machine_scopes_remain_separate():
    record = item()
    assert registry_inventory_key("Tüm kullanıcılar", "ExampleGuid", record) != registry_inventory_key(
        "Geçerli kullanıcı", "ExampleGuid", record)


def test_similar_names_with_different_registry_keys_remain_separate():
    record = item()
    assert registry_inventory_key("Tüm kullanıcılar", "FirstGuid", record) != registry_inventory_key(
        "Tüm kullanıcılar", "SecondGuid", record)
