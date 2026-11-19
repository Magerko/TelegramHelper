import re

from aiogram import Router
from aiogram.filters import Command, CommandObject
from aiogram.types import Message

from src.bot.filters import OwnerOnly
from src.core.digest import build_digest
from src.core.timeutil import tz_short
from src.db.repo import get_or_create_user
from src.db.session import get_session
from src.i18n import t


router = Router(name="digest_cmd")
router.message.filter(OwnerOnly())


HM_RE = re.compile(r"^([01]\d|2[0-3]):([0-5]\d)$")


@router.message(Command("digest"))
async def cmd_digest(message: Message, command: CommandObject, lang: str) -> None:
    arg = (command.args or "").strip().lower()

    if not arg or arg == "now":
        text = await build_digest(message.from_user.id)
        await message.answer(text)
        return

    if arg in {"on", "enable", "вкл", "увімк", "开"}:
        async with get_session() as session:
            owner = await get_or_create_user(session, message.from_user.id)
            owner.settings.digest_enabled = True
            tz = owner.settings.timezone
            digest_time = owner.settings.digest_time
        await message.answer(t("digest.enabled", lang, time=digest_time, tz=tz_short(tz)))
        return

    if arg in {"off", "disable", "выкл", "вимк", "关"}:
        async with get_session() as session:
            owner = await get_or_create_user(session, message.from_user.id)
            owner.settings.digest_enabled = False
        await message.answer(t("digest.disabled", lang))
        return

    if arg.startswith("at "):
        hm = arg[3:].strip()
        if not HM_RE.match(hm):
            await message.answer(t("digest.bad_time", lang))
            return
        async with get_session() as session:
            owner = await get_or_create_user(session, message.from_user.id)
            owner.settings.digest_time = hm
            owner.settings.digest_enabled = True
            tz = owner.settings.timezone
        await message.answer(t("digest.scheduled", lang, time=hm, tz=tz_short(tz)))
        return

    await message.answer(t("digest.usage", lang))
