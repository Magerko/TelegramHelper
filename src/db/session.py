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
# Хранит rowid = messages.id. Текст индексируется со свёрнутой «ё»: unicode61 не считает её буквой «е»,
# а в запросе (repo._fts_query_for) сворачивается так же.
_FTS_COLUMNS = ("text", "transcript", "extracted_text", "sender_name")


def _fold(expr: str) -> str:
    return f"replace(replace({expr}, 'ё', 'е'), 'Ё', 'Е')"


def _cols(prefix: str) -> str:
    return ", ".join(_fold(f"{prefix}.{c}") for c in _FTS_COLUMNS)


_COLS = ", ".join(_FTS_COLUMNS)

_FTS_TRIGGERS = ("messages_fts_ai", "messages_fts_ad", "messages_fts_au")

_FTS_SETUP = [
    f"""
    CREATE VIRTUAL TABLE IF NOT EXISTS messages_fts USING fts5(
        {_COLS},
        content='messages',
        content_rowid='id',
        tokenize='unicode61 remove_diacritics 2'
    );
    """,
    f"""
    CREATE TRIGGER messages_fts_ai AFTER INSERT ON messages BEGIN
        INSERT INTO messages_fts(rowid, {_COLS})
        VALUES (new.id, {_cols("new")});
    END;
    """,
    f"""
    CREATE TRIGGER messages_fts_ad AFTER DELETE ON messages BEGIN
        INSERT INTO messages_fts(messages_fts, rowid, {_COLS})
        VALUES('delete', old.id, {_cols("old")});
    END;
    """,
    # Only content columns re-trigger FTS: flag updates (indexed_in_vector) must not rewrite the index.
    f"""
    CREATE TRIGGER messages_fts_au
    AFTER UPDATE OF {_COLS} ON messages BEGIN
        INSERT INTO messages_fts(messages_fts, rowid, {_COLS})
        VALUES('delete', old.id, {_cols("old")});
        INSERT INTO messages_fts(rowid, {_COLS})
        VALUES (new.id, {_cols("new")});
    END;
    """,
]

_FTS_FOLD_VERSION = "1"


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
    ("user_settings", "auto_reply_daily_per_peer", "INTEGER NOT NULL DEFAULT 3"),
    ("user_settings", "auto_reply_daily_total", "INTEGER NOT NULL DEFAULT 30"),
    # actions made before this column have no nonce, so their old buttons never match
    ("pending_actions", "nonce", "VARCHAR(32) NOT NULL DEFAULT ''"),
    ("messages", "transcript_failures", "INTEGER NOT NULL DEFAULT 0"),
]


def _add_missing_columns(sync_conn) -> None:
    for table, column, ddl in _NEW_COLUMNS:
        existing = {row[1] for row in sync_conn.execute(text(f"PRAGMA table_info({table})"))}
        if existing and column not in existing:  # no table at all: create_all makes it with every column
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
        # triggers are always recreated: older versions fired on any UPDATE and did not fold "ё"
        for trigger in _FTS_TRIGGERS:
            await conn.execute(text(f"DROP TRIGGER IF EXISTS {trigger}"))
        for stmt in _FTS_SETUP:
            await conn.execute(text(stmt))
        await conn.run_sync(_add_missing_columns)
    await _rebuild_fts_if_needed()
    await purge_bot_chat()
    await _clear_legacy_default_text()
    await _retry_failed_transcripts()


async def _rebuild_fts_if_needed() -> None:
    """Rows indexed before the fold was introduced still hold "ё"; reindex them once."""
    # The index now holds folded text, unlike its content table, so the stock FTS5 maintenance commands
    # are wrong for it: 'integrity-check' reports "database disk image is malformed" on a healthy base,
    # and 'rebuild' would index the raw text again and break "е"/"ё" search. Re-run this function
    # (delete the fts_fold key from app_meta and restart) instead of 'rebuild'.
    if await get_meta("fts_fold") == _FTS_FOLD_VERSION:
        return
    async with engine.begin() as conn:
        await conn.execute(text("INSERT INTO messages_fts(messages_fts) VALUES('delete-all')"))
        await conn.execute(text(
            f"INSERT INTO messages_fts(rowid, {_COLS}) SELECT id, {_cols('messages')} FROM messages"
        ))
    await set_meta("fts_fold", _FTS_FOLD_VERSION)


async def _clear_legacy_default_text() -> None:
    """The old default was stored as Russian text for everybody; an empty value now follows the interface language."""
    async with engine.begin() as conn:
        await conn.execute(
            text("UPDATE user_settings SET auto_reply_text = '' WHERE auto_reply_text = :legacy"),
            {"legacy": "Сейчас не у телефона, отвечу как только смогу."},
        )


async def _retry_failed_transcripts() -> None:
    """An earlier build stored "" (never transcribe) after any failure, a missing API key included.
    Which of those markers were permanent is not recorded, so all of them are cleared once: a needless
    retry costs one download, a wrong marker loses the transcript for good."""
    if await get_meta("transcript_markers_reset") == "1":
        return
    async with engine.begin() as conn:
        await conn.execute(text(
            "UPDATE messages SET transcript = NULL WHERE transcript = '' AND kind IN ('voice', 'video_note')"
        ))
    await set_meta("transcript_markers_reset", "1")


async def purge_bot_chat() -> int:
    """The chat with the control bot holds API keys and 2FA passwords typed by the owner in plain text.
    The mirror no longer stores it; this removes what older versions saved (once)."""
    if await get_meta("bot_chat_purged") == "1":
        return 0
    bot_id = control_bot_id()
    if bot_id is None:
        return 0  # the token gives no bot id: try again on the next start, with a fixed token
    async with engine.begin() as conn:
        result = await conn.execute(text("DELETE FROM messages WHERE peer_id = :p"), {"p": bot_id})
    await set_meta("bot_chat_purged", "1")
    return result.rowcount or 0


def control_bot_id() -> int | None:
    head = settings.bot_token.split(":", 1)[0]
    return int(head) if head.isdigit() else None


@asynccontextmanager
async def get_session() -> AsyncIterator[AsyncSession]:
    async with SessionLocal() as session:
        try:
            yield session
            await session.commit()
        except Exception:
            await session.rollback()
            raise
