"""/settings — главное меню и разделы. callback_data: set:sec / set:tog / set:choose / set:input."""
import html
import re

from aiogram import F, Router
from aiogram.exceptions import TelegramBadRequest
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, InlineKeyboardButton, InlineKeyboardMarkup, Message
from aiogram.utils.keyboard import InlineKeyboardBuilder

from src.bot import setting_confirm
from src.bot.filters import OwnerOnly
from src.bot.states import SettingsStates
from src.config import settings as app_settings
from src.core.defaults import effective_auto_reply_text
from src.core.setting_limits import MAX_AUTO_REPLY_TEXT, NUMERIC_RANGES, clamp
from src.core.timeutil import TZ_PRESETS, is_valid_tz, tz_short
from src.db.repo import get_api_key, get_or_create_user, upsert_api_key
from src.db.session import get_session
from src.i18n import LANG_LABELS, SUPPORTED, t
from src.llm.gemini_provider import GeminiProvider
from src.llm.openai_provider import OpenAIProvider


router = Router(name="settings")
router.message.filter(OwnerOnly())
router.callback_query.filter(OwnerOnly())


HM_RE = re.compile(r"^([01]\d|2[0-3]):([0-5]\d)$")


def _check(value: bool) -> str:
    return "✅" if value else "❌"


def _onoff(value: bool, lang: str) -> str:
    return t("common.on" if value else "common.off", lang)


def _weight(heavy: bool, lang: str) -> str:
    return t("settings.weight.heavy" if heavy else "settings.weight.light", lang)


# ---------- Главное меню ----------

async def _render_menu(telegram_id: int, lang: str) -> tuple[str, InlineKeyboardMarkup]:
    async with get_session() as session:
        owner = await get_or_create_user(session, telegram_id)
        s = owner.settings
        openai_key = await get_api_key(session, owner, "openai")
        gemini_key = await get_api_key(session, owner, "gemini")

    text = t(
        "settings.menu", lang,
        language=LANG_LABELS.get(s.language, s.language),
        tz=tz_short(s.timezone),
        auto_reply=_check(s.auto_reply_enabled),
        mode=t(f"settings.mode.{s.auto_reply_mode}", lang),
        cooldown=s.auto_reply_cooldown_min,
        digest=_check(s.digest_enabled), digest_time=s.digest_time,
        reminders=_check(s.reminders_enabled), lead=s.reminder_lead_hours,
        overdue=_check(s.reminder_overdue_enabled),
        news=_check(s.news_enabled), window=s.news_window_hours,
        archive=_check(s.ignore_archived),
        provider=s.llm_provider, weight=_weight(s.use_heavy_model, lang),
        transcription=s.transcription_mode,
        openai=_check(bool(openai_key)), gemini=_check(bool(gemini_key)),
    )
    kb = InlineKeyboardBuilder()
    pairs = [
        ("language", "language"), ("tz", "tz"),
        ("auto_reply", "auto_reply"), ("digest", "digest"),
        ("reminders", "reminders"), ("news", "news"),
        ("privacy", "privacy"), ("llm", "llm"),
    ]
    for i in range(0, len(pairs), 2):
        kb.row(*[
            InlineKeyboardButton(text=t(f"settings.btn.{key}", lang), callback_data=f"set:sec:{sec}")
            for key, sec in pairs[i:i + 2]
        ])
    kb.row(InlineKeyboardButton(text=t("settings.btn.transcription", lang), callback_data="set:sec:transcription"))
    kb.row(InlineKeyboardButton(text=t("settings.btn.keys", lang), callback_data="set:sec:keys"))
    kb.row(InlineKeyboardButton(text=t("settings.btn.close", lang), callback_data="set:close"))
    return text, kb.as_markup()


@router.message(Command("settings"))
async def cmd_settings(message: Message, lang: str) -> None:
    text, kb = await _render_menu(message.from_user.id, lang)
    await message.answer(text, reply_markup=kb)


async def _safe_edit(message, text: str, kb) -> None:
    # глушит безобидное "message is not modified" при повторном тапе той же опции
    if message is None:
        return
    try:
        await message.edit_text(text, reply_markup=kb)
    except TelegramBadRequest as e:
        if "not modified" not in str(e).lower():
            raise


@router.callback_query(F.data == "set:menu")
async def cb_menu(callback: CallbackQuery, lang: str) -> None:
    text, kb = await _render_menu(callback.from_user.id, lang)
    await _safe_edit(callback.message, text, kb)
    await callback.answer()


@router.callback_query(F.data == "set:close")
async def cb_close(callback: CallbackQuery) -> None:
    if callback.message:
        await callback.message.delete()
    await callback.answer()


# ---------- Универсальные ручки тогглов и выбора ----------

BOOL_KEYS = {
    "auto_reply_enabled",
    "ignore_archived",
    "digest_enabled",
    "reminders_enabled",
    "reminder_overdue_enabled",
    "news_enabled",
    "use_heavy_model",
}

CHOICE_KEYS = {
    "llm_provider": {"openai", "gemini"},
    "transcription_mode": {"local", "api", "hybrid"},
    "auto_reply_mode": {"static", "smart"},
    "auto_reply_smart_scope": {"contacts", "allowlist"},
    "language": set(SUPPORTED),
}

NUMERIC_KEYS = set(NUMERIC_RANGES)


@router.callback_query(F.data.startswith("set:tog:"))
async def cb_toggle(callback: CallbackQuery, lang: str) -> None:
    key = callback.data.split(":", 2)[2]
    if key not in BOOL_KEYS:
        await callback.answer(t("settings.unknown_toggle", lang), show_alert=True)
        return
    async with get_session() as session:
        owner = await get_or_create_user(session, callback.from_user.id)
        current = getattr(owner.settings, key)
        setattr(owner.settings, key, not current)
    await callback.answer(t("common.done", lang))
    await _refresh_section(callback, _section_for_key(key), lang)


@router.callback_query(F.data.startswith("set:choose:"))
async def cb_choose(callback: CallbackQuery, lang: str) -> None:
    _, _, key, value = callback.data.split(":", 3)
    if key in CHOICE_KEYS:
        if value not in CHOICE_KEYS[key]:
            await callback.answer(t("settings.invalid_value", lang), show_alert=True)
            return
        async with get_session() as session:
            owner = await get_or_create_user(session, callback.from_user.id)
            setattr(owner.settings, key, value)
        if key == "language":
            lang = value  # the screen below must already speak the new language
    elif key in NUMERIC_KEYS:
        try:
            ivalue = clamp(key, int(value))
        except ValueError:
            await callback.answer(t("settings.invalid_number", lang), show_alert=True)
            return
        async with get_session() as session:
            owner = await get_or_create_user(session, callback.from_user.id)
            setattr(owner.settings, key, ivalue)
    else:
        await callback.answer(t("settings.unknown_field", lang), show_alert=True)
        return
    await callback.answer(t("common.done", lang))
    await _refresh_section(callback, _section_for_key(key), lang)


def _section_for_key(key: str) -> str:
    return {
        "language": "language",
        "auto_reply_enabled": "auto_reply",
        "auto_reply_cooldown_min": "auto_reply",
        "auto_reply_daily_per_peer": "auto_reply",
        "auto_reply_daily_total": "auto_reply",
        "auto_reply_mode": "auto_reply",
        "auto_reply_smart_scope": "auto_reply",
        "auto_reply_text": "auto_reply",
        "ignore_archived": "privacy",
        "digest_enabled": "digest",
        "reminders_enabled": "reminders",
        "reminder_lead_hours": "reminders",
        "reminder_overdue_enabled": "reminders",
        "news_enabled": "news",
        "news_window_hours": "news",
        "llm_provider": "llm",
        "use_heavy_model": "llm",
        "transcription_mode": "transcription",
    }.get(key, "menu")


async def _refresh_section(callback: CallbackQuery, section: str, lang: str) -> None:
    if section == "menu":
        text, kb = await _render_menu(callback.from_user.id, lang)
    else:
        text, kb = await _render_section(callback.from_user.id, section, lang)
    await _safe_edit(callback.message, text, kb)


# ---------- Разделы ----------

@router.callback_query(F.data.startswith("set:sec:"))
async def cb_open_section(callback: CallbackQuery, lang: str) -> None:
    section = callback.data.split(":", 2)[2]
    text, kb = await _render_section(callback.from_user.id, section, lang)
    await _safe_edit(callback.message, text, kb)
    await callback.answer()


def _back_row(lang: str):
    return [InlineKeyboardButton(text=t("settings.btn.back", lang), callback_data="set:menu")]


def _mark(active: bool) -> str:
    return "• " if active else ""


async def _render_section(telegram_id: int, section: str, lang: str) -> tuple[str, InlineKeyboardMarkup]:
    async with get_session() as session:
        owner = await get_or_create_user(session, telegram_id)
        s = owner.settings
        openai_key = await get_api_key(session, owner, "openai")
        gemini_key = await get_api_key(session, owner, "gemini")

    kb = InlineKeyboardBuilder()
    h = t("settings.unit.hour", lang)

    if section == "language":
        text = t("settings.language.section", lang, language=LANG_LABELS.get(s.language, s.language))
        for i in range(0, len(SUPPORTED), 2):
            kb.row(*[
                InlineKeyboardButton(
                    text=_mark(s.language == code) + LANG_LABELS[code],
                    callback_data=f"set:choose:language:{code}",
                ) for code in SUPPORTED[i:i + 2]
            ])
        kb.row(*_back_row(lang))

    elif section == "auto_reply":
        snippet = effective_auto_reply_text(s.auto_reply_text, lang).replace("\n", " ")
        if len(snippet) > 80:
            snippet = snippet[:77] + "…"
        text = t(
            "settings.auto_reply.section", lang,
            status=_onoff(s.auto_reply_enabled, lang),
            mode=t(f"settings.mode.{s.auto_reply_mode}", lang),
            scope=t(f"settings.scope.{s.auto_reply_smart_scope}", lang),
            cooldown=s.auto_reply_cooldown_min,
            snippet=snippet,
        ) + t("settings.auto_reply.limits", lang, per_peer=s.auto_reply_daily_per_peer, total=s.auto_reply_daily_total)
        kb.row(InlineKeyboardButton(
            text=f"{_check(s.auto_reply_enabled)} {t('settings.btn.ar_enable', lang)}",
            callback_data="set:tog:auto_reply_enabled",
        ))
        kb.row(
            InlineKeyboardButton(
                text=_mark(s.auto_reply_mode == "static") + t("settings.btn.ar_static", lang),
                callback_data="set:choose:auto_reply_mode:static",
            ),
            InlineKeyboardButton(
                text=_mark(s.auto_reply_mode == "smart") + t("settings.btn.ar_smart", lang),
                callback_data="set:choose:auto_reply_mode:smart",
            ),
        )
        kb.row(
            InlineKeyboardButton(
                text=_mark(s.auto_reply_smart_scope == "contacts") + t("settings.btn.ar_scope_contacts", lang),
                callback_data="set:choose:auto_reply_smart_scope:contacts",
            ),
            InlineKeyboardButton(
                text=_mark(s.auto_reply_smart_scope == "allowlist") + t("settings.btn.ar_scope_allowlist", lang),
                callback_data="set:choose:auto_reply_smart_scope:allowlist",
            ),
        )
        kb.row(InlineKeyboardButton(
            text=t("settings.btn.ar_edit_text", lang),
            callback_data="set:input:auto_reply_text",
        ))
        kb.row(*[
            InlineKeyboardButton(
                text=_mark(s.auto_reply_cooldown_min == m) + f"{m}{t('settings.unit.min', lang)}",
                callback_data=f"set:choose:auto_reply_cooldown_min:{m}",
            ) for m in (5, 15, 30, 60)
        ])
        kb.row(*[
            InlineKeyboardButton(
                text=_mark(s.auto_reply_daily_per_peer == n) + t("settings.btn.limit_peer", lang, n=n),
                callback_data=f"set:choose:auto_reply_daily_per_peer:{n}",
            ) for n in (1, 3, 5, 10)
        ])
        kb.row(*[
            InlineKeyboardButton(
                text=_mark(s.auto_reply_daily_total == n) + t("settings.btn.limit_total", lang, n=n),
                callback_data=f"set:choose:auto_reply_daily_total:{n}",
            ) for n in (10, 30, 100)
        ])
        kb.row(*_back_row(lang))

    elif section == "digest":
        text = t(
            "settings.digest.section", lang,
            status=_onoff(s.digest_enabled, lang), time=s.digest_time, tz=tz_short(s.timezone),
        )
        kb.row(InlineKeyboardButton(
            text=f"{_check(s.digest_enabled)} {t('settings.btn.digest_enable', lang)}",
            callback_data="set:tog:digest_enabled",
        ))
        kb.row(InlineKeyboardButton(
            text=t("settings.btn.time", lang, time=s.digest_time), callback_data="set:input:digest_time",
        ))
        kb.row(*_back_row(lang))

    elif section == "reminders":
        text = t(
            "settings.reminders.section", lang,
            status=_onoff(s.reminders_enabled, lang), lead=s.reminder_lead_hours,
            overdue=_onoff(s.reminder_overdue_enabled, lang),
        )
        kb.row(InlineKeyboardButton(
            text=f"{_check(s.reminders_enabled)} {t('settings.btn.rem_enable', lang)}",
            callback_data="set:tog:reminders_enabled",
        ))
        kb.row(InlineKeyboardButton(
            text=f"{_check(s.reminder_overdue_enabled)} {t('settings.btn.rem_overdue', lang)}",
            callback_data="set:tog:reminder_overdue_enabled",
        ))
        kb.row(*[
            InlineKeyboardButton(
                text=_mark(s.reminder_lead_hours == n) + f"{n}{h}",
                callback_data=f"set:choose:reminder_lead_hours:{n}",
            ) for n in (1, 2, 4, 12, 24)
        ])
        kb.row(*_back_row(lang))

    elif section == "news":
        text = t(
            "settings.news.section", lang,
            status=_onoff(s.news_enabled, lang), time=s.news_digest_time,
            tz=tz_short(s.timezone), window=s.news_window_hours,
        )
        kb.row(InlineKeyboardButton(
            text=f"{_check(s.news_enabled)} {t('settings.btn.news_enable', lang)}",
            callback_data="set:tog:news_enabled",
        ))
        kb.row(InlineKeyboardButton(
            text=t("settings.btn.time", lang, time=s.news_digest_time),
            callback_data="set:input:news_time",
        ))
        kb.row(*[
            InlineKeyboardButton(
                text=_mark(s.news_window_hours == n) + f"{n}{h}",
                callback_data=f"set:choose:news_window_hours:{n}",
            ) for n in (6, 12, 24, 48, 72)
        ])
        kb.row(InlineKeyboardButton(text=t("settings.btn.news_topics", lang), callback_data="set:noop:news_topics"))
        kb.row(*_back_row(lang))

    elif section == "llm":
        text = t(
            "settings.llm.section", lang,
            provider=s.llm_provider, weight=_weight(s.use_heavy_model, lang),
            model=app_settings.chat_model(s.llm_provider, s.use_heavy_model),
        )
        kb.row(
            InlineKeyboardButton(
                text=_mark(s.llm_provider == "openai") + "OpenAI",
                callback_data="set:choose:llm_provider:openai",
            ),
            InlineKeyboardButton(
                text=_mark(s.llm_provider == "gemini") + "Gemini",
                callback_data="set:choose:llm_provider:gemini",
            ),
        )
        kb.row(InlineKeyboardButton(
            text=f"{_check(s.use_heavy_model)} {t('settings.btn.heavy', lang)}",
            callback_data="set:tog:use_heavy_model",
        ))
        kb.row(*_back_row(lang))

    elif section == "transcription":
        text = t("settings.transcription.section", lang, mode=s.transcription_mode)
        for mode in ("local", "api", "hybrid"):
            kb.row(InlineKeyboardButton(
                text=_mark(s.transcription_mode == mode) + mode,
                callback_data=f"set:choose:transcription_mode:{mode}",
            ))
        kb.row(*_back_row(lang))

    elif section == "tz":
        text = t("settings.tz.section", lang, tz=tz_short(s.timezone))
        # пресеты по 2 в ряд
        for i in range(0, len(TZ_PRESETS), 2):
            buttons = []
            for tz in TZ_PRESETS[i:i + 2]:
                buttons.append(InlineKeyboardButton(
                    text=_mark(s.timezone == tz) + tz, callback_data=f"set:tz:{tz}",
                ))
            kb.row(*buttons)
        kb.row(InlineKeyboardButton(text=t("settings.btn.tz_other", lang), callback_data="set:input:timezone"))
        kb.row(*_back_row(lang))

    elif section == "privacy":
        text = t("settings.privacy.section", lang, status=_onoff(s.ignore_archived, lang))
        kb.row(InlineKeyboardButton(
            text=f"{_check(s.ignore_archived)} {t('settings.btn.ignore_archive', lang)}",
            callback_data="set:tog:ignore_archived",
        ))
        kb.row(*_back_row(lang))

    elif section == "keys":
        text = t("settings.keys.section", lang, openai=_check(bool(openai_key)), gemini=_check(bool(gemini_key)))
        kb.row(
            InlineKeyboardButton(text="🔑 OpenAI key", callback_data="set:input:openai_key"),
            InlineKeyboardButton(text="🔑 Gemini key", callback_data="set:input:gemini_key"),
        )
        kb.row(*_back_row(lang))

    else:
        text = t("settings.section_missing", lang)
        kb.row(*_back_row(lang))

    return text, kb.as_markup()


# ---------- FSM-вводы ----------

@router.callback_query(F.data == "set:input:openai_key")
async def cb_input_openai(callback: CallbackQuery, state: FSMContext, lang: str) -> None:
    await state.set_state(SettingsStates.waiting_openai_key)
    await callback.message.answer(t("settings.input.openai_key", lang))
    await callback.answer()


@router.callback_query(F.data == "set:input:gemini_key")
async def cb_input_gemini(callback: CallbackQuery, state: FSMContext, lang: str) -> None:
    await state.set_state(SettingsStates.waiting_gemini_key)
    await callback.message.answer(t("settings.input.gemini_key", lang))
    await callback.answer()


@router.callback_query(F.data == "set:input:digest_time")
async def cb_input_digest(callback: CallbackQuery, state: FSMContext, lang: str) -> None:
    await state.set_state(SettingsStates.waiting_digest_time)
    await callback.message.answer(t("settings.input.digest_time", lang))
    await callback.answer()


@router.callback_query(F.data == "set:input:auto_reply_text")
async def cb_input_auto_reply(callback: CallbackQuery, state: FSMContext, lang: str) -> None:
    await state.set_state(SettingsStates.waiting_auto_reply_text)
    await callback.message.answer(t("settings.input.auto_reply_text", lang))
    await callback.answer()


@router.callback_query(F.data == "set:input:news_time")
async def cb_input_news_time(callback: CallbackQuery, state: FSMContext, lang: str) -> None:
    await state.set_state(SettingsStates.waiting_news_time)
    await callback.message.answer(t("settings.input.news_time", lang))
    await callback.answer()


@router.callback_query(F.data == "set:noop:news_topics")
async def cb_noop_news_topics(callback: CallbackQuery, lang: str) -> None:
    await callback.answer(t("settings.news_topics_hint", lang), show_alert=True)


@router.callback_query(F.data.startswith("set:tz:"))
async def cb_pick_tz(callback: CallbackQuery, lang: str) -> None:
    tz_value = callback.data[len("set:tz:"):]
    if not is_valid_tz(tz_value):
        await callback.answer(t("settings.tz.unknown_alert", lang), show_alert=True)
        return
    async with get_session() as session:
        owner = await get_or_create_user(session, callback.from_user.id)
        owner.settings.timezone = tz_value
    await callback.answer(t("settings.tz.set_alert", lang, tz=tz_value))
    await _refresh_section(callback, "tz", lang)


@router.callback_query(F.data == "set:input:timezone")
async def cb_input_tz(callback: CallbackQuery, state: FSMContext, lang: str) -> None:
    await state.set_state(SettingsStates.waiting_timezone)
    await callback.message.answer(t("settings.input.timezone", lang))
    await callback.answer()


async def _save_key(message: Message, state: FSMContext, lang: str, provider_name: str, provider_cls) -> None:
    key = (message.text or "").strip()
    if not key:
        await message.answer(t("settings.empty_key", lang))
        return
    try:
        await message.delete()
    except Exception:
        pass
    if not await provider_cls(key).validate_key():
        await message.answer(t("settings.key_invalid", lang))
        return
    async with get_session() as session:
        owner = await get_or_create_user(session, message.from_user.id)
        await upsert_api_key(session, owner, provider_name, key)
    await state.clear()
    await message.answer(t("settings.key_saved", lang, provider="OpenAI" if provider_name == "openai" else "Gemini"))


@router.message(SettingsStates.waiting_openai_key)
async def step_openai_key(message: Message, state: FSMContext, lang: str) -> None:
    await _save_key(message, state, lang, "openai", OpenAIProvider)


@router.message(SettingsStates.waiting_gemini_key)
async def step_gemini_key(message: Message, state: FSMContext, lang: str) -> None:
    await _save_key(message, state, lang, "gemini", GeminiProvider)


@router.message(SettingsStates.waiting_digest_time)
async def step_digest_time(message: Message, state: FSMContext, lang: str) -> None:
    hm = (message.text or "").strip()
    if not HM_RE.match(hm):
        await message.answer(t("settings.bad_time", lang))
        return
    async with get_session() as session:
        owner = await get_or_create_user(session, message.from_user.id)
        owner.settings.digest_time = hm
        tz = owner.settings.timezone
    await state.clear()
    await message.answer(t("settings.digest_time_saved", lang, time=hm, tz=tz_short(tz)))


@router.message(SettingsStates.waiting_news_time)
async def step_news_time(message: Message, state: FSMContext, lang: str) -> None:
    hm = (message.text or "").strip()
    if not HM_RE.match(hm):
        await message.answer(t("settings.bad_time", lang))
        return
    async with get_session() as session:
        owner = await get_or_create_user(session, message.from_user.id)
        owner.settings.news_digest_time = hm
        tz = owner.settings.timezone
    await state.clear()
    await message.answer(t("settings.news_time_saved", lang, time=hm, tz=tz_short(tz)))


@router.message(SettingsStates.waiting_auto_reply_text)
async def step_auto_reply_text(message: Message, state: FSMContext, lang: str) -> None:
    text = (message.text or "").strip()
    if not text:
        await message.answer(t("settings.empty_text", lang))
        return
    if len(text) > MAX_AUTO_REPLY_TEXT:
        await message.answer(t("settings.text_too_long", lang))
        return
    await state.clear()
    if setting_confirm.text_is_risky("auto_reply_text", text):
        # it goes out in the owner's name without anyone looking at it: ask before saving a link or payment details
        await setting_confirm.ask(message, "auto_reply_text", text, lang)
        return
    async with get_session() as session:
        owner = await get_or_create_user(session, message.from_user.id)
        owner.settings.auto_reply_text = text
    await message.answer(t("settings.auto_reply_text_saved", lang, text=html.escape(text)))


@router.message(SettingsStates.waiting_timezone)
async def step_timezone(message: Message, state: FSMContext, lang: str) -> None:
    tz_value = (message.text or "").strip()
    if not is_valid_tz(tz_value):
        await message.answer(t("settings.tz_not_found", lang))
        return
    async with get_session() as session:
        owner = await get_or_create_user(session, message.from_user.id)
        owner.settings.timezone = tz_value
    await state.clear()
    await message.answer(t("settings.tz_saved", lang, tz=tz_short(tz_value)))
