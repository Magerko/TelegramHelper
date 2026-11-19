"""Hybrid message search: SQLite FTS5 (always available) fused with vector search (when the
chat was indexed and an LLM key exists) by reciprocal rank fusion."""
from __future__ import annotations

import logging
import re
from dataclasses import dataclass

from sqlalchemy.exc import OperationalError

from src.core.llm_errors import report_llm_error
from src.core.vector_store import vector_store
from src.db.models import Message, User
from src.db.repo import fetch_messages_by_keys, fts_search, like_search, list_contacts
from src.db.session import get_session
from src.llm.base import LLMProvider


logger = logging.getLogger(__name__)

RRF_K = 60
_CJK = re.compile(r"[぀-ヿ㐀-䶿一-鿿가-힯]")

Key = tuple[int, int]  # (peer_id, message_id)


@dataclass
class SearchHit:
    peer_id: int
    message_id: int
    peer_name: str | None
    text: str
    score: float
    sources: tuple[str, ...]


def reciprocal_rank_fusion(rankings: dict[str, list[Key]], *, k: int = RRF_K) -> dict[Key, float]:
    """Each ranking is an ordered list of keys (best first). A key gets 1/(k+rank) from every list it is in."""
    fused: dict[Key, float] = {}
    for keys in rankings.values():
        for rank, key in enumerate(keys, start=1):
            fused[key] = fused.get(key, 0.0) + 1.0 / (k + rank)
    return fused


def _body(m: Message) -> str:
    return (m.transcript or m.text or m.extracted_text or "").strip()


async def hybrid_search(
    owner: User,
    provider: LLMProvider | None,
    query: str,
    *,
    limit: int = 8,
    pool: int = 30,
) -> list[SearchHit]:
    rankings: dict[str, list[Key]] = {}
    vec_text: dict[Key, tuple[str, str | None]] = {}

    async with get_session() as session:
        try:
            fts_hits = await fts_search(session, owner.id, query, limit=pool)
        except OperationalError:
            # a query FTS5 cannot parse must not take the whole search down; other sources still answer
            logger.warning("FTS5 rejected the query, continuing without full-text results")
            await session.rollback()
            fts_hits = []
        rankings["fts"] = [(h.peer_id, h.message_id) for h in fts_hits]
        if _CJK.search(query):
            like_hits = await like_search(session, owner.id, query, limit=pool)
            rankings["like"] = [(m.peer_id, m.message_id) for m in like_hits]
        contacts = await list_contacts(session, owner, include_bots=True, include_archived=True)
    names = {c.peer_id: c.display_name for c in contacts}
    hidden = {c.peer_id for c in contacts if c.is_archived} if owner.settings.ignore_archived else set()

    if provider is not None:
        try:
            vec = await provider.embed(query)
            for h in await vector_store.search(
                user_id=owner.id, embedding=vec, limit=pool, signature=getattr(provider, "embed_signature", None),
            ):
                vec_text[(h.peer_id, h.message_id)] = (h.text, h.peer_name)
            rankings["vector"] = list(vec_text)
        except Exception as exc:
            # full-text results are still useful; the owner hears about a broken model name separately
            logger.exception("vector search failed, falling back to full-text only")
            await report_llm_error(exc)

    rankings = {name: [k for k in keys if k[0] not in hidden] for name, keys in rankings.items()}
    fused = reciprocal_rank_fusion(rankings)
    top = sorted(fused, key=lambda key: fused[key], reverse=True)[:limit]

    async with get_session() as session:
        messages = await fetch_messages_by_keys(session, owner.id, top)

    hits: list[SearchHit] = []
    for key in top:
        m = messages.get(key)
        body = _body(m) if m is not None else vec_text.get(key, ("", None))[0]
        peer_name = names.get(key[0]) or vec_text.get(key, ("", None))[1]
        sources = tuple(name for name, keys in rankings.items() if key in keys)
        hits.append(SearchHit(key[0], key[1], peer_name, body, fused[key], sources))
    return hits
