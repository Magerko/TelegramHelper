from src.i18n import t

# The text older versions stored for every new user, whatever their language.
LEGACY_DEFAULT_TEXT = "Сейчас не у телефона, отвечу как только смогу."


def effective_auto_reply_text(stored: str | None, lang: str) -> str:
    """An empty setting means "the default text in the interface language"; anything else was written by the owner."""
    stored = (stored or "").strip()
    return stored or t("auto_reply.default_text", lang)
