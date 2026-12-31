"""Ticket triage classifier: quality gate, model card hash check, and review threshold."""

import csv
import hashlib
import json
from collections import Counter
from functools import lru_cache
from pathlib import Path
from typing import Any

import joblib
import sklearn
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, confusion_matrix
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline, make_pipeline

from app.evaluation import precision_recall_f1

MIN_MACRO_F1 = 0.75
REVIEW_BELOW = 0.4


def load_rows(path: Path) -> tuple[list[str], list[str]]:
    """Load (texts, categories) from a two-column CSV file."""
    with path.open(encoding="utf-8", newline="") as handle:
        rows = list(csv.DictReader(handle))
    return [row["text"] for row in rows], [row["category"] for row in rows]


def build_pipeline() -> Pipeline:
    """Build character n-gram TF-IDF + logistic regression pipeline."""
    return make_pipeline(
        TfidfVectorizer(analyzer="char_wb", ngram_range=(3, 5), sublinear_tf=True),
        LogisticRegression(C=5, max_iter=2000),
    )


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def train(data: Path, holdout: Path, out: Path, seed: int = 42) -> dict[str, Any]:
    """Train triage classifier, evaluate on holdout, and promote only if gates pass."""
    texts, labels = load_rows(data)
    h_texts, h_labels = load_rows(holdout)

    x_train, x_val, y_train, y_val = train_test_split(
        texts, labels, test_size=0.2, random_state=seed, stratify=labels
    )
    split_model = build_pipeline()
    split_model.fit(x_train, y_train)
    split_acc = round(float(accuracy_score(y_val, split_model.predict(x_val))), 3)

    model = build_pipeline()
    model.fit(texts, labels)
    preds = [str(p) for p in model.predict(h_texts)]

    classes = sorted(set(h_labels))
    holdout_acc = round(float(accuracy_score(h_labels, preds)), 3)
    per_class = {}
    for label in classes:
        precision, recall, f1 = precision_recall_f1(h_labels, preds, label)
        per_class[label] = {
            "precision": round(precision, 3),
            "recall": round(recall, 3),
            "f1": round(f1, 3),
        }
    macro_f1 = round(sum(v["f1"] for v in per_class.values()) / len(classes), 3)
    baseline_acc = round(max(Counter(h_labels).values()) / len(h_labels), 3)
    promoted = macro_f1 >= MIN_MACRO_F1 and holdout_acc > baseline_acc

    report: dict[str, Any] = {
        "training_rows": len(texts),
        "data_sha256": _sha256(data),
        "seed": seed,
        "baseline_accuracy": baseline_acc,
        "random_split": {"accuracy": split_acc},
        "holdout": {
            "rows": len(h_texts),
            "accuracy": holdout_acc,
            "macro_f1": macro_f1,
            "classes": classes,
            "per_class": per_class,
            "confusion": confusion_matrix(h_labels, preds, labels=classes).tolist(),
        },
        "promoted": promoted,
    }
    if promoted:
        out.mkdir(parents=True, exist_ok=True)
        model_file = out / "triage.joblib"
        joblib.dump(model, model_file)
        card = {
            "data_sha256": report["data_sha256"],
            "holdout_sha256": _sha256(holdout),
            "model_sha256": _sha256(model_file),
            "seed": seed,
            "sklearn_version": sklearn.__version__,
            "holdout": report["holdout"],
            "baseline_accuracy": baseline_acc,
            "promoted": True,
        }
        (out / "model_card.json").write_text(json.dumps(card, indent=2), encoding="utf-8")
    return report


class Triage:
    """Verify model file integrity against its model card and route tickets."""

    def __init__(self, folder: Path) -> None:
        card = json.loads((folder / "model_card.json").read_text(encoding="utf-8"))
        file = folder / "triage.joblib"
        if _sha256(file) != card["model_sha256"]:
            raise RuntimeError("The model file does not match its model card.")
        self.model = joblib.load(file)

    def predict(self, text: str) -> tuple[str, float]:
        """Return (queue, confidence), or ('needs_review', confidence) when uncertain."""
        scores = self.model.predict_proba([text])[0]
        best = int(scores.argmax())
        confidence = float(scores[best])
        if confidence < REVIEW_BELOW:
            return "needs_review", confidence
        return str(self.model.classes_[best]), confidence


@lru_cache(maxsize=4)
def load_triage(folder: str = "var/model") -> Triage | None:
    """Load promoted triage model if present on disk."""
    path = Path(folder)
    return Triage(path) if (path / "model_card.json").exists() else None
