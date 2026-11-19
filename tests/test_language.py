import sqlite3
from unittest.mock import AsyncMock

import pytest
from sqlalchemy import create_engine, text

from src.bot.commands import COMMANDS, commands_for, register_commands
from src.db.repo import get_or_create_user
from src.db.session import _add_missing_columns, get_session
from src.i18n import SUPPORTED, get_lang, resolve_lang


def test_legacy_database_keeps_russian_and_gains_new_columns(tmp_path):
    path = tmp_path / "old.db"
    con = sqlite3.connect(path)
    con.executescript(
        """
        CREATE TABLE user_settings (user_id INTEGER PRIMARY KEY, auto_reply_mode VARCHAR(8));
        CREATE TABLE contacts (id INTEGER PRIMARY KEY, display_name TEXT);
        INSERT INTO user_settings VALUES (1, 'smart');
        INSERT INTO contacts VALUES (1, 'Ann');
        """
    )
    con.commit()
    con.close()

    eng = create_engine(f"sqlite:///{path.as_posix()}")
    with eng.begin() as conn:
        _add_missing_columns(conn)
        _add_missing_columns(conn)  # idempotent
        row = conn.execute(text("SELECT language, auto_reply_smart_scope, auto_reply_mode FROM user_settings")).one()
        allowed = conn.execute(text("SELECT smart_reply_allowed FROM contacts")).scalar_one()
    assert tuple(row) == ("ru", "contacts", "smart")  # data is untouched, old users stay Russian
    assert allowed == 0


async def test_new_user_takes_telegram_language_once(db):
    assert await resolve_lang(1, "uk-UA") == "uk"
    assert await resolve_lang(1, "de") == "uk"  # stored value wins afterwards
    assert await get_lang(1) == "uk"


async def test_unsupported_language_code_falls_back_to_english(db):
    assert await resolve_lang(1, "de") == "en"
    assert await resolve_lang(1, None) == "en"


async def test_existing_row_with_ru_is_not_overwritten(db):
    async with get_session() as session:
        user = await get_or_create_user(session, 1)
        user.settings.language = "ru"
    assert await resolve_lang(1, "en") == "ru"


def test_command_menu_is_complete_for_each_language():
    for lang in SUPPORTED:
        cmds = commands_for(lang)
        assert [c.command for c in cmds] == list(COMMANDS)
        assert all(1 <= len(c.description) <= 256 for c in cmds)


async def test_register_commands_sets_default_and_per_language_lists():
    bot = AsyncMock()
    await register_commands(bot)
    langs = [c.kwargs.get("language_code") for c in bot.set_my_commands.call_args_list]
    assert langs == [None, *SUPPORTED]
