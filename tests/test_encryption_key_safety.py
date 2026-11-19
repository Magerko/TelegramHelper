import logging
import sqlite3
from datetime import datetime

import pytest
from cryptography.fernet import Fernet

from src import crypto
from src.crypto import KEY_FILE_NAME, DecryptionError, EncryptionKeyError, database_state, load_or_create_key
from src.db.repo import get_or_create_user, save_telegram_session, upsert_api_key
from src.db.session import get_session
from src.userbot.manager import UserbotManager


def make_db(path, *, secrets: bool, language: str | None = None):
    con = sqlite3.connect(path)
    con.executescript("""
        CREATE TABLE api_keys (id INTEGER PRIMARY KEY, key_enc TEXT);
        CREATE TABLE telegram_sessions (user_id INTEGER PRIMARY KEY, session_string_enc TEXT);
        CREATE TABLE user_settings (user_id INTEGER PRIMARY KEY, language TEXT);
    """)
    if secrets:
        con.execute("INSERT INTO api_keys(key_enc) VALUES ('gAAAA...')")
    if language:
        con.execute("INSERT INTO user_settings VALUES (1, ?)", (language,))
    con.commit()
    con.close()


def test_database_state_sees_secrets_and_the_owners_language(tmp_path):
    db = tmp_path / "app.db"
    make_db(db, secrets=True, language="uk")
    assert database_state(f"sqlite+aiosqlite:///{db.as_posix()}") == (True, "uk")
    make_db(tmp_path / "empty.db", secrets=False)
    assert database_state(f"sqlite+aiosqlite:///{(tmp_path / 'empty.db').as_posix()}") == (False, "en")
    assert database_state(f"sqlite+aiosqlite:///{(tmp_path / 'missing.db').as_posix()}") == (False, "en")
    assert database_state("postgresql://x/y") == (False, "en")


@pytest.mark.parametrize("lang,word", [("en", "STOP"), ("ru", "СТОП"), ("uk", "СТОП"), ("zh", "停止")])
def test_no_new_key_is_invented_when_secrets_exist(tmp_path, lang, word):
    with pytest.raises(EncryptionKeyError) as err:
        load_or_create_key("", tmp_path, secrets_present=True, lang=lang)
    assert word in str(err.value)
    assert not (tmp_path / KEY_FILE_NAME).exists()  # nothing was created


def test_a_broken_key_with_secrets_does_not_advise_deleting_it(tmp_path):
    (tmp_path / KEY_FILE_NAME).write_text("garbage")
    with pytest.raises(EncryptionKeyError) as err:
        load_or_create_key("", tmp_path, secrets_present=True)
    assert "Do NOT delete" in str(err.value)
    assert (tmp_path / KEY_FILE_NAME).read_text() == "garbage"  # untouched
    # without any secrets the old advice is still fine
    with pytest.raises(EncryptionKeyError) as err2:
        load_or_create_key("", tmp_path, secrets_present=False)
    assert "Remove it" in str(err2.value)


def test_differing_keys_in_env_and_file_are_reported_without_printing_them(tmp_path, caplog):
    env_key, file_key = Fernet.generate_key().decode(), Fernet.generate_key().decode()
    (tmp_path / KEY_FILE_NAME).write_text(file_key)
    with caplog.at_level(logging.WARNING):
        assert load_or_create_key(env_key, tmp_path) == env_key
    assert "differs" in caplog.text
    assert env_key not in caplog.text and file_key not in caplog.text
    caplog.clear()
    (tmp_path / KEY_FILE_NAME).write_text(env_key)
    with caplog.at_level(logging.WARNING):
        load_or_create_key(env_key, tmp_path)
    assert caplog.text == ""


async def test_restore_all_survives_a_wrong_key_with_one_clear_message(db, monkeypatch, caplog):
    async with get_session() as session:
        owner = await get_or_create_user(session, 1)
        await save_telegram_session(session, owner, api_id=1, api_hash="h" * 32, session_string="s",
                                    phone="1", account_label="a")
    # the key changes between runs
    crypto._fernet.cache_clear()
    monkeypatch.setattr(crypto, "_resolve_key", lambda: Fernet.generate_key().decode())
    try:
        with caplog.at_level(logging.ERROR):
            await UserbotManager().restore_all()  # must not raise
    finally:
        crypto._fernet.cache_clear()
    assert "cannot be decrypted" in caplog.text
    assert "h" * 32 not in caplog.text


async def test_decrypting_with_the_wrong_key_raises_a_specific_error(db, monkeypatch):
    async with get_session() as session:
        owner = await get_or_create_user(session, 1)
        await upsert_api_key(session, owner, "openai", "sk-secret")
    crypto._fernet.cache_clear()
    monkeypatch.setattr(crypto, "_resolve_key", lambda: Fernet.generate_key().decode())
    try:
        from src.db.repo import get_api_key
        async with get_session() as session:
            with pytest.raises(DecryptionError):
                await get_api_key(session, owner, "openai")
    finally:
        crypto._fernet.cache_clear()
