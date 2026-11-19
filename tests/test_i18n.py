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


def test_every_key_used_in_code_exists_and_every_key_is_used():
    import ast
    import pathlib

    import src

    root = pathlib.Path(src.__file__).parent
    keys = set(catalog())
    used: set[str] = set()
    prefixes: set[str] = set()
    for path in root.rglob("*.py"):
        if "locales" in path.parts:
            continue
        tree = ast.parse(path.read_text(encoding="utf-8"))
        for node in ast.walk(tree):
            if isinstance(node, ast.Call) and getattr(node.func, "id", None) == "t" and node.args:
                arg = node.args[0]
                if isinstance(arg, ast.Constant) and isinstance(arg.value, str):
                    used.add(arg.value)
                elif isinstance(arg, ast.JoinedStr) and isinstance(arg.values[0], ast.Constant):
                    prefixes.add(arg.values[0].value)
                elif isinstance(arg, ast.IfExp):
                    for branch in (arg.body, arg.orelse):
                        if isinstance(branch, ast.Constant):
                            used.add(branch.value)
            elif isinstance(node, ast.Constant) and isinstance(node.value, str) and node.value.startswith("ft.err."):
                used.add(node.value.split(":")[0])
    assert sorted(used - keys) == []
    for prefix in prefixes:
        assert any(k.startswith(prefix) for k in keys), prefix
    unused = {k for k in keys if k not in used and not any(k.startswith(p) for p in prefixes)}
    assert sorted(unused) == []
