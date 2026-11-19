import logging
import os
from functools import lru_cache
from pathlib import Path

from cryptography.fernet import Fernet, InvalidToken

from src.config import settings


logger = logging.getLogger(__name__)

KEY_FILE_NAME = "encryption.key"


def load_or_create_key(configured: str, data_dir: Path) -> str:
    """ENCRYPTION_KEY from .env always wins, so existing installations keep working untouched.
    Without it the key lives in data/encryption.key: created once on first start, then reused."""
    configured = (configured or "").strip()
    if configured:
        _validate(configured, "ENCRYPTION_KEY")
        return configured

    path = data_dir / KEY_FILE_NAME
    if path.exists():
        key = path.read_text(encoding="ascii").strip()
        _validate(key, str(path))
        return key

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
        "Back this file up together with the database: without it saved sessions and API keys cannot be read.",
        path,
    )
    return key


def _validate(key: str, source: str) -> None:
    try:
        Fernet(key.encode())
    except Exception as exc:
        raise ValueError(
            f"{source} is not a valid Fernet key (32 url-safe base64 bytes). "
            "Remove it to let the bot generate one, or create a key with "
            "python -c \"from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())\""
        ) from exc


@lru_cache(maxsize=1)
def _fernet() -> Fernet:
    return Fernet(load_or_create_key(settings.encryption_key, settings.data_dir).encode())


def encrypt(plaintext: str) -> str:
    return _fernet().encrypt(plaintext.encode()).decode()


def decrypt(ciphertext: str) -> str:
    try:
        return _fernet().decrypt(ciphertext.encode()).decode()
    except InvalidToken as exc:
        raise ValueError("Не удалось расшифровать: неверный ключ или повреждённые данные") from exc
