"""Индексация сообщений в Qdrant — запускается командой /index."""
import logging

from sqlalchemy import select, update

from src.core.vector_store import VectorPoint, vector_store
from src.db.models import Contact, Message, User
from src.db.session import get_session
from src.llm.base import LLMProvider
from src.llm.errors import ModelUnavailableError


logger = logging.getLogger(__name__)


def _msg_text_for_embed(m: Message) -> str:
    body = m.transcript or m.text or m.extracted_text or ""
    return body.strip()


async def index_chat(
    provider: LLMProvider,
    user: User,
    contact: Contact,
    *,
    batch_limit: int = 200,
) -> int:
    indexed = 0
    while True:
        async with get_session() as session:
            result = await session.execute(
                select(Message)
                .where(
                    Message.user_id == user.id,
                    Message.peer_id == contact.peer_id,
                    Message.indexed_in_vector.is_(False),
                )
                .order_by(Message.date.asc())
                .limit(batch_limit)
            )
            batch = list(result.scalars().all())

        if not batch:
            break

        # empty messages need no vector but must still be marked, or they come back every run
        ids_done = [m.id for m in batch if not _msg_text_for_embed(m)]
        todo = [(m, _msg_text_for_embed(m)) for m in batch if _msg_text_for_embed(m)]

        if todo:
            try:
                vectors = await provider.embed_many([text for _, text in todo])
            except ModelUnavailableError:
                raise
            except Exception:
                # leave the flags alone: the next /index retries these messages
                logger.exception("embedding batch failed for peer %s", contact.peer_id)
                break
            if len(vectors) != len(todo):
                logger.error("provider returned %d vectors for %d texts", len(vectors), len(todo))
                break
            await vector_store.upsert_many(signature=getattr(provider, "embed_signature", None), points=[
                VectorPoint(
                    user_id=user.id,
                    peer_id=contact.peer_id,
                    peer_name=contact.display_name,
                    message_id=m.message_id,
                    text=text[:2000],
                    date_iso=m.date.isoformat() if m.date else None,
                    embedding=vec,
                )
                for (m, text), vec in zip(todo, vectors)
            ])
            ids_done.extend(m.id for m, _ in todo)
            indexed += len(todo)

        if ids_done:
            async with get_session() as session:
                await session.execute(
                    update(Message)
                    .where(Message.id.in_(ids_done))
                    .values(indexed_in_vector=True)
                )

        if len(batch) < batch_limit:
            break

    return indexed
