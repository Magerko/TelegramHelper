import html

from aiogram import Router
from aiogram.filters import Command, CommandObject
from aiogram.types import Message

from src.bot.filters import OwnerOnly
from src.core.contact_resolver import resolve
from src.core.style_profile import update_style_profile_for_contact
from src.db.repo import get_or_create_user
from src.db.session import get_session
from src.i18n import t
from src.llm.router import build_provider
from src.userbot.manager import UserbotManager


router = Router(name="style_cmd")
router.message.filter(OwnerOnly())


@router.message(Command("style"))
async def cmd_style(message: Message, command: CommandObject, userbot_manager: UserbotManager, lang: str) -> None:
    client = userbot_manager.get_client(message.from_user.id)
    if client is None:
        await message.answer(t("common.need_login", lang))
        return
    query = (command.args or "").strip()
    if not query:
        await message.answer(t("style.usage", lang))
        return

    async with get_session() as session:
        owner = await get_or_create_user(session, message.from_user.id)
        provider = await build_provider(session, owner)

    if provider is None:
        await message.answer(t("common.no_llm_key", lang))
        return

    candidates = await resolve(client, owner, query)
    if not candidates:
        await message.answer(t("style.not_found", lang))
        return
    target = candidates[0]
    profile = await update_style_profile_for_contact(provider, message.from_user.id, target.peer_id)
    if not profile:
        await message.answer(t("style.not_enough", lang, name=html.escape(target.label())))
        return

    short = ", ".join(f"{k}: {v}" for k, v in list(profile.items())[:5] if isinstance(v, (str, int)))
    await message.answer(t("style.done", lang, name=html.escape(target.label()), short=html.escape(short)))
