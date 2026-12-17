"""Regex masking for structured PII before storage or external model calls.

Limitations: pattern matching masks emails, PANs, 12-digit IDs, and Indian phone numbers,
but free-form person names, street addresses, and arbitrary account numbers pass through.
"""

import re

PATTERNS = [
    ("EMAIL", re.compile(r"[\w.+-]+@[\w-]+\.[\w.-]*\w")),
    ("PAN", re.compile(r"\b[A-Z]{5}[0-9]{4}[A-Z]\b")),
    ("ID_NUMBER", re.compile(r"\b\d{4}[ -]?\d{4}[ -]?\d{4}\b")),
    ("PHONE", re.compile(r"(?<!\d)(?:\+91[ -]?)?[6-9]\d{4}[ -]?\d{5}(?!\d)")),
]


def mask_pii(text: str) -> tuple[str, dict[str, int]]:
    """Mask known PII patterns and return (masked_text, counts_by_label)."""
    found: dict[str, int] = {}
    for label, pattern in PATTERNS:
        text, count = pattern.subn(f"[{label}]", text)
        if count:
            found[label] = count
    return text, found
