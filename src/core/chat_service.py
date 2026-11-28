import logging
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path

from telethon import TelegramClient
from telethon.tl.custom import Message as TgMessage

from sqlalchemy import select, update

from src.config import settings as app_settings
from src.core.documents import extract_text
from src.core.media_safety import (
    TRANSCRIBED_KINDS,
    document_suffix,
    media_suffix,
    media_target,
    too_big,
)
from src.core.transcription import TranscriptionUnavailable, transcription_service
from src.db.models import Message, User, UserSettings
from src.db.repo import (
    fetch_chat_messages,
    get_api_key,
    get_or_create_user,
    upsert_message,
)
from src.db.session import control_bot_id, get_session


logger = logging.getLogger(__name__)

# a file that fails this many times in a row stops being retried (and stops being downloaded again)
TRANSCRIBE_ATTEMPTS = 3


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
    """True when a transcript (or the "" marker of a message that will never be transcribed) is stored."""
    async with get_session() as session:
        result = await session.execute(
            select(Message.transcript).where(
                Message.user_id == owner_id, Message.peer_id == peer_id, Message.message_id == message_id,
            )
        )
        row = result.first()
        return row is not None and row[0] is not None


@dataclass
class TranscribeOutcome:
    transcript: str | None = None  # "" = never transcribe this message; None = nothing stored yet
    unavailable: bool = False  # the service is down: stop the pass, do not count it against the file
    file_failed: bool = False  # this file could not be read: count it, go on to the next message


class TranscriptionPass:
    """One load_chat run. After the service turns out to be unavailable (no API key yet, no Whisper model,
    network) the rest of the run does not try again: every attempt would download a file for nothing."""

    def __init__(self) -> None:
        self.failed = False
        self.tried: set[int] = set()  # messages already attempted, so the backfill does not count them twice


async def _transcribe_media(
    msg: TgMessage,
    kind: str,
    peer_id: int,
    media_root: Path,
    *,
    openai_key: str | None,
    mode: str,
) -> TranscribeOutcome:
    """Transcript "" in the outcome: the message will never be transcribed (too big, too long, nothing
    recognised), so the file is not downloaded again. A failure is either "unavailable" (missing key or
    model, network, API refusal: a later backfill tries again) or "file_failed" (the decoder or the
    recogniser choked on this file: counted, see _register_file_failure)."""
    file = getattr(msg, "file", None)
    if too_big(kind, getattr(file, "size", None), getattr(file, "duration", None)):
        logger.info("skipping transcription of message %s: too big or too long", msg.id)
        return TranscribeOutcome("")
    target = None
    try:
        target = media_target(media_root, peer_id, msg.id, media_suffix(kind))
        await msg.download_media(file=str(target))
        file_id = str(getattr(file, "id", None) or f"{peer_id}:{msg.id}")
        text = await transcription_service.transcribe(
            target, file_id=file_id, mode=mode, openai_key=openai_key,
        )
        return TranscribeOutcome(text or "")
    except TranscriptionUnavailable:
        logger.exception("transcription is unavailable (message %s), will retry later", msg.id)
        return TranscribeOutcome(unavailable=True)
    except Exception:
        logger.exception("transcription failed for msg %s, will retry later", msg.id)
        return TranscribeOutcome(file_failed=True)
    finally:
        if target is not None:
            target.unlink(missing_ok=True)


async def _register_file_failure(owner_id: int, peer_id: int, message_id: int) -> None:
    """Counts one more failure on this message; the third in a row marks it "" so it stops blocking the rest."""
    same = (Message.user_id == owner_id, Message.peer_id == peer_id, Message.message_id == message_id)
    async with get_session() as session:
        await session.execute(
            update(Message).where(*same).values(transcript_failures=Message.transcript_failures + 1)
        )
        failures = (await session.execute(select(Message.transcript_failures).where(*same))).scalar_one_or_none() or 0
        if failures >= TRANSCRIBE_ATTEMPTS:
            logger.warning("message %s in peer %s failed %d times, it will not be transcribed", message_id, peer_id, failures)
            await session.execute(
                update(Message).where(*same, Message.transcript.is_(None)).values(transcript="")
            )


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
    transcription_pass: TranscriptionPass | None = None,
) -> None:
    kind = _classify(msg)
    peer_id = _peer_id_from_message(msg)
    if peer_id == control_bot_id():
        return
    sender_name = await _sender_label(msg)
    text = msg.text or msg.message or None
    transcript: str | None = None
    extracted: str | None = None
    file_failed = False

    retry_later = transcription_pass is not None and transcription_pass.failed
    if (
        kind in TRANSCRIBED_KINDS and transcribe and not retry_later
        and not await _has_transcript(owner.id, peer_id, msg.id)
    ):
        outcome = await _transcribe_media(
            msg, kind, peer_id, media_root, openai_key=openai_key, mode=transcription_mode,
        )
        transcript = outcome.transcript
        file_failed = outcome.file_failed
        if transcription_pass is not None:
            transcription_pass.tried.add(msg.id)
            transcription_pass.failed = transcription_pass.failed or outcome.unavailable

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
    if file_failed:
        await _register_file_failure(owner.id, peer_id, msg.id)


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

    run = TranscriptionPass()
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
            transcription_pass=run,
        )

    if transcribe and not run.failed:
        await _backfill_transcripts(
            client, owner.id, peer_id,
            limit=limit, media_root=media_root,
            openai_key=openai_key, transcription_mode=transcription_mode, skip_ids=run.tried,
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
    skip_ids: frozenset[int] | set[int] = frozenset(),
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
        if m.message_id in skip_ids:
            continue
        try:
            tg_msg = await client.get_messages(peer_id, ids=m.message_id)
        except Exception:
            logger.exception("backfill: could not fetch msg %s in peer %s", m.message_id, peer_id)
            continue
        if tg_msg is None:
            continue
        outcome = await _transcribe_media(
            tg_msg, m.kind, peer_id, media_root, openai_key=openai_key, mode=transcription_mode,
        )
        if outcome.unavailable:
            # the service itself is down: leave the rest NULL for the next backfill
            logger.warning("backfill stopped, transcription is unavailable (peer %s)", peer_id)
            return
        if outcome.file_failed:
            await _register_file_failure(owner_id, peer_id, m.message_id)
            continue
        transcript = outcome.transcript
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
