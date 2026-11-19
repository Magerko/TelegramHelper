from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from sqlalchemy import event, text
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from src.config import settings
from src.db.models import Base


engine = create_async_engine(settings.database_url, future=True)


@event.listens_for(engine.sync_engine, "connect")
def _sqlite_pragmas(dbapi_connection, _record) -> None:
    # Background loops, the userbot mirror and the bot all write at once. WAL lets readers
    # work during a write and busy_timeout makes a writer wait instead of failing with "database is locked".
    cursor = dbapi_connection.cursor()
    try:
        cursor.execute("PRAGMA journal_mode=WAL")
        cursor.execute("PRAGMA busy_timeout=10000")
        cursor.execute("PRAGMA synchronous=NORMAL")
    finally:
        cursor.close()

SessionLocal = async_sessionmaker(engine, expire_on_commit=False, class_=AsyncSession)


# SQLite FTS5: virtual table + триггеры синхронизации с messages.
# Хранит rowid = messages.id.
_FTS_SETUP = [
    """
    CREATE VIRTUAL TABLE IF NOT EXISTS messages_fts USING fts5(
        text,
        transcript,
        extracted_text,
        sender_name,
        content='messages',
        content_rowid='id',
        tokenize='unicode61 remove_diacritics 2'
    );
    """,
    """
    CREATE TRIGGER IF NOT EXISTS messages_fts_ai AFTER INSERT ON messages BEGIN
        INSERT INTO messages_fts(rowid, text, transcript, extracted_text, sender_name)
        VALUES (new.id, new.text, new.transcript, new.extracted_text, new.sender_name);
    END;
    """,
    """
    CREATE TRIGGER IF NOT EXISTS messages_fts_ad AFTER DELETE ON messages BEGIN
        INSERT INTO messages_fts(messages_fts, rowid, text, transcript, extracted_text, sender_name)
        VALUES('delete', old.id, old.text, old.transcript, old.extracted_text, old.sender_name);
    END;
    """,
    # Only content columns re-trigger FTS: flag updates (indexed_in_vector) must not rewrite the index.
    """
    CREATE TRIGGER IF NOT EXISTS messages_fts_au
    AFTER UPDATE OF text, transcript, extracted_text, sender_name ON messages BEGIN
        INSERT INTO messages_fts(messages_fts, rowid, text, transcript, extracted_text, sender_name)
        VALUES('delete', old.id, old.text, old.transcript, old.extracted_text, old.sender_name);
        INSERT INTO messages_fts(rowid, text, transcript, extracted_text, sender_name)
        VALUES (new.id, new.text, new.transcript, new.extracted_text, new.sender_name);
    END;
    """,
]


_META_SETUP = """
CREATE TABLE IF NOT EXISTS app_meta (
    key TEXT PRIMARY KEY,
    value TEXT NOT NULL
)
"""

# create_all() never alters existing tables, so columns added after the first release
# are listed here and added with ALTER TABLE on startup.
# Existing users stay on Russian (the only language before this column existed); new rows get "".
_NEW_COLUMNS: list[tuple[str, str, str]] = [
    ("user_settings", "language", "VARCHAR(5) NOT NULL DEFAULT 'ru'"),
    ("user_settings", "auto_reply_smart_scope", "VARCHAR(12) NOT NULL DEFAULT 'contacts'"),
    ("contacts", "smart_reply_allowed", "BOOLEAN NOT NULL DEFAULT 0"),
]


def _add_missing_columns(sync_conn) -> None:
    for table, column, ddl in _NEW_COLUMNS:
        existing = {row[1] for row in sync_conn.execute(text(f"PRAGMA table_info({table})"))}
        if column not in existing:
            sync_conn.execute(text(f"ALTER TABLE {table} ADD COLUMN {column} {ddl}"))


async def get_meta(key: str) -> str | None:
    async with engine.connect() as conn:
        row = (await conn.execute(text("SELECT value FROM app_meta WHERE key = :k"), {"k": key})).first()
    return row[0] if row else None


async def set_meta(key: str, value: str) -> None:
    async with engine.begin() as conn:
        await conn.execute(
            text("INSERT INTO app_meta(key, value) VALUES (:k, :v) "
                 "ON CONFLICT(key) DO UPDATE SET value = excluded.value"),
            {"k": key, "v": value},
        )


async def reset_indexed_flags() -> int:
    """Marks every message as not yet embedded; returns how many were reset."""
    async with engine.begin() as conn:
        result = await conn.execute(text("UPDATE messages SET indexed_in_vector = 0 WHERE indexed_in_vector = 1"))
    return result.rowcount or 0


async def init_db() -> None:
    settings.data_dir  # триггерит создание директории
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
        await conn.execute(text(_META_SETUP))
        # the old trigger fired on any UPDATE; recreate it with a column list
        await conn.execute(text("DROP TRIGGER IF EXISTS messages_fts_au"))
        for stmt in _FTS_SETUP:
            await conn.execute(text(stmt))
        await conn.run_sync(_add_missing_columns)


@asynccontextmanager
async def get_session() -> AsyncIterator[AsyncSession]:
    async with SessionLocal() as session:
        try:
            yield session
            await session.commit()
        except Exception:
            await session.rollback()
            raise
