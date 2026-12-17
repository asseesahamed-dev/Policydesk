"""Split policy markdown into heading-based, overlapping word windows."""


def split_sections(markdown: str) -> list[tuple[str, str]]:
    """Split markdown at '##' headings, keeping non-empty section bodies."""
    sections: list[tuple[str, str]] = []
    heading = "Overview"
    lines: list[str] = []

    def flush() -> None:
        body = " ".join(" ".join(lines).split())
        if body:
            sections.append((heading, body))

    for line in markdown.splitlines():
        stripped = line.strip()
        if stripped.startswith("## "):
            flush()
            heading = stripped[3:].strip() or "Overview"
            lines = []
        elif stripped.startswith("# "):
            continue
        else:
            lines.append(line)
    flush()
    return sections


def split_words(text: str, max_words: int = 120, overlap: int = 20) -> list[str]:
    """Cut long text into overlapping word windows."""
    if overlap >= max_words:
        raise ValueError("overlap must be smaller than max_words")
    words = text.split()
    pieces: list[str] = []
    start = 0
    while start < len(words):
        pieces.append(" ".join(words[start : start + max_words]))
        if start + max_words >= len(words):
            break
        start += max_words - overlap
    return pieces


def chunk_document(markdown: str, max_words: int = 120) -> list[tuple[str, str]]:
    """Return (section, chunk_text) pairs for a markdown policy document."""
    overlap = min(20, max_words // 2) if max_words <= 20 else 20
    return [
        (section, piece)
        for section, body in split_sections(markdown)
        for piece in split_words(body, max_words=max_words, overlap=overlap)
    ]
