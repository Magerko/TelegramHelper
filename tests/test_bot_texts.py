import json

import pytest

from src.bot.handlers import free_text, settings as settings_handlers
from src.core.agent import route_intent
from src.i18n import SUPPORTED

SECTIONS = ["language", "auto_reply", "digest", "reminders", "news", "llm", "transcription", "tz", "privacy", "keys", "nope"]


@pytest.mark.parametrize("lang", SUPPORTED)
async def test_every_settings_screen_renders_in_every_language(db, lang):
    text, kb = await settings_handlers._render_menu(1, lang)
    assert text and kb.inline_keyboard
    for section in SECTIONS:
        text, kb = await settings_handlers._render_section(1, section, lang)
        assert text.strip()
        assert all(btn.text for row in kb.inline_keyboard for btn in row)


@pytest.mark.parametrize("raw,expected", [
    ("вкл", True), ("увімк", True), ("开", True), ("是", True), ("on", True),
    ("выкл", False), ("вимк", False), ("关", False), ("off", False),
])
def test_boolean_words_in_all_languages(raw, expected):
    assert free_text._coerce_setting_value("bool", raw) == (expected, None)


def test_language_and_scope_can_be_changed_by_the_agent():
    assert free_text._coerce_setting_value(free_text.SETTING_FIELDS["language"], "zh") == ("zh", None)
    value, err = free_text._coerce_setting_value(free_text.SETTING_FIELDS["language"], "de")
    assert value is None and err.startswith("ft.err.choice:")
    assert free_text._coerce_setting_value(free_text.SETTING_FIELDS["auto_reply_smart_scope"], "allowlist")[1] is None


class ScriptedProvider:
    name = "scripted"

    def __init__(self, answer: dict):
        self.answer = answer
        self.system = ""

    async def chat(self, messages, *, heavy=False):
        self.system = messages[0].content
        self.user = messages[1].content
        return json.dumps(self.answer)


@pytest.mark.parametrize("phrase", [
    "Tell Olya the call is at 8",
    "Скажи Олі, що дзвінок о 8",
    "告诉小奥通话在 8 点",
])
async def test_routing_is_left_to_the_llm_and_sees_the_phrase_unchanged(phrase):
    provider = ScriptedProvider({"intent": "send_message", "recipient": "Olya", "text": "Call at 8"})
    intent = await route_intent(provider, phrase, lang="zh")
    assert intent["intent"] == "send_message"
    assert provider.user == phrase  # no keyword pre-processing
    assert "китайском" in provider.system and "Simplified Chinese" in provider.system
