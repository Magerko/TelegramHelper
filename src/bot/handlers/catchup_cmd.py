"""Killer #4: /catchup <контакт> — где мы остановились + черновик ответа."""
import html

from aiogram import Router
from aiogram.filters import Command, CommandObject
from aiogram.types import Message

from src.bot.filters import OwnerOnly
from src.bot.handlers.chat_cmd import _actions_keyboard, _candidates_keyboard
from src.core.contact_resolver import resolve
from src.db.repo import get_or_create_user
from src.db.session import get_session
from src.i18n import t
from src.userbot.manager import UserbotManager


router = Router(name="catchup")
router.message.filter(OwnerOnly())


@router.message(Command("catchup"))
async def cmd_catchup(message: Message, command: CommandObject, userbot_manager: UserbotManager, lang: str) -> None:
    client = userbot_manager.get_client(message.from_user.id)
    if client is None:
        await message.answer(t("common.need_login", lang))
        return
    query = (command.args or "").strip()
    if not query:
        await message.answer(t("catchup.usage", lang))
        return
    async with get_session() as session:
        owner = await get_or_create_user(session, message.from_user.id)
    candidates = await resolve(client, owner, query)
    if not candidates:
        await message.answer(t("search.not_found_contact", lang))
        return
    if len(candidates) == 1 or candidates[0].score >= 90:
        # сразу catchup-кнопка через тот же chat:catchup
        await message.answer(
            t("catchup.selected", lang, name=html.escape(candidates[0].label())),
            reply_markup=_actions_keyboard(candidates[0].peer_id, lang),
        )
        return
    await message.answer(
        t("catchup.which", lang),
        reply_markup=_candidates_keyboard("pick", candidates, lang),
    )
