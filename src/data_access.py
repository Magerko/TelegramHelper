import logging
import os
import uuid
from pathlib import Path


logger = logging.getLogger(__name__)


class DataDirError(RuntimeError):
    """The data directory cannot be written to. The text is meant for the owner."""


def _ids() -> tuple[str, str]:
    uid = getattr(os, "getuid", None)
    gid = getattr(os, "getgid", None)
    return (str(uid()) if uid else "?", str(gid()) if gid else "?")


def ensure_writable(data_dir: Path) -> None:
    """Fails early and clearly: later the same problem shows up as a bare PermissionError
    while the key is written, or as "unable to open database file"."""
    probe = data_dir / f".write-test-{uuid.uuid4().hex}"
    try:
        data_dir.mkdir(parents=True, exist_ok=True)
        probe.write_bytes(b"")
        probe.unlink()
        return
    except OSError as exc:
        reason = exc
    uid, gid = _ids()
    try:
        st = data_dir.stat()
        owner = f"uid={st.st_uid} gid={st.st_gid}"
    except OSError:
        owner = "unknown"
    raise DataDirError(
        f"Cannot write to the data directory {data_dir} ({reason}). "
        f"The process runs as uid={uid} gid={gid}, the directory belongs to {owner}. "
        f"Fix: run `sudo chown -R {uid}:{gid} data` on the host, in the project folder, "
        "or start as root again (remove APP_UID and APP_GID from .env)."
    )
