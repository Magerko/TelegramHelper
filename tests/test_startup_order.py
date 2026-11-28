import asyncio
import logging

from src import main as app_main
from src.core.notifier import notifier


async def test_the_notifier_is_attached_before_userbots_are_restored(monkeypatch):
    order: list[str] = []
    bot = object()

    async def noop(*a, **k):
        return None

    class FakeManager:
        async def restore_all(self):
            order.append("restore_all:attached" if notifier._bot is bot else "restore_all:DETACHED")

    async def forever(name, factory, **k):
        await asyncio.sleep(3600)

    monkeypatch.setattr(app_main, "init_db", noop)
    monkeypatch.setattr(app_main, "vector_store", type("V", (), {"ensure_schema": staticmethod(noop)}))
    monkeypatch.setattr(app_main, "UserbotManager", FakeManager)
    monkeypatch.setattr(app_main, "supervise", forever)
    monkeypatch.setattr(app_main, "create_bot", lambda: (notifier.attach(bot), bot)[1])
    monkeypatch.setattr(app_main, "run_bot", noop)
    old = notifier._bot
    try:
        await app_main.main()
    finally:
        notifier._bot = old

    assert order == ["restore_all:attached"]


def test_no_log_call_prints_message_content():
    import pathlib
    import re

    src = pathlib.Path(app_main.__file__).parent
    risky = re.compile(r"logger\.\w+\([^)]*(text\[|raw\[|body\[|incoming_text)")
    offenders = [str(p) for p in src.rglob("*.py") if risky.search(p.read_text(encoding="utf-8"))]
    assert offenders == []


def test_a_missing_encryption_key_stops_with_a_non_zero_exit_code(monkeypatch):
    import pytest

    from src.crypto import EncryptionKeyError

    def no_key():
        raise EncryptionKeyError("STOP: the database already holds encrypted secrets")

    monkeypatch.setattr(app_main, "ensure_key", no_key)
    with pytest.raises(SystemExit) as stop:
        app_main.run()
    assert stop.value.code == 1


def test_the_version_is_logged_at_start(monkeypatch, caplog):
    import re

    from src import __version__

    assert re.fullmatch(r"\d+\.\d+\.\d+", __version__)

    def stop(path):
        raise app_main.DataDirError("stop here")

    monkeypatch.setattr(app_main, "ensure_writable", stop)
    with caplog.at_level(logging.INFO), __import__("pytest").raises(SystemExit):
        app_main.run()
    assert f"v{__version__}" in caplog.text
