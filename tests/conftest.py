import os
import tempfile
from pathlib import Path

from cryptography.fernet import Fernet

# Settings are read at import time, so the environment has to be prepared first.
_TMP = Path(tempfile.mkdtemp(prefix="tghelper-tests-"))
os.environ["BOT_TOKEN"] = "123:test"
os.environ["OWNER_TELEGRAM_ID"] = "1"
os.environ["ENCRYPTION_KEY"] = Fernet.generate_key().decode()
os.environ["DATA_DIR"] = str(_TMP)
os.environ["DATABASE_URL"] = f"sqlite+aiosqlite:///{(_TMP / 'test.db').as_posix()}"

import pytest_asyncio  # noqa: E402
from sqlalchemy import text  # noqa: E402

from src.db.models import Base  # noqa: E402
from src.db.session import engine, init_db  # noqa: E402


@pytest_asyncio.fixture
async def db():
    async with engine.begin() as conn:
        await conn.execute(text("DROP TABLE IF EXISTS messages_fts"))
        await conn.run_sync(Base.metadata.drop_all)
        await conn.execute(text("DROP TABLE IF EXISTS app_meta"))
    await init_db()
    yield
