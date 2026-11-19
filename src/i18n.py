"""Lightweight translations: dict-based, no gettext. Interface languages: en, ru, uk, zh."""
from __future__ import annotations

import importlib
import logging

logger = logging.getLogger(__name__)

SUPPORTED: tuple[str, ...] = ("en", "ru", "uk", "zh")
DEFAULT = "en"

LANG_LABELS = {"en": "English", "ru": "Русский", "uk": "Українська", "zh": "简体中文"}
# names used inside LLM prompts
LLM_LANG_NAMES = {"en": "English", "ru": "Russian", "uk": "Ukrainian", "zh": "Simplified Chinese"}

_MODULES = (
    "common", "start", "settings", "login", "chat", "search", "news", "todos", "send",
    "free_text", "core", "auto_reply",
)

_table: dict[str, dict[str, str]] | None = None


def catalog() -> dict[str, dict[str, str]]:
    global _table
    if _table is None:
        merged: dict[str, dict[str, str]] = {}
        for name in _MODULES:
            try:
                mod = importlib.import_module(f"src.locales.{name}")
            except ModuleNotFoundError:
                continue
            for key, per_lang in mod.MESSAGES.items():
                if key in merged:
                    raise RuntimeError(f"duplicate translation key: {key}")
                merged[key] = per_lang
        _table = merged
    return _table


def normalize(code: str | None) -> str | None:
    """'ru-RU' -> 'ru', 'zh-hans' -> 'zh'; None when the language is not supported."""
    if not code:
        return None
    base = code.lower().replace("_", "-").split("-")[0]
    return base if base in SUPPORTED else None


def pick_language(telegram_language_code: str | None) -> str:
    return normalize(telegram_language_code) or DEFAULT


def t(key: str, lang: str | None = None, /, **kwargs) -> str:
    per_lang = catalog().get(key)
    if per_lang is None:
        logger.error("missing translation key %r", key)
        return key
    text = per_lang.get(lang or DEFAULT) or per_lang.get(DEFAULT) or key
    return text.format(**kwargs) if kwargs else text


def lang_instruction(lang: str | None) -> str:
    """Appended to LLM prompts so that free-form output follows the interface language."""
    return f"\n\nWrite everything intended for the owner in {LLM_LANG_NAMES.get(lang or DEFAULT, 'English')}."


async def get_lang(telegram_id: int) -> str:
    from src.db.repo import get_or_create_user
    from src.db.session import get_session

    async with get_session() as session:
        user = await get_or_create_user(session, telegram_id)
        return normalize(user.settings.language) or DEFAULT


async def resolve_lang(telegram_id: int, telegram_language_code: str | None) -> str:
    """Language for an incoming update; on the very first contact stores the Telegram one."""
    from src.db.repo import get_or_create_user
    from src.db.session import get_session

    async with get_session() as session:
        user = await get_or_create_user(session, telegram_id)
        stored = normalize(user.settings.language)
        if stored:
            return stored
        chosen = pick_language(telegram_language_code)
        user.settings.language = chosen
        return chosen
