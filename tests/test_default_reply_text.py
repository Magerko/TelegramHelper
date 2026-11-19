import pytest
from sqlalchemy import text

from src.core.defaults import LEGACY_DEFAULT_TEXT, effective_auto_reply_text
from src.db.repo import get_or_create_user
from src.db.session import engine, get_session, init_db
from src.i18n import SUPPORTED, t
from tests.test_auto_reply_limits import FakeClient, FakeEvent
from src.userbot import auto_reply as ar


@pytest.mark.parametrize("lang", SUPPORTED)
def test_an_empty_setting_gives_the_default_in_the_interface_language(lang):
    assert effective_auto_reply_text("", lang) == t("auto_reply.default_text", lang)
    assert effective_auto_reply_text(None, lang) == t("auto_reply.default_text", lang)
    assert effective_auto_reply_text("  Скоро отвечу ", lang) == "Скоро отвечу"  # the owner's own text wins


def test_the_defaults_differ_between_languages():
    assert len({t("auto_reply.default_text", lang) for lang in SUPPORTED}) == 4
    assert t("auto_reply.default_text", "ru") == LEGACY_DEFAULT_TEXT


async def test_a_new_user_stores_no_language_specific_text(db):
    async with get_session() as session:
        owner = await get_or_create_user(session, 1)
    assert owner.settings.auto_reply_text == ""


async def test_the_legacy_russian_default_becomes_empty_and_custom_text_survives(db):
    async with get_session() as session:
        owner = await get_or_create_user(session, 1)
    async with engine.begin() as conn:
        await conn.execute(text("UPDATE user_settings SET auto_reply_text = :t"), {"t": LEGACY_DEFAULT_TEXT})
    await init_db()
    async with get_session() as session:
        owner = await get_or_create_user(session, 1)
    assert owner.settings.auto_reply_text == ""

    async with engine.begin() as conn:
        await conn.execute(text("UPDATE user_settings SET auto_reply_text = 'Я в отпуске'"))
    await init_db()
    async with get_session() as session:
        owner = await get_or_create_user(session, 1)
    assert owner.settings.auto_reply_text == "Я в отпуске"


@pytest.mark.parametrize("lang", ["en", "uk", "zh"])
async def test_the_sent_reply_follows_the_owners_language(db, lang):
    async with get_session() as session:
        owner = await get_or_create_user(session, 1)
        owner.settings.auto_reply_enabled = True
        owner.settings.language = lang
    sent = []
    await (await ar._make_handler(FakeClient(), 1))(FakeEvent(sent))
    assert sent == [t("auto_reply.default_text", lang)]
