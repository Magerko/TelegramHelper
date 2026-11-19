"""Rules for files that come from other people: where they may be written and how big they may be."""
from __future__ import annotations

from pathlib import Path

MAX_VOICE_BYTES = 25 * 1024 * 1024
MAX_VOICE_SECONDS = 15 * 60
MAX_DOCUMENT_BYTES = 10 * 1024 * 1024

# The only kinds that are transcribed: voice notes and round videos, not music or podcasts.
TRANSCRIBED_KINDS = ("voice", "video_note")

DOCUMENT_SUFFIXES = frozenset({
    ".txt", ".md", ".markdown", ".csv", ".log", ".json", ".yaml", ".yml", ".pdf", ".docx",
})
_MEDIA_SUFFIX = {"voice": ".ogg", "video_note": ".mp4"}


def document_suffix(filename: str | None) -> str | None:
    """Suffix of a sender-chosen file name if it is on the whitelist. The rest of the name is never used."""
    if not filename:
        return None
    # take everything after the last dot of the last path-like piece, whatever separators the sender used
    leaf = filename.replace("\\", "/").rsplit("/", 1)[-1]
    suffix = Path(leaf).suffix.lower()
    return suffix if suffix in DOCUMENT_SUFFIXES else None


def media_suffix(kind: str) -> str:
    return _MEDIA_SUFFIX.get(kind, ".bin")


def media_target(media_root: Path, peer_id: int, message_id: int, suffix: str) -> Path:
    """<root>/<peer>_<msg><suffix>, guaranteed to stay inside media_root."""
    if suffix not in DOCUMENT_SUFFIXES and suffix not in _MEDIA_SUFFIX.values() and suffix != ".bin":
        raise ValueError(f"suffix {suffix!r} is not allowed")
    root = media_root.resolve()
    target = (root / f"{int(peer_id)}_{int(message_id)}{suffix}").resolve()
    if not target.is_relative_to(root):
        raise ValueError("media path escapes the media directory")
    return target


def too_big(kind: str, size: int | None, duration: float | None) -> bool:
    if kind in TRANSCRIBED_KINDS:
        return bool((size or 0) > MAX_VOICE_BYTES or (duration or 0) > MAX_VOICE_SECONDS)
    return bool((size or 0) > MAX_DOCUMENT_BYTES)
