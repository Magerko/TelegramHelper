from datetime import datetime, timedelta

from src.db.models import AutoReplyLog
from src.db.repo import get_or_create_user
from src.db.session import get_session
from src.userbot.auto_reply import _recently_replied, effective_cooldown


def test_effective_cooldown_clamps_and_defaults():
    assert effective_cooldown(None) == 30
    assert effective_cooldown(0) == 1
    assert effective_cooldown(-5) == 1
    assert effective_cooldown(15) == 15


async def _log(user_id: int, peer_id: int, minutes_ago: int) -> None:
    async with get_session() as session:
        session.add(AutoReplyLog(
            user_id=user_id, peer_id=peer_id, reply_text="x",
            created_at=datetime.utcnow() - timedelta(minutes=minutes_ago),
        ))


async def test_cooldown_comes_from_setting(db):
    async with get_session() as session:
        owner = await get_or_create_user(session, 1)
    await _log(owner.id, peer_id=10, minutes_ago=20)

    # the same log entry is inside a 30 minute window but outside a 5 minute one
    assert await _recently_replied(owner.id, 10, 30) is True
    assert await _recently_replied(owner.id, 10, 5) is False
    assert await _recently_replied(owner.id, 11, 30) is False
