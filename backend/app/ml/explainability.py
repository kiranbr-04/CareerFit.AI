"""SHAP TreeExplainer attribution for per-requirement XGBoost matching decisions."""

from __future__ import annotations

import logging
from functools import lru_cache
from typing import Dict, List

import numpy as np

from app.ml.classifier import get_classifier_bundle
from app.ml.training import FEATURE_LABELS, FEATURE_NAMES

logger = logging.getLogger(__name__)


@lru_cache(maxsize=1)
def _get_tree_explainer():
    import shap

    bundle = get_classifier_bundle()
    base_model = bundle["base_model"]
    return shap.TreeExplainer(base_model)


def explain_requirement_prediction(
    feature_vector: np.ndarray,
    features_dict: Dict[str, float],
    predicted_class_idx: int,
    top_k: int = 6,
) -> List[dict]:
    """
    Compute SHAP feature contributions for the predicted match class using TreeExplainer.
    """
    try:
        explainer = _get_tree_explainer()
        shap_vals = explainer.shap_values(feature_vector)

        # Handle both list-of-arrays (per class) and 3D ndarray (samples, features, classes)
        if isinstance(shap_vals, list):
            class_shap = np.asarray(shap_vals[predicted_class_idx])[0]
        else:
            arr = np.asarray(shap_vals)
            if arr.ndim == 3:
                class_shap = arr[0, :, predicted_class_idx]
            elif arr.ndim == 2:
                class_shap = arr[0, :]
            else:
                class_shap = arr.flatten()

        items: List[dict] = []
        for idx, fname in enumerate(FEATURE_NAMES):
            val = round(float(class_shap[idx]), 4)
            direction = "positive" if val > 0.01 else ("negative" if val < -0.01 else "neutral")
            items.append(
                {
                    "feature_key": fname,
                    "feature_label": FEATURE_LABELS.get(fname, fname),
                    "feature_value": round(float(features_dict.get(fname, 0.0)), 4),
                    "shap_value": val,
                    "direction": direction,
                }
            )

        items.sort(key=lambda item: abs(item["shap_value"]), reverse=True)
        return items[:top_k]
    except Exception as exc:
        logger.warning("SHAP attribution fallback triggered (%s).", type(exc).__name__)
        return []
