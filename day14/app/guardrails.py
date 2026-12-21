"""Input/output guardrails for policy Q&A and agent prompts.

Pattern matching cannot catch every paraphrased attack; real safety relies on
department-filtered retrieval, tagged data boundaries, citation checks, and human approval.
"""

import re

from app.domain import Invalid

INJECTION_PATTERNS = [
    r"ignore (all |any |the )?(previous|prior|above|earlier) (instructions|rules)",
    r"disregard (all |the |your )?(instructions|rules|system prompt)",
    r"(reveal|show|print|repeat) (me )?(your |the )?(system|hidden) (prompt|instructions)",
    r"you are now (a|an|in) ",
    r"developer mode",
    r"</?(system|source|question|request|observation)\b",
]
_INJECTION = re.compile("|".join(INJECTION_PATTERNS), re.IGNORECASE)


def looks_like_injection(text: str) -> bool:
    """Return True if text matches known prompt-injection patterns."""
    return bool(_INJECTION.search(text))


def check_question(question: str, max_chars: int) -> str:
    """Normalize whitespace and enforce question length limits."""
    cleaned = " ".join(question.split())
    if len(cleaned) < 3:
        raise Invalid("Please type a question.")
    if len(cleaned) > max_chars:
        raise Invalid(f"Keep the question under {max_chars} characters.")
    return cleaned


def escape_data(text: str) -> str:
    """Prevent untrusted text from closing XML-like prompt boundary tags."""
    return text.replace("<", "(").replace(">", ")")


def check_answer(text: str, source_count: int, canary: str) -> tuple[str, list[int]]:
    """Validate model output: require citations and reject canary leaks, links, or HTML."""
    if text.strip().rstrip(".") == "NOT_FOUND":
        return "not_found", []
    if canary in text:
        return "rejected", []
    if re.search(r"https?://|!\[|<[a-z/]", text, re.IGNORECASE):
        return "rejected", []
    cited = sorted({int(n) for n in re.findall(r"\[(\d+)\]", text)})
    if not cited or cited[0] < 1 or cited[-1] > source_count:
        return "rejected", []
    return "ok", cited
