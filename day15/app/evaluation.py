"""Offline search and classification evaluation metrics."""

import math


def recall_at_k(expected: list[str], results: list[list[str]], k: int) -> float:
    """Fraction of queries where the expected document appears in the top k hits."""
    if not expected:
        return 0.0
    hits = sum(exp in res[:k] for exp, res in zip(expected, results, strict=True))
    return hits / len(expected)


def mean_reciprocal_rank(expected: list[str], results: list[list[str]]) -> float:
    """Average of 1/rank for the first matching document per query (0 if missing)."""
    if not expected:
        return 0.0
    total = 0.0
    for exp, res in zip(expected, results, strict=True):
        if exp in res:
            total += 1.0 / (res.index(exp) + 1)
    return total / len(expected)


def precision_recall_f1(
    truth: list[str], guess: list[str], label: str
) -> tuple[float, float, float]:
    """Compute (precision, recall, f1) for a single target class label."""
    tp = sum(t == label and g == label for t, g in zip(truth, guess, strict=True))
    fp = sum(t != label and g == label for t, g in zip(truth, guess, strict=True))
    fn = sum(t == label and g != label for t, g in zip(truth, guess, strict=True))
    precision = tp / (tp + fp) if (tp + fp) else 0.0
    recall = tp / (tp + fn) if (tp + fn) else 0.0
    f1 = 2 * precision * recall / (precision + recall) if (precision + recall) else 0.0
    return precision, recall, f1


def percentile(values: list[float], percent: float) -> float:
    """Return the nearest-rank percentile of a numeric list (0.0 when empty)."""
    if not values:
        return 0.0
    ordered = sorted(values)
    index = max(0, min(len(ordered) - 1, math.ceil(percent / 100 * len(ordered)) - 1))
    return float(ordered[index])
