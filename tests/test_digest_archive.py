from datetime import datetime, timedelta

from src.core.digest import _gather_payload
from src.db.models import AutoReplyLog, Commitment
from src.db.repo import get_or_create_user, upsert_contact, upsert_message
from src.db.session import get_session


async def seed():
    async with get_session() as session:
        owner = await get_or_create_user(session, 1)
        await upsert_contact(session, owner, peer_id=1, peer_kind="user", display_name="Open chat", is_archived=False)
        await upsert_contact(session, owner, peer_id=2, peer_kind="user", display_name="Archived chat", is_archived=True)
        now = datetime.utcnow()
        for peer in (1, 2):
            await upsert_message(session, user_id=owner.id, peer_id=peer, message_id=1, sender_id=peer, sender_name=f"p{peer}",
                                 is_outgoing=False, date=now - timedelta(hours=1), kind="text", text="ping")
            session.add(Commitment(user_id=owner.id, peer_id=peer, direction="mine", text=f"task {peer}",
                                   deadline_at=now - timedelta(hours=1)))
            session.add(AutoReplyLog(user_id=owner.id, peer_id=peer, reply_text="x"))
    return owner


async def test_digest_skips_archived_chats_when_the_setting_is_on(db):
    owner = await seed()
    payload = await _gather_payload(owner)
    assert [w[0] for w in payload["waiting"]] == [1]
    assert [c.peer_id for c in payload["mine_hot"]] == [1]
    assert [a.peer_id for a in payload["autoreplies"]] == [1]


async def test_digest_includes_them_when_the_setting_is_off(db):
    owner = await seed()
    async with get_session() as session:
        owner = await get_or_create_user(session, 1)
        owner.settings.ignore_archived = False
    payload = await _gather_payload(owner)
    assert sorted(w[0] for w in payload["waiting"]) == [1, 2]
    assert sorted(c.peer_id for c in payload["mine_hot"]) == [1, 2]
