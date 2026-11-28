"""Voice messages sent or forwarded to the control bot: the same limits as in chats, the file is deleted."""
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest

from src.bot.handlers import free_text
from src.config import settings
from src.core.media_safety import MAX_VOICE_BYTES, MAX_VOICE_SECONDS

MEDIA = Path(settings.data_dir) / "media" / "control_bot"


class State:
    async def get_state(self):
        return None


def _voice_message(mid, *, size=1000, duration=5, forwarded=False):
    downloads = []

    async def download(file_id, destination=None, **kw):
        Path(destination).write_bytes(b"OggS" * 10)
        downloads.append(destination)

    notice = SimpleNamespace(edit_text=AsyncMock())
    msg = SimpleNamespace(
        message_id=mid,
        voice=SimpleNamespace(file_id="F", file_unique_id=f"U{mid}", file_size=size, duration=duration),
        audio=None,
        from_user=SimpleNamespace(id=1),
        forward_origin=SimpleNamespace(type="user") if forwarded else None,
        bot=SimpleNamespace(download=download),
        answer=AsyncMock(return_value=notice),
    )
    return msg, downloads


@pytest.fixture
def routed(db, monkeypatch):
    seen = {"command": [], "forwarded": []}

    async def transcribe(path, **kw):
        assert path.exists()
        return "привет"

    async def process(text, *a, **k):
        seen["command"].append(text)

    async def summarize(text, *a, **k):
        seen["forwarded"].append(text)

    monkeypatch.setattr(free_text.transcription_service, "transcribe", transcribe)
    monkeypatch.setattr(free_text, "_process_text", process)
    monkeypatch.setattr(free_text, "_summarize_forwarded", summarize)
    return seen


async def test_owner_and_forwarded_voice_files_are_deleted_after_recognition(routed):
    own, own_dl = _voice_message(1)
    fwd, fwd_dl = _voice_message(2, forwarded=True)

    await free_text.free_voice(own, State(), None, "ru")
    await free_text.free_voice(fwd, State(), None, "ru")

    assert own_dl and fwd_dl
    assert routed == {"command": ["привет"], "forwarded": ["привет"]}
    assert list(MEDIA.glob("*")) == []


async def test_voice_over_the_limits_is_not_downloaded(routed):
    for mid, size, duration in ((3, MAX_VOICE_BYTES + 1, 5), (4, 1000, MAX_VOICE_SECONDS + 1)):
        msg, downloads = _voice_message(mid, size=size, duration=duration, forwarded=True)
        await free_text.free_voice(msg, State(), None, "ru")
        assert downloads == []
        assert "25" in msg.answer.await_args.args[0]
    assert routed == {"command": [], "forwarded": []}


async def test_a_failed_recognition_leaves_no_file(routed, monkeypatch):
    async def boom(path, **kw):
        raise RuntimeError("no whisper")

    monkeypatch.setattr(free_text.transcription_service, "transcribe", boom)
    msg, downloads = _voice_message(5)
    await free_text.free_voice(msg, State(), None, "ru")
    assert downloads and list(MEDIA.glob("*")) == []
