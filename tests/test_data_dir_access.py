"""A data directory the process cannot write to stops the start with a readable message and exit code 1."""
import logging
import os

import pytest

from src import main as app_main
from src.data_access import DataDirError, ensure_writable


def test_a_writable_directory_passes_and_leaves_nothing_behind(tmp_path):
    ensure_writable(tmp_path)
    assert list(tmp_path.iterdir()) == []


def test_a_missing_directory_is_created(tmp_path):
    ensure_writable(tmp_path / "a" / "data")
    assert (tmp_path / "a" / "data").is_dir()


def test_the_message_names_directory_uid_owner_and_the_fix(tmp_path, monkeypatch):
    def denied(self, *a, **k):
        raise PermissionError(13, "Permission denied")

    monkeypatch.setattr("pathlib.Path.write_bytes", denied)
    with pytest.raises(DataDirError) as err:
        ensure_writable(tmp_path)
    text = str(err.value)
    uid = str(os.getuid()) if hasattr(os, "getuid") else "?"
    assert str(tmp_path) in text and f"uid={uid}" in text and "belongs to uid=" in text
    assert f"sudo chown -R {uid}:" in text and "APP_UID" in text


def test_start_stops_before_the_key_is_created_or_the_database_opened(monkeypatch, caplog):
    touched = []

    def refuse(path):
        raise DataDirError("Cannot write to the data directory /app/data (denied)")

    monkeypatch.setattr(app_main, "ensure_writable", refuse)
    monkeypatch.setattr(app_main, "ensure_key", lambda: touched.append("key"))

    async def no_db():
        touched.append("db")

    monkeypatch.setattr(app_main, "init_db", no_db)
    with caplog.at_level(logging.ERROR), pytest.raises(SystemExit) as stop:
        app_main.run()
    assert stop.value.code == 1
    assert touched == []
    assert "Cannot write to the data directory" in caplog.text


def test_the_readmes_quote_the_real_message():
    import pathlib

    root = pathlib.Path(__file__).resolve().parent.parent
    for name in ("README.md", "README.ru.md", "README.uk.md", "README.zh.md"):
        assert "Cannot write to the data directory" in (root / name).read_text(encoding="utf-8")
    assert "readonly database" not in (root / "README.md").read_text(encoding="utf-8")
