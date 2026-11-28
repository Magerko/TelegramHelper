"""Привод произвольного HTML (ответ LLM) к whitelist'у Telegram parse_mode=HTML.
br/p превращаются в переносы, остальные неразрешённые теги вырезаются, текст экранируется,
теги балансируются. Ссылки кликабельны только если адрес явно разрешён вызывающим кодом
(например, ссылки на посты из переданной выборки); остальные выводятся текстом с видимым адресом,
чтобы подменённая подпись не вела на чужой адрес."""
from __future__ import annotations

import html
import re
from collections.abc import Iterable
from html.parser import HTMLParser


_KEEP_TAGS = {"b", "strong", "i", "em", "u", "s", "strike", "code", "pre",
              "a", "tg-spoiler", "blockquote"}
_NORMALIZE = {"strong": "b", "em": "i", "strike": "s"}
_BLOCK_TO_NEWLINE = {"br", "p", "div", "li"}
# Real HTML elements are dropped; any other "<word ...>" is text that only looks like a tag
# ("x<y and a>b", "<name>"), and dropping it would eat the words.
_HTML_TAGS = frozenset("""
    a abbr acronym address area article aside audio b base bdi bdo big blink blockquote body br button
    canvas caption center cite code col colgroup data datalist dd del details dfn dialog dir div dl dt em
    embed fieldset figcaption figure font footer form frame frameset h1 h2 h3 h4 h5 h6 head header hgroup
    hr html i iframe img input ins kbd label legend li link main map mark marquee math menu meta meter nav
    nobr noframes noscript object ol optgroup option output p param picture plaintext pre progress q rp rt
    ruby s samp script search section select slot small source span strike strong style sub summary sup
    svg table tbody td template textarea tfoot th thead time title tr track tt u ul var video wbr xmp
    tg-spoiler tg-emoji
""".split())

# "&name;" that HTML does not know, and "&#n;" that is not a character: the parser would eat the ";"
# or pass the reference on, and Telegram may reject the message
_REF = re.compile(r"&(#[0-9]+|#[xX][0-9a-fA-F]+|[a-zA-Z][-.a-zA-Z0-9]*;)")


def _bad_codepoint(n: int) -> bool:
    return n == 0 or 0xD800 <= n <= 0xDFFF or n > 0x10FFFF


def _escape_bad_refs(text: str) -> str:
    def fix(m: re.Match) -> str:
        body = m.group(1)
        if body.startswith("#"):
            n = int(body[2:], 16) if body[1] in "xX" else int(body[1:])
            return "&amp;" + body if _bad_codepoint(n) else m.group(0)
        known = html.unescape("&" + body) != "&" + body
        return m.group(0) if known else "&amp;" + body

    return _REF.sub(fix, text)


class _Cleaner(HTMLParser):
    def __init__(self, allowed_links: frozenset[str]) -> None:
        super().__init__(convert_charrefs=False)
        self.parts: list[str] = []
        self._allowed = allowed_links
        # (normalized tag, href to show as text when a link is not clickable, clickable anchor)
        self._open: list[tuple[str, str | None, bool]] = []

    def handle_starttag(self, tag: str, attrs):
        tag = tag.lower()
        if tag in _BLOCK_TO_NEWLINE:
            if self.parts and not self.parts[-1].endswith("\n"):
                self.parts.append("\n")
            return
        if tag not in _KEEP_TAGS:
            if tag not in _HTML_TAGS:
                self.parts.append(html.escape(self.get_starttag_text() or "", quote=False))
            return
        norm = _NORMALIZE.get(tag, tag)
        if norm == "a":
            href = next((v.strip() for k, v in attrs if k.lower() == "href" and v), "")
            if href in self._allowed:
                self.parts.append(f'<a href="{html.escape(href, quote=True)}">')
                self._open.append(("a", None, True))
            else:
                # not clickable: the visible address is appended after the caption
                self._open.append(("a", href or None, False))
            return
        self.parts.append(f"<{norm}>")
        self._open.append((norm, None, False))

    def handle_startendtag(self, tag: str, attrs):
        if tag.lower() not in _HTML_TAGS:
            self.parts.append(html.escape(self.get_starttag_text() or "", quote=False))
            return
        self.handle_starttag(tag, attrs)
        self.handle_endtag(tag)

    def handle_endtag(self, tag: str):
        tag = tag.lower()
        if tag not in _HTML_TAGS:
            self.parts.append(f"&lt;/{html.escape(tag, quote=False)}&gt;")
            return
        if tag in _BLOCK_TO_NEWLINE or tag not in _KEEP_TAGS:
            return
        norm = _NORMALIZE.get(tag, tag)
        if not any(entry[0] == norm for entry in self._open):
            return  # stray closing tag
        while self._open:
            name, href, clickable = self._open.pop()
            self._close(name, href, clickable)
            if name == norm:
                break

    def _close(self, name: str, href: str | None, clickable: bool) -> None:
        if name != "a":
            self.parts.append(f"</{name}>")
        elif clickable:
            self.parts.append("</a>")
        elif href:
            self.parts.append(f" ({html.escape(href, quote=False)})")

    def handle_data(self, data: str):
        self.parts.append(html.escape(data, quote=False))

    def handle_entityref(self, name: str):
        char = html.unescape(f"&{name};")
        if char != f"&{name};":
            self.parts.append(html.escape(char, quote=False))  # &amp; &nbsp; &copy; ...
        else:
            self.parts.append(f"&amp;{name}")  # "AT&T" is text, not an entity

    def handle_charref(self, name: str):
        if re.fullmatch(r"\d+|[xX][0-9a-fA-F]+", name):
            self.parts.append(f"&#{name};")
        else:
            self.parts.append(f"&amp;#{name}")

    def result(self) -> str:
        if self.parts:
            self.parts[-1] = self.parts[-1].rstrip(" ")  # the sentinel added in sanitize_html
        while self._open:
            name, href, clickable = self._open.pop()
            self._close(name, href, clickable)
        return "".join(self.parts)


_FENCED = re.compile(r"^```(\w+)?\n(.*?)\n```$", re.DOTALL)


def sanitize_html(text: str | None, allowed_links: Iterable[str] = ()) -> str:
    if not text:
        return ""
    raw = text.strip()
    # markdown ```fence``` → <pre>
    m = _FENCED.match(raw)
    if m:
        return "<pre>" + _escape(m.group(2)) + "</pre>"

    cleaner = _Cleaner(frozenset(allowed_links))
    try:
        cleaner.feed(_escape_bad_refs(raw) + " ")  # the parser drops a trailing "&x" unless something follows it
        cleaner.close()
        out = cleaner.result()
    except Exception:
        out = _escape(raw)

    out = re.sub(r"\n{3,}", "\n\n", out)
    return out.strip()


def _escape(s: str) -> str:
    return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
