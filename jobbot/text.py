import re
import unicodedata
from collections.abc import Iterable
from functools import lru_cache
from html.parser import HTMLParser

BLOCK_TAGS = {"p", "div", "br", "ul", "ol", "li", "tr", "h1", "h2", "h3", "h4", "h5", "h6"}
STOPWORDS = {
    "de": set("und der die das mit für wir du ist den ein eine im von zu bei auf dich deine uns".split()),
    "en": set("and the of with you we for is our to your are will on that this as be".split()),
}
MIN_STOPWORDS = 5


class _TextExtractor(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.parts: list[str] = []
        self.hidden = False

    def handle_starttag(self, tag: str, attrs: list) -> None:
        if tag in ("script", "style"):
            self.hidden = True
        if tag in BLOCK_TAGS:
            self.parts.append("\n- " if tag == "li" else "\n")

    def handle_endtag(self, tag: str) -> None:
        if tag in ("script", "style"):
            self.hidden = False
        if tag in BLOCK_TAGS:
            self.parts.append("\n")

    def handle_data(self, data: str) -> None:
        if not self.hidden:
            self.parts.append(re.sub(r"\s+", " ", data))


def html_to_text(html: str) -> str:
    parser = _TextExtractor()
    parser.feed(html)
    parser.close()
    lines = (re.sub(r"\s+", " ", line).strip() for line in "".join(parser.parts).split("\n"))
    return "\n".join(line for line in lines if line not in ("", "-"))


@lru_cache(maxsize=None)
def _word_pattern(word: str) -> re.Pattern[str]:
    parts = re.split(r"[\s_-]+", unicodedata.normalize("NFC", word.strip()))
    body = r"[\s_-]+".join(map(re.escape, parts))
    return re.compile(rf"(?<![^\W_]){body}(?![^\W_])", re.IGNORECASE)


def contains_word(text: str, word: str) -> bool:
    return bool(_word_pattern(word).search(unicodedata.normalize("NFC", text)))


def find_word(text: str, words: Iterable[str]) -> str | None:
    return next((word for word in words if contains_word(text, word)), None)


def detect_language(text: str) -> str | None:
    words = re.findall(r"\w+", unicodedata.normalize("NFC", text).lower())
    hits = {language: sum(word in stopwords for word in words) for language, stopwords in STOPWORDS.items()}
    best = max(hits, key=hits.__getitem__)
    return best if hits[best] >= MIN_STOPWORDS else None
