"""Evaluation metrics computation for the XGBoost requirement matching classifier."""

from __future__ import annotations

from typing import Dict, List

import numpy as np


def compute_classification_metrics(
    y_true: np.ndarray,
    y_pred: np.ndarray,
    y_prob: np.ndarray,
    class_names: List[str],
) -> Dict[str, object]:
    """
    Compute genuine test-set evaluation metrics:
    - Macro & weighted precision, recall, F1
    - Per-class precision, recall, F1, support
    - Confusion matrix
    - Multiclass Brier score for probability calibration quality
    """
    from sklearn.metrics import (
        accuracy_score,
        classification_report,
        confusion_matrix,
        precision_recall_fscore_support,
    )
    labels = list(range(len(class_names)))
    acc = float(accuracy_score(y_true, y_pred))
    macro_p, macro_r, macro_f1, _ = precision_recall_fscore_support(
        y_true, y_pred, labels=labels, average="macro", zero_division=0
    )
    weighted_p, weighted_r, weighted_f1, _ = precision_recall_fscore_support(
        y_true, y_pred, labels=labels, average="weighted", zero_division=0
    )

    report = classification_report(
        y_true,
        y_pred,
        labels=labels,
        target_names=class_names,
        output_dict=True,
        zero_division=0,
    )
    cm = confusion_matrix(y_true, y_pred, labels=labels).tolist()

    # Multiclass Brier score (mean squared error of calibrated probability vectors vs one-hot targets)
    one_hot = np.eye(len(class_names))[y_true]
    brier_score = float(np.mean(np.sum((y_prob - one_hot) ** 2, axis=1)))

    per_class = []
    for name in class_names:
        row = report.get(name, {})
        per_class.append(
            {
                "class_name": name,
                "precision": round(float(row.get("precision", 0.0)), 4),
                "recall": round(float(row.get("recall", 0.0)), 4),
                "f1_score": round(float(row.get("f1-score", 0.0)), 4),
                "support": int(row.get("support", 0)),
            }
        )

    return {
        "accuracy": round(acc, 4),
        "macro_precision": round(float(macro_p), 4),
        "macro_recall": round(float(macro_r), 4),
        "macro_f1": round(float(macro_f1), 4),
        "weighted_precision": round(float(weighted_p), 4),
        "weighted_recall": round(float(weighted_r), 4),
        "weighted_f1": round(float(weighted_f1), 4),
        "brier_score": round(brier_score, 4),
        "class_names": class_names,
        "per_class_metrics": per_class,
        "confusion_matrix": cm,
    }
