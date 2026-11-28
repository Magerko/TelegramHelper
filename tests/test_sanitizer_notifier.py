import logging
from unittest.mock import AsyncMock

import pytest

from src.core.news import build_news_digest
from src.core.notifier import Notifier
from src.core.text_sanitizer import sanitize_html
from src.db.repo import get_or_create_user, upsert_contact
from src.db.session import get_session


def test_links_with_a_replaced_caption_show_their_real_address():
    out = sanitize_html('Итог: <a href="https://evil.example/login">Открыть документ Google</a>')
    assert "<a" not in out
    assert "Открыть документ Google (https://evil.example/login)" in out


@pytest.mark.parametrize("href", ["tg://resolve?domain=scam", "javascript:alert(1)", "https://t.me/other/9", ""])
def test_only_whitelisted_links_stay_clickable(href):
    out = sanitize_html(f'<a href="{href}">x</a>', allowed_links={"https://t.me/ch/5"})
    assert "<a" not in out


def test_a_whitelisted_post_link_stays_clickable():
    out = sanitize_html('<a href="https://t.me/ch/5">пост</a>', allowed_links={"https://t.me/ch/5"})
    assert out == '<a href="https://t.me/ch/5">пост</a>'


@pytest.mark.parametrize("raw,expected", [
    ("AT&T and R&D", "AT&amp;T and R&amp;D"),
    ("x < y and 3 <5", "x &lt; y and 3 &lt;5"),
    ("<3 love", "&lt;3 love"),
    ("5 &gt; 3 &amp; 2", "5 &gt; 3 &amp; 2"),
    ("<b>unclosed", "<b>unclosed</b>"),
    ("</i>stray <b>bold <i>both</b>", "stray <b>bold <i>both</i></b>"),
    ("<script>alert(1)</script>", "alert(1)"),
])
def test_text_is_escaped_and_tags_are_balanced(raw, expected):
    assert sanitize_html(raw) == expected


class FakeBot:
    def __init__(self, fail_html=True, fail_all=False):
        self.calls = []
        self.fail_html, self.fail_all = fail_html, fail_all

    async def send_message(self, chat_id, text, parse_mode=None):
        self.calls.append((text, parse_mode))
        if self.fail_all or (self.fail_html and parse_mode == "HTML"):
            raise RuntimeError("Bad Request: can't parse entities")


async def test_a_markup_error_is_retried_as_plain_text_without_logging_the_message(caplog):
    notifier = Notifier()
    bot = FakeBot()
    notifier.attach(bot)
    secret = "Мой секретный текст <b>c a&b"

    with caplog.at_level(logging.DEBUG):
        await notifier.notify(secret)

    assert [mode for _, mode in bot.calls] == ["HTML", None]
    assert "<b>" not in bot.calls[1][0] and "секретный" in bot.calls[1][0]
    assert "секретный" not in caplog.text


async def test_a_failed_plain_retry_and_an_unattached_notifier_do_not_leak_text_into_logs(caplog):
    notifier = Notifier()
    with caplog.at_level(logging.DEBUG):
        await notifier.notify("приватное сообщение собеседника")  # not attached
        notifier.attach(FakeBot(fail_all=True))
        await notifier.notify("приватное сообщение собеседника")
    assert "приватное" not in caplog.text
    assert "Failed to notify owner" in caplog.text


class FakeClient:
    async def get_entity(self, peer_id):
        return peer_id

    async def iter_messages(self, entity, limit=None):
        from datetime import datetime, timezone
        from types import SimpleNamespace
        yield SimpleNamespace(id=5, date=datetime.now(timezone.utc),
                              text="A long enough post about artificial intelligence agents", message=None)


class LinkyProvider:
    name = "x"

    async def embed_many(self, texts):
        return [[1.0, 0.0] for _ in texts]

    async def chat(self, messages, *, heavy=False):
        return ('<a href="https://t.me/ainews/5">real</a> <a href="https://t.me/ainews/6">invented</a> '
                '<a href="https://evil.example">fake</a>')


async def test_news_digest_keeps_only_links_to_posts_it_was_given(db):
    async with get_session() as session:
        owner = await get_or_create_user(session, 1)
        await upsert_contact(session, owner, peer_id=7, peer_kind="channel", display_name="AI", username="ainews")
    text = await build_news_digest(FakeClient(), 1, "AI", hours=24, only_marked_sources=False,
                                   provider_override=LinkyProvider())
    assert '<a href="https://t.me/ainews/5">real</a>' in text
    assert "<a" in text and text.count("<a ") == 1
    assert "invented (https://t.me/ainews/6)" in text and "fake (https://evil.example)" in text


@pytest.mark.parametrize("raw,expected", [
    ("x<y and a>b", "x&lt;y and a&gt;b"),  # looks like a tag, is text
    ("Ответь <имя>, что <дата> подходит", "Ответь &lt;имя&gt;, что &lt;дата&gt; подходит"),
    ("x &unknown; y", "x &amp;unknown; y"),  # the ";" stays
    ("x &#0; y", "x &amp;#0; y"),
    ("x &#xD800; y", "x &amp;#xD800; y"),
    ("x &#99999999; y", "x &amp;#99999999; y"),
    ("x &#65; &#x42;", "x &#65; &#x42;"),  # valid references pass as they are
    ("<span>a</span><font color=red>b</font>", "ab"),  # real HTML tags are still dropped
])
def test_text_that_looks_like_markup_is_kept(raw, expected):
    assert sanitize_html(raw) == expected


def test_a_fake_tag_cannot_smuggle_a_link():
    out = sanitize_html('<y href="https://evil.example">x</y>', allowed_links={"https://evil.example"})
    assert "<a" not in out and "&lt;y href=" in out
