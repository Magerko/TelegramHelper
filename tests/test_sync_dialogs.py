import asyncio
import time
from datetime import datetime
from types import SimpleNamespace

from sqlalchemy import select
from telethon.tl.types import User as TgUser

from src.db.models import Contact
from src.db.repo import get_or_create_user, upsert_message
from src.db.session import get_session
from src.userbot.dialogs import sync_dialogs


class SlowClient:
    """iter_dialogs that pauses between pages, like network round trips and FloodWait."""

    def __init__(self):
        self.pages_done = asyncio.Event()

    async def iter_dialogs(self, limit=None, archived=False):
        if archived:
            yield SimpleNamespace(entity=TgUser(id=3, first_name="Old", bot=False), archived=True)
            self.pages_done.set()
            return
        yield SimpleNamespace(entity=TgUser(id=1, first_name="Ann", bot=False), archived=False)
        await asyncio.sleep(1.0)
        yield SimpleNamespace(entity=TgUser(id=2, first_name="Botty", bot=True), archived=False)


async def test_the_mirror_can_write_while_dialogs_are_being_paged(db):
    async with get_session() as session:
        owner = await get_or_create_user(session, 1)
    client = SlowClient()
    sync = asyncio.create_task(sync_dialogs(client, owner))
    await asyncio.sleep(0.3)  # the first page is in, the second is still on the wire

    started = time.monotonic()
    async with get_session() as session:
        await upsert_message(session, user_id=owner.id, peer_id=9, message_id=1, sender_id=9, sender_name="B",
                             is_outgoing=False, date=datetime(2026, 1, 1), kind="text", text="hi")
    assert time.monotonic() - started < 0.5  # used to wait for the whole sync (or fail after busy_timeout)
    assert not sync.done()

    stats = await sync
    assert stats == {"users": 1, "bots": 1, "chats": 0, "channels": 0, "archived": 1}
    async with get_session() as session:
        names = {c.display_name for c in (await session.execute(select(Contact))).scalars()}
    assert names == {"Ann", "Botty", "Old"}
