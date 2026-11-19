"""/smart_allow и /smart_deny — явный список людей, которым разрешён умный авто-ответ."""
from aiogram import Router
from aiogram.filters import Command, CommandObject
from aiogram.types import Message

from src.bot.filters import OwnerOnly
from src.core.contact_resolver import resolve
from src.db.repo import get_contact, get_or_create_user
from src.db.session import get_session
from src.i18n import t
from src.userbot.manager import UserbotManager


router = Router(name="smart_reply")
router.message.filter(OwnerOnly())


async def _set_allowed(message: Message, command: CommandObject, manager: UserbotManager, lang: str, value: bool) -> None:
    client = manager.get_client(message.from_user.id)
    if client is None:
        await message.answer(t("common.need_login", lang))
        return
    query = (command.args or "").strip()
    if not query:
        await message.answer(t("smart.usage_allow" if value else "smart.usage_deny", lang))
        return
    async with get_session() as session:
        owner = await get_or_create_user(session, message.from_user.id)
    candidates = await resolve(client, owner, query)
    if not candidates:
        await message.answer(t("smart.not_found", lang))
        return
    target = candidates[0]
    async with get_session() as session:
        owner = await get_or_create_user(session, message.from_user.id)
        contact = await get_contact(session, owner, target.peer_id)
        if contact is None:
            await message.answer(t("smart.not_found", lang))
            return
        contact.smart_reply_allowed = value
    await message.answer(t("smart.allowed" if value else "smart.denied", lang, name=target.label()))


@router.message(Command("smart_allow"))
async def cmd_smart_allow(message: Message, command: CommandObject, userbot_manager: UserbotManager, lang: str) -> None:
    await _set_allowed(message, command, userbot_manager, lang, True)


@router.message(Command("smart_deny"))
async def cmd_smart_deny(message: Message, command: CommandObject, userbot_manager: UserbotManager, lang: str) -> None:
    await _set_allowed(message, command, userbot_manager, lang, False)
