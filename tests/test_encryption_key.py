import pytest
from cryptography.fernet import Fernet

from src.crypto import KEY_FILE_NAME, EncryptionKeyError, load_or_create_key


def test_configured_key_wins_and_no_file_is_written(tmp_path):
    key = Fernet.generate_key().decode()
    assert load_or_create_key(key, tmp_path) == key
    assert not (tmp_path / KEY_FILE_NAME).exists()


def test_existing_key_file_is_never_replaced_by_a_new_one(tmp_path):
    existing = Fernet.generate_key().decode()
    (tmp_path / KEY_FILE_NAME).write_text(existing)
    assert load_or_create_key("", tmp_path) == existing
    assert load_or_create_key("   ", tmp_path) == existing


def test_key_is_generated_once_and_reused(tmp_path):
    first = load_or_create_key("", tmp_path)
    assert (tmp_path / KEY_FILE_NAME).read_text().strip() == first
    assert load_or_create_key("", tmp_path) == first
    Fernet(first.encode())  # valid


def test_data_encrypted_with_generated_key_survives_a_restart(tmp_path):
    key = load_or_create_key("", tmp_path)
    token = Fernet(key.encode()).encrypt(b"secret")
    assert Fernet(load_or_create_key("", tmp_path).encode()).decrypt(token) == b"secret"


def test_garbage_key_is_reported_clearly(tmp_path):
    with pytest.raises(EncryptionKeyError, match="ENCRYPTION_KEY"):
        load_or_create_key("not-a-key", tmp_path)
