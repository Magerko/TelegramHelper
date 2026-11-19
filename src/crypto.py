import logging
import os
import sqlite3
from functools import lru_cache
from pathlib import Path

from cryptography.fernet import Fernet, InvalidToken
from sqlalchemy.engine import make_url

from src.config import settings
from src.i18n import normalize, t


logger = logging.getLogger(__name__)

KEY_FILE_NAME = "encryption.key"


class EncryptionKeyError(RuntimeError):
    """The key is missing or wrong while encrypted data exists. The text is meant for the owner."""


class DecryptionError(ValueError):
    """Saved secrets cannot be read with the current key."""


def database_state(database_url: str) -> tuple[bool, str]:
    """(does the database already hold encrypted secrets, interface language of its owner).
    Read with plain sqlite3 because this runs before the engine and before any key exists."""
    try:
        url = make_url(database_url)
        if not url.drivername.startswith("sqlite") or not url.database:
            return False, "en"
        path = Path(url.database)
        if not path.exists():
            return False, "en"
        con = sqlite3.connect(f"file:{path.as_posix()}?mode=ro", uri=True)
        try:
            tables = {r[0] for r in con.execute("SELECT name FROM sqlite_master WHERE type = 'table'")}
            present = any(
                name in tables and con.execute(f"SELECT 1 FROM {name} LIMIT 1").fetchone() is not None
                for name in ("api_keys", "telegram_sessions")
            )
            lang = "en"
            if "user_settings" in tables and "language" in {r[1] for r in con.execute("PRAGMA table_info(user_settings)")}:
                row = con.execute("SELECT language FROM user_settings WHERE language != '' LIMIT 1").fetchone()
                lang = normalize(row[0]) if row and normalize(row[0]) else "en"
            return present, lang
        finally:
            con.close()
    except Exception:
        logger.exception("could not inspect the database for saved secrets")
        return False, "en"


def load_or_create_key(
    configured: str,
    data_dir: Path,
    *,
    secrets_present: bool = False,
    lang: str = "en",
) -> str:
    """ENCRYPTION_KEY from .env always wins, so existing installations keep working untouched.
    Without it the key lives in data/encryption.key: created once on first start, then reused.
    A new key is never invented when the database already holds secrets: they would become unreadable."""
    configured = (configured or "").strip()
    path = data_dir / KEY_FILE_NAME

    if configured:
        _validate(configured, "ENCRYPTION_KEY", secrets_present, lang)
        if path.exists():
            try:
                if path.read_text(encoding="ascii").strip() != configured:
                    logger.warning(
                        "ENCRYPTION_KEY in .env differs from %s; .env wins. Check which one encrypted your data.", path,
                    )
            except OSError:
                pass
        return configured

    if path.exists():
        key = path.read_text(encoding="ascii").strip()
        _validate(key, str(path), secrets_present, lang)
        return key

    if secrets_present:
        raise EncryptionKeyError(t("key.missing_with_secrets", lang, path=path))

    key = Fernet.generate_key().decode()
    tmp = path.with_suffix(".tmp")
    tmp.write_text(key, encoding="ascii")
    try:
        os.chmod(tmp, 0o600)
    except OSError:
        pass  # not supported everywhere (e.g. some Windows setups)
    os.replace(tmp, path)
    logger.warning(
        "ENCRYPTION_KEY was not set: generated a new key and saved it to %s. "
        "Back this file up separately from the database: without it saved sessions and API keys cannot be read.",
        path,
    )
    return key


def _validate(key: str, source: str, secrets_present: bool, lang: str) -> None:
    try:
        Fernet(key.encode())
    except Exception as exc:
        # with saved secrets, "delete it and let the bot create a new one" would destroy access to them
        raise EncryptionKeyError(
            t("key.invalid_with_secrets" if secrets_present else "key.invalid", lang, source=source)
        ) from exc


def _resolve_key() -> str:
    present, lang = database_state(settings.database_url)
    return load_or_create_key(settings.encryption_key, settings.data_dir, secrets_present=present, lang=lang)


@lru_cache(maxsize=1)
def _fernet() -> Fernet:
    return Fernet(_resolve_key().encode())


def ensure_key() -> None:
    """Called at start-up so that a missing key stops the bot with a clear message, not deep in a handler."""
    _fernet()


def encrypt(plaintext: str) -> str:
    return _fernet().encrypt(plaintext.encode()).decode()


def decrypt(ciphertext: str) -> str:
    try:
        return _fernet().decrypt(ciphertext.encode()).decode()
    except InvalidToken as exc:
        raise DecryptionError("saved data cannot be decrypted: wrong key or damaged data") from exc
