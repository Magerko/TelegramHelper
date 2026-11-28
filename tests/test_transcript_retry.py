"""A transcription that failed for a reason that may go away (no key yet, no model, network) is retried later;
only a message that will never be transcribed gets the "" marker."""
from datetime import datetime
from pathlib import Path
from types import SimpleNamespace

from sqlalchemy import select, text

from src.core import chat_service
from src.core.media_safety import MAX_VOICE_BYTES
from src.core.transcription import TranscriptionUnavailable
from src.db.models import Message
from src.db.repo import get_or_create_user, upsert_message
from src.db.session import engine, get_session, init_db

PEER = 555


class Voice:
    def __init__(self, mid, size=1000):
        self.id = mid
        self.out = False
        self.text = self.message = ""
        self.sender_id = 9
        self.date = datetime(2026, 1, 1)
        self.chat = SimpleNamespace(id=PEER)
        self.voice = True
        self.video_note = self.audio = self.document = self.photo = None
        self.file = SimpleNamespace(name=None, size=size, duration=10, id=f"fid{mid}")
        self.downloads = 0

    async def get_sender(self):
        return SimpleNamespace(id=9, first_name="S", last_name=None, username=None)

    async def download_media(self, file):
        Path(file).write_bytes(b"x")
        self.downloads += 1


class Client:
    def __init__(self, msgs):
        self.msgs = {m.id: m for m in msgs}

    async def get_messages(self, peer, ids):
        return self.msgs.get(ids)


async def _owner():
    async with get_session() as session:
        return await get_or_create_user(session, 1)


async def _store_untranscribed(owner, msgs):
    async with get_session() as session:
        for m in msgs:  # the mirror stores voices without a transcript
            await upsert_message(session, user_id=owner.id, peer_id=PEER, message_id=m.id, sender_id=9,
                                 sender_name="S", is_outgoing=False, date=datetime(2026, 2, 1, 0, m.id),
                                 kind="voice", text=None)


async def _transcripts():
    async with get_session() as session:
        rows = await session.execute(
            select(Message.message_id, Message.transcript).where(Message.peer_id == PEER).order_by(Message.message_id)
        )
        return dict(rows.all())


async def _backfill(client, owner, tmp_path, key=None):
    await chat_service._backfill_transcripts(client, owner.id, PEER, limit=50, media_root=tmp_path,
                                             openai_key=key, transcription_mode="api")


async def test_a_missing_key_leaves_voices_pending_and_they_are_transcribed_once_it_is_added(db, tmp_path, monkeypatch):
    owner = await _owner()
    voices = [Voice(i) for i in (1, 2, 3)]
    await _store_untranscribed(owner, voices)

    async def no_key(path, **kw):
        raise TranscriptionUnavailable("OpenAI API key required for transcription mode='api'")

    monkeypatch.setattr(chat_service.transcription_service, "transcribe", no_key)
    await _backfill(Client(voices), owner, tmp_path)

    assert await _transcripts() == {1: None, 2: None, 3: None}
    assert sum(v.downloads for v in voices) == 1  # stopped at the first failure instead of hammering

    async def works(path, **kw):
        return "теперь работает"

    monkeypatch.setattr(chat_service.transcription_service, "transcribe", works)
    await _backfill(Client(voices), owner, tmp_path, key="sk-new")

    assert await _transcripts() == {1: "теперь работает", 2: "теперь работает", 3: "теперь работает"}
    assert list(tmp_path.iterdir()) == []


async def test_permanent_reasons_are_still_marked(db, tmp_path, monkeypatch):
    owner = await _owner()
    huge, silent = Voice(1, size=MAX_VOICE_BYTES + 1), Voice(2)
    await _store_untranscribed(owner, [huge, silent])

    async def nothing_heard(path, **kw):
        return ""

    monkeypatch.setattr(chat_service.transcription_service, "transcribe", nothing_heard)
    await _backfill(Client([huge, silent]), owner, tmp_path)

    assert await _transcripts() == {1: "", 2: ""}
    assert huge.downloads == 0


async def test_load_chat_stops_trying_after_the_first_failure_in_a_run(db, tmp_path, monkeypatch):
    owner = await _owner()
    voices = [Voice(i) for i in (1, 2, 3)]
    calls = []

    async def broken(path, **kw):
        calls.append(path.name)
        raise TranscriptionUnavailable("whisper model is not downloaded")

    monkeypatch.setattr(chat_service.transcription_service, "transcribe", broken)
    run = chat_service.TranscriptionPass()
    for v in voices:
        await chat_service._process_one(None, owner, v, media_root=tmp_path, transcribe=True, parse_docs=False,
                                        openai_key=None, transcription_mode="local", transcription_pass=run)

    assert len(calls) == 1 and run.failed
    assert await _transcripts() == {1: None, 2: None, 3: None}  # all stored, all still pending


async def test_markers_left_by_the_old_build_are_cleared_once(db):
    owner = await _owner()
    async with get_session() as session:
        common = dict(user_id=owner.id, peer_id=PEER, sender_id=9, sender_name="S", is_outgoing=False,
                      date=datetime(2026, 1, 1), text=None)
        await upsert_message(session, message_id=1, kind="voice", transcript="", **common)
        await upsert_message(session, message_id=2, kind="video_note", transcript="", **common)
        await upsert_message(session, message_id=3, kind="voice", transcript="готово", **common)
        await upsert_message(session, message_id=4, kind="audio", transcript="", **common)
    async with engine.begin() as conn:
        await conn.execute(text("DELETE FROM app_meta WHERE key = 'transcript_markers_reset'"))

    await init_db()
    assert await _transcripts() == {1: None, 2: None, 3: "готово", 4: ""}

    async with get_session() as session:  # a new, real marker survives the next start
        await upsert_message(session, message_id=1, kind="voice", transcript="", **common)
    await init_db()
    assert (await _transcripts())[1] == ""


async def _failures():
    async with get_session() as session:
        rows = await session.execute(
            select(Message.message_id, Message.transcript_failures).where(Message.peer_id == PEER).order_by(Message.message_id)
        )
        return dict(rows.all())


async def test_a_file_that_never_reads_is_given_up_after_three_attempts_and_blocks_nobody(db, tmp_path, monkeypatch):
    owner = await _owner()
    voices = [Voice(i) for i in (1, 2, 3, 9)]
    await _store_untranscribed(owner, voices)
    attempts = []

    async def one_bad_file(path, file_id=None, **kw):
        attempts.append(file_id)
        if file_id == "fid9":
            raise RuntimeError("corrupt ogg")
        return f"ok {file_id}"

    monkeypatch.setattr(chat_service.transcription_service, "transcribe", one_bad_file)
    client = Client(voices)
    await _backfill(client, owner, tmp_path)
    assert await _transcripts() == {1: "ok fid1", 2: "ok fid2", 3: "ok fid3", 9: None}
    assert (await _failures())[9] == 1

    await _backfill(client, owner, tmp_path)
    assert (await _transcripts())[9] is None and (await _failures())[9] == 2
    await _backfill(client, owner, tmp_path)
    assert (await _transcripts())[9] == ""

    attempts.clear()
    await _backfill(client, owner, tmp_path)
    assert attempts == []  # marked: not downloaded or recognised again
    assert list(tmp_path.iterdir()) == []


async def test_an_unavailable_service_does_not_count_against_the_file(db, tmp_path, monkeypatch):
    owner = await _owner()
    voices = [Voice(1)]
    await _store_untranscribed(owner, voices)

    async def down(path, **kw):
        raise TranscriptionUnavailable("network")

    monkeypatch.setattr(chat_service.transcription_service, "transcribe", down)
    for _ in range(5):
        await _backfill(Client(voices), owner, tmp_path)
    assert await _transcripts() == {1: None} and await _failures() == {1: 0}


async def test_load_chat_run_goes_on_after_a_bad_file_and_counts_it_once(db, tmp_path, monkeypatch):
    owner = await _owner()
    voices = [Voice(i) for i in (1, 2, 3)]
    calls = []

    async def second_is_bad(path, file_id=None, **kw):
        calls.append(file_id)
        if file_id == "fid2":
            raise RuntimeError("corrupt")
        return "ok"

    monkeypatch.setattr(chat_service.transcription_service, "transcribe", second_is_bad)
    run = chat_service.TranscriptionPass()
    for v in voices:
        await chat_service._process_one(None, owner, v, media_root=tmp_path, transcribe=True, parse_docs=False,
                                        openai_key=None, transcription_mode="local", transcription_pass=run)
    await chat_service._backfill_transcripts(Client(voices), owner.id, PEER, limit=50, media_root=tmp_path,
                                             openai_key=None, transcription_mode="local", skip_ids=run.tried)

    assert not run.failed
    assert calls == ["fid1", "fid2", "fid3"]
    assert await _transcripts() == {1: "ok", 2: None, 3: "ok"}
    assert (await _failures())[2] == 1
