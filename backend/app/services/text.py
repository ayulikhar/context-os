"""Pure text helpers for lexical search (no framework imports, easy to unit test)."""
import re

_WORD = re.compile(r"[^\W_]+", re.UNICODE)


def tokenize(query: str, *, min_len: int = 2, max_terms: int = 8) -> list[str]:
    """Lowercased, de-duplicated word tokens. Tokens contain only letters/digits, so they are
    safe to embed in a LIKE pattern without escaping."""
    seen: dict[str, None] = {}
    for w in _WORD.findall(query.lower()):
        if len(w) >= min_len:
            seen.setdefault(w, None)
    return list(seen)[:max_terms]


def make_snippet(content: str, terms: list[str], *, before: int = 60, after: int = 180) -> str:
    """A whitespace-normalised excerpt starting a little before the first matching term."""
    text = " ".join(content.split())
    lowered = text.lower()
    hits = [i for i in (lowered.find(t) for t in terms) if i >= 0]
    anchor = min(hits) if hits else 0
    start = max(0, anchor - before)
    end = min(len(text), anchor + after)
    if start > 0:  # avoid starting mid-word
        space = text.find(" ", start)
        start = space + 1 if 0 <= space < anchor else start
    snippet = text[start:end].strip()
    return ("…" if start > 0 else "") + snippet + ("…" if end < len(text) else "")
