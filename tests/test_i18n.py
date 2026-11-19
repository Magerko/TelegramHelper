import re
import string

from src.i18n import SUPPORTED, catalog, normalize, pick_language, t

_FIELD = string.Formatter()


def _fields(text: str) -> set[str]:
    return {name for _, name, _, _ in _FIELD.parse(text) if name}


def test_every_key_has_every_language():
    missing = [
        (key, lang) for key, per in catalog().items() for lang in SUPPORTED if not per.get(lang)
    ]
    assert missing == []


def test_no_unknown_languages_and_placeholders_match():
    for key, per in catalog().items():
        assert set(per) <= set(SUPPORTED), key
        reference = _fields(per["en"])
        for lang in SUPPORTED:
            assert _fields(per[lang]) == reference, f"{key}[{lang}] placeholders differ from en"


def test_html_tags_are_balanced_in_every_language():
    tag = re.compile(r"<(/?)(b|i|code|a)\b[^>]*>")
    for key, per in catalog().items():
        for lang in SUPPORTED:
            depth: dict[str, int] = {}
            for m in tag.finditer(per[lang]):
                depth[m.group(2)] = depth.get(m.group(2), 0) + (-1 if m.group(1) else 1)
            assert all(v == 0 for v in depth.values()), f"{key}[{lang}] has unbalanced tags"


def test_normalize_and_fallback():
    assert normalize("ru-RU") == "ru"
    assert normalize("uk") == "uk"
    assert normalize("zh-hans") == "zh"
    assert normalize("zh_CN") == "zh"
    assert normalize("de") is None
    assert pick_language(None) == "en"
    assert pick_language("de") == "en"
    assert t("common.cancelled", "xx") == "Cancelled."
