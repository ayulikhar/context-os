from app.services.text import make_snippet, tokenize


def test_tokenize_dedupes_lowercases_and_drops_short_tokens():
    assert tokenize("How did I decide on pgvector? PGVECTOR!") == ["how", "did", "decide", "on", "pgvector"]
    assert tokenize("a b") == [] and tokenize("") == []
    assert len(tokenize(" ".join(f"word{i}" for i in range(20)))) == 8


def test_snippet_centres_on_first_match_with_ellipses():
    text = "x " * 200 + "the pgvector index is HNSW " + "y " * 200
    s = make_snippet(text, ["pgvector"])
    assert "pgvector" in s and s.startswith("…") and s.endswith("…")


def test_snippet_without_match_returns_start():
    assert make_snippet("short text here", ["zzz"]) == "short text here"
