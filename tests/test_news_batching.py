from datetime import datetime, timezone
from types import SimpleNamespace

from src.core.news import build_news_digest
from src.db.repo import get_or_create_user, upsert_contact
from src.db.session import get_session


class FakeClient:
    async def get_entity(self, peer_id):
        return peer_id

    async def iter_messages(self, entity, limit=None):
        for i in range(5):
            yield SimpleNamespace(
                id=i, date=datetime.now(timezone.utc),
                text=f"Post number {i} about artificial intelligence agents", message=None,
            )


class FakeProvider:
    name = "fake"

    def __init__(self):
        self.embed_many_sizes: list[int] = []
        self.embed_calls = 0

    async def embed(self, text):
        self.embed_calls += 1
        return [1.0, 0.0]

    async def embed_many(self, texts):
        self.embed_many_sizes.append(len(texts))
        return [[1.0, 0.0] for _ in texts]

    async def chat(self, messages, *, heavy=False):
        return "<b>digest</b>"


async def test_news_embeds_topic_and_posts_in_one_request(db):
    async with get_session() as session:
        owner = await get_or_create_user(session, 1)
        await upsert_contact(session, owner, peer_id=7, peer_kind="channel", display_name="AI news", username="ainews")
    provider = FakeProvider()

    text = await build_news_digest(FakeClient(), 1, "AI agents", hours=24, only_marked_sources=False,
                                   provider_override=provider)

    assert "digest" in text
    assert provider.embed_many_sizes == [6]  # topic + 5 posts
    assert provider.embed_calls == 0
