from datetime import datetime
from pathlib import Path
from types import SimpleNamespace

import pytest
from sqlalchemy import select

from src.core import chat_service
from src.core.media_safety import MAX_VOICE_BYTES, document_suffix, media_target, too_big
from src.db.models import Message
from src.db.repo import get_or_create_user, upsert_message
from src.db.session import get_session


@pytest.mark.parametrize("name", [
    "..\\..\\..\\requirements.txt", "../../../etc/passwd.txt", "a/b\\c/..\\..\\x.pdf", "C:\\Windows\\win.ini.log",
])
def test_hostile_file_names_never_reach_the_path(tmp_path, name):
    root = tmp_path / "data" / "media" / "1"
    root.mkdir(parents=True)
    suffix = document_suffix(name)
    assert suffix in {".txt", ".pdf", ".log"}
    target = media_target(root, 555, 42, suffix)
    assert target.parent == root.resolve()
    assert target.name == f"555_42{suffix}"


def test_unknown_suffix_and_traversal_in_suffix_are_rejected(tmp_path):
    assert document_suffix("virus.exe") is None
    assert document_suffix("noext") is None
    assert document_suffix(None) is None
    with pytest.raises(ValueError):
        media_target(tmp_path, 1, 2, "/../evil")
    with pytest.raises(ValueError):
        media_target(tmp_path, 1, 2, ".exe")


def test_size_and_duration_limits():
    assert not too_big("voice", 1_000_000, 60)
    assert too_big("voice", MAX_VOICE_BYTES + 1, 60)
    assert too_big("video_note", 1000, 99999)
    assert too_big("document", 50 * 1024 * 1024, None)


class FakeMsg:
    def __init__(self, size=1000, duration=10, msg_id=7):
        self.id = msg_id
        self.file = SimpleNamespace(size=size, duration=duration, id="fid", name=None)
        self.downloaded: list[Path] = []

    async def download_media(self, file):
        p = Path(file)
        p.write_bytes(b"x")
        self.downloaded.append(p)


async def test_file_is_deleted_after_recognition_and_only_permanent_failures_are_marked(tmp_path, monkeypatch):
    async def ok(path, **kw):
        assert path.exists()
        return "hello"

    monkeypatch.setattr(chat_service.transcription_service, "transcribe", ok)
    assert (await chat_service._transcribe_media(FakeMsg(), "voice", 5, tmp_path, openai_key=None, mode="local")).transcript == "hello"
    assert list(tmp_path.iterdir()) == []

    async def boom(path, **kw):
        raise RuntimeError("no whisper")

    monkeypatch.setattr(chat_service.transcription_service, "transcribe", boom)
    assert (await chat_service._transcribe_media(FakeMsg(), "voice", 5, tmp_path, openai_key=None, mode="local")).file_failed
    assert list(tmp_path.iterdir()) == []  # a failed attempt leaves nothing behind

    huge = FakeMsg(size=MAX_VOICE_BYTES + 1)
    assert (await chat_service._transcribe_media(huge, "voice", 5, tmp_path, openai_key=None, mode="local")).transcript == ""
    assert huge.downloaded == []  # never downloaded


async def test_reseeing_a_message_keeps_transcript_and_marker(db):
    async with get_session() as session:
        owner = await get_or_create_user(session, 1)
        kw = dict(user_id=owner.id, peer_id=5, message_id=1, sender_id=1, sender_name="x", is_outgoing=False,
                  date=datetime(2026, 1, 1), kind="voice", text=None)
        await upsert_message(session, transcript="", **kw)
        await upsert_message(session, transcript=None, **kw)
    assert await chat_service._has_transcript(owner.id, 5, 1) is True
    async with get_session() as session:
        assert (await session.execute(select(Message.transcript))).scalar_one() == ""
