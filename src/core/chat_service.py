import logging
from datetime import datetime
from pathlib import Path

from telethon import TelegramClient
from telethon.tl.custom import Message as TgMessage

from sqlalchemy import select

from src.config import settings as app_settings
from src.core.documents import extract_text
from src.core.media_safety import (
    TRANSCRIBED_KINDS,
    document_suffix,
    media_suffix,
    media_target,
    too_big,
)
from src.core.transcription import transcription_service
from src.db.models import Message, User, UserSettings
from src.db.repo import (
    fetch_chat_messages,
    get_api_key,
    get_or_create_user,
    upsert_message,
)
from src.db.session import control_bot_id, get_session


logger = logging.getLogger(__name__)


def _media_dir(owner_telegram_id: int) -> Path:
    path = app_settings.data_dir / "media" / str(owner_telegram_id)
    path.mkdir(parents=True, exist_ok=True)
    return path


def _classify(msg: TgMessage) -> str:
    if msg.voice:
        return "voice"
    if getattr(msg, "video_note", None):
        return "video_note"
    if msg.audio:
        return "audio"
    if msg.document:
        return "document"
    if msg.photo:
        return "photo"
    if msg.text:
        return "text"
    return "other"


def _peer_id_from_message(msg: TgMessage) -> int:
    """Возвращает каноничный peer_id чата."""
    chat = msg.chat
    if chat is not None:
        return chat.id
    return msg.peer_id.user_id if hasattr(msg.peer_id, "user_id") else msg.chat_id


async def _sender_label(msg: TgMessage) -> str | None:
    sender = await msg.get_sender() if msg.sender_id else None
    if sender is None:
        return None
    parts = [getattr(sender, "first_name", None), getattr(sender, "last_name", None)]
    name = " ".join(p for p in parts if p).strip()
    if name:
        return name
    return getattr(sender, "username", None) or str(sender.id)


async def _has_transcript(owner_id: int, peer_id: int, message_id: int) -> bool:
    """True when a transcript (or the "" marker of a failed attempt) is already stored."""
    async with get_session() as session:
        result = await session.execute(
            select(Message.transcript).where(
                Message.user_id == owner_id, Message.peer_id == peer_id, Message.message_id == message_id,
            )
        )
        row = result.first()
        return row is not None and row[0] is not None


async def _transcribe_media(
    msg: TgMessage,
    kind: str,
    peer_id: int,
    media_root: Path,
    *,
    openai_key: str | None,
    mode: str,
) -> str:
    """Returns the transcript, or "" when the message cannot or should not be transcribed.
    "" is stored so that the same file is not downloaded again on every request."""
    file = getattr(msg, "file", None)
    if too_big(kind, getattr(file, "size", None), getattr(file, "duration", None)):
        logger.info("skipping transcription of message %s: too big or too long", msg.id)
        return ""
    target = None
    try:
        target = media_target(media_root, peer_id, msg.id, media_suffix(kind))
        await msg.download_media(file=str(target))
        file_id = str(getattr(file, "id", None) or f"{peer_id}:{msg.id}")
        return (await transcription_service.transcribe(
            target, file_id=file_id, mode=mode, openai_key=openai_key,
        )) or ""
    except Exception:
        logger.exception("transcription failed for msg %s", msg.id)
        return ""
    finally:
        if target is not None:
            target.unlink(missing_ok=True)


async def _process_one(
    client: TelegramClient,
    owner: User,
    msg: TgMessage,
    *,
    media_root: Path,
    transcribe: bool,
    parse_docs: bool,
    openai_key: str | None,
    transcription_mode: str,
) -> None:
    kind = _classify(msg)
    peer_id = _peer_id_from_message(msg)
    if peer_id == control_bot_id():
        return
    sender_name = await _sender_label(msg)
    text = msg.text or msg.message or None
    transcript: str | None = None
    extracted: str | None = None

    if kind in TRANSCRIBED_KINDS and transcribe and not await _has_transcript(owner.id, peer_id, msg.id):
        transcript = await _transcribe_media(
            msg, kind, peer_id, media_root, openai_key=openai_key, mode=transcription_mode,
        )

    elif kind == "document" and parse_docs:
        suffix = document_suffix(getattr(msg.file, "name", None))
        if suffix and not too_big(kind, getattr(msg.file, "size", None), None):
            target = None
            try:
                target = media_target(media_root, peer_id, msg.id, suffix)
                await msg.download_media(file=str(target))
                extracted = await extract_text(target)
            except Exception:
                logger.exception("doc parse failed for msg %s", msg.id)
            finally:
                if target is not None:
                    target.unlink(missing_ok=True)

    async with get_session() as session:
        await upsert_message(
            session,
            user_id=owner.id,
            peer_id=peer_id,
            message_id=msg.id,
            sender_id=msg.sender_id,
            sender_name=sender_name,
            is_outgoing=bool(msg.out),
            date=msg.date.replace(tzinfo=None) if msg.date else datetime.utcnow(),
            kind=kind,
            text=text,
            transcript=transcript,
            media_path=None,
            extracted_text=extracted,
        )


async def _last_cached_message_id(owner_id: int, peer_id: int) -> int:
    async with get_session() as session:
        result = await session.execute(
            select(Message.message_id)
            .where(Message.user_id == owner_id, Message.peer_id == peer_id)
            .order_by(Message.message_id.desc())
            .limit(1)
        )
        row = result.scalar_one_or_none()
        return int(row or 0)


async def _cached_count(owner_id: int, peer_id: int) -> int:
    from sqlalchemy import func
    async with get_session() as session:
        result = await session.execute(
            select(func.count())
            .select_from(Message)
            .where(Message.user_id == owner_id, Message.peer_id == peer_id)
        )
        return int(result.scalar_one() or 0)


async def load_chat(
    client: TelegramClient,
    owner_telegram_id: int,
    peer_id: int,
    *,
    limit: int = 50,
    transcribe: bool = True,
    parse_docs: bool = False,
    incremental: bool = True,
) -> list[Message]:
    # incremental: если в БД достаточно сообщений, тянем только новее последнего
    async with get_session() as session:
        owner = await get_or_create_user(session, owner_telegram_id)
        s: UserSettings = owner.settings
        openai_key = await get_api_key(session, owner, "openai")
        transcription_mode = s.transcription_mode

    media_root = _media_dir(owner_telegram_id)
    entity = await client.get_entity(peer_id)

    iter_kwargs = {"limit": limit}
    if incremental:
        cached_total = await _cached_count(owner.id, peer_id)
        if cached_total >= limit:
            last_id = await _last_cached_message_id(owner.id, peer_id)
            if last_id:
                iter_kwargs = {"min_id": last_id, "limit": None}

    async for msg in client.iter_messages(entity, **iter_kwargs):
        await _process_one(
            client,
            owner,
            msg,
            media_root=media_root,
            transcribe=transcribe,
            parse_docs=parse_docs,
            openai_key=openai_key,
            transcription_mode=transcription_mode,
        )

    if transcribe:
        await _backfill_transcripts(
            client, owner.id, peer_id,
            limit=limit, media_root=media_root,
            openai_key=openai_key, transcription_mode=transcription_mode,
        )

    async with get_session() as session:
        owner = await get_or_create_user(session, owner_telegram_id)
        return await fetch_chat_messages(session, owner, peer_id, limit=limit)


async def _backfill_transcripts(
    client: TelegramClient,
    owner_id: int,
    peer_id: int,
    *,
    limit: int,
    media_root: Path,
    openai_key: str | None,
    transcription_mode: str,
) -> None:
    # mirror кладёт voice/audio без transcript — здесь догоняем транскрипцию ленически
    async with get_session() as session:
        result = await session.execute(
            select(Message)
            .where(
                Message.user_id == owner_id,
                Message.peer_id == peer_id,
                Message.kind.in_(TRANSCRIBED_KINDS),
                Message.transcript.is_(None),
            )
            .order_by(Message.date.desc())
            .limit(limit)
        )
        pending = list(result.scalars().all())

    if not pending:
        return

    for m in pending:
        try:
            tg_msg = await client.get_messages(peer_id, ids=m.message_id)
        except Exception:
            logger.exception("backfill: could not fetch msg %s in peer %s", m.message_id, peer_id)
            continue
        if tg_msg is None:
            continue
        transcript = await _transcribe_media(
            tg_msg, m.kind, peer_id, media_root, openai_key=openai_key, mode=transcription_mode,
        )
        async with get_session() as session:
            await upsert_message(
                session,
                user_id=owner_id, peer_id=peer_id, message_id=m.message_id,
                sender_id=m.sender_id, sender_name=m.sender_name,
                is_outgoing=m.is_outgoing, date=m.date,
                kind=m.kind, text=m.text,
                transcript=transcript,
                media_path=None,
                extracted_text=m.extracted_text,
            )


def message_to_text(m: Message) -> str:
    """Превращает Message в строку для LLM-промта."""
    body = m.transcript or m.text or m.extracted_text or f"[{m.kind}]"
    who = "Я" if m.is_outgoing else (m.sender_name or "Они")
    when = m.date.strftime("%Y-%m-%d %H:%M")
    return f"[{when}] {who}: {body}"


def messages_to_transcript(messages: list[Message]) -> str:
    return "\n".join(message_to_text(m) for m in messages)
