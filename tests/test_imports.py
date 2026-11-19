import importlib
import pkgutil

import src


def test_every_module_imports():
    failed = []
    for mod in pkgutil.walk_packages(src.__path__, prefix="src."):
        try:
            importlib.import_module(mod.name)
        except Exception as exc:  # noqa: BLE001
            failed.append(f"{mod.name}: {exc!r}")
    assert failed == []
