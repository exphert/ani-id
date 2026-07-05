import sys

from lxml import html
from lxml.html import HtmlElement

sys.dont_write_bytecode = True

class Parser:
    def __init__(self, dom: HtmlElement = None):
        self.html_dom = dom

    # ── DOM construction ──────────────────────────────────────────
    @staticmethod
    def from_string(raw: str) -> "Parser":
        """Parse raw HTML string → Parser instance."""
        return Parser(html.fromstring(raw))

    @staticmethod
    def from_url(url: str, **kwargs) -> "Parser":
        """Fetch URL & parse HTML → Parser instance."""
        import requests
        r = requests.get(url, **kwargs)
        r.raise_for_status()
        return Parser(html.fromstring(r.content))

    # ── query ────────────────────────────────────────────────────
    def find(self, xpath: str) -> HtmlElement | None:
        """Return first match or None."""
        els = self.html_dom.xpath(xpath)
        return els[0] if els else None

    def find_all(self, xpath: str) -> list[HtmlElement]:
        """Return all matches."""
        return self.html_dom.xpath(xpath)

    # alias
    def css(self, sel: str) -> list[HtmlElement]:
        """CSS selector shorthand (via lxml's cssselect)."""
        return self.html_dom.cssselect(sel)

    def html_parse(self, xpath: str) -> list[HtmlElement]:
        """(Legacy) same as find_all."""
        return self.html_dom.xpath(xpath)

    # ── element accessors ────────────────────────────────────────
    @staticmethod
    def attr(el: HtmlElement, name: str, default=None) -> str | None:
        return el.get(name, default)

    @staticmethod
    def href(el: HtmlElement) -> str | None:
        return el.get("href")

    @staticmethod
    def src(el: HtmlElement) -> str | None:
        return el.get("src")

    @staticmethod
    def text(el: HtmlElement) -> str:
        """All inner text, stripped."""
        return (el.text_content() or "").strip()

    @staticmethod
    def text_clean(el: HtmlElement) -> str:
        """Collapse whitespace."""
        import re
        return re.sub(r"\s+", " ", Parser.text(el))

    @staticmethod
    def tag(el: HtmlElement) -> str:
        return el.tag

    # ── html_to_json ─────────────────────────────────────────────
    def html_to_json(self, dom: list[HtmlElement], filter=None) -> list[dict]:
        """Convert a list of lxml elements to nested dicts."""
        if filter:
            return [filter(e) for e in dom]
        return [self._element_to_dict(e) for e in dom]

    def _element_to_dict(self, el: HtmlElement) -> dict:
        tag = el.tag
        if tag is None or (isinstance(tag, str) and tag.startswith("{")):
            return {}

        out: dict = {tag: {}}
        attrs = dict(el.attrib)
        if attrs:
            out[tag]["attributes"] = attrs

        children = list(el)
        text = (el.text or "").strip()

        if children:
            nested = []
            for child in children:
                d = self._element_to_dict(child)
                if d:
                    nested.append(d)
            tail = (children[-1].tail or "").strip()
            if tail:
                nested.append({"text": tail})
            out[tag]["children"] = nested
        elif text:
            out[tag]["content"] = text

        return out
