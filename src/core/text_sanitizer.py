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

    def handle_endtag(self, tag: str):
        tag = tag.lower()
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
        cleaner.feed(raw + " ")  # the parser drops a trailing "&x" unless something follows it
        cleaner.close()
        out = cleaner.result()
    except Exception:
        out = _escape(raw)

    out = re.sub(r"\n{3,}", "\n\n", out)
    return out.strip()


def _escape(s: str) -> str:
    return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
