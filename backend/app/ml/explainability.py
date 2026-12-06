"""SHAP TreeExplainer attribution for per-requirement XGBoost matching decisions."""

from __future__ import annotations

import logging
from functools import lru_cache
from typing import Dict, List

import numpy as np

from app.config import get_settings
from app.ml.classifier import get_classifier_bundle
from app.ml.training import FEATURE_LABELS, FEATURE_NAMES

logger = logging.getLogger(__name__)


@lru_cache(maxsize=1)
def _get_tree_explainer():
    import shap

    bundle = get_classifier_bundle()
    base_model = bundle["base_model"]
    return shap.TreeExplainer(base_model)


def _compute_native_xgb_shap(feature_vector: np.ndarray, predicted_class_idx: int) -> np.ndarray:
    """Compute exact TreeSHAP values without importing shap/pandas/xgboost in low-memory mode."""
    bundle = get_classifier_bundle()
    if bundle.get("json_booster") is not None:
        from app.ml.lightweight_xgb import compute_json_tree_shap

        return compute_json_tree_shap(
            bundle["json_booster"],
            feature_vector,
            predicted_class_idx,
            len(FEATURE_NAMES),
        )

    import xgboost as xgb

    booster = bundle["base_model"].get_booster()
    contribs = booster.predict(xgb.DMatrix(feature_vector), pred_contribs=True)
    arr = np.asarray(contribs)
    if arr.ndim == 3:
        return arr[0, predicted_class_idx, : len(FEATURE_NAMES)]
    if arr.ndim == 2:
        return arr[0, : len(FEATURE_NAMES)]
    return arr.flatten()[: len(FEATURE_NAMES)]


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
        if get_settings().low_memory_mode:
            class_shap = _compute_native_xgb_shap(feature_vector, predicted_class_idx)
        else:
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
