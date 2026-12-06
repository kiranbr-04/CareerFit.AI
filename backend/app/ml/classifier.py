"""XGBoost requirement matching classifier inference with calibrated confidence."""

from __future__ import annotations

import json
from functools import lru_cache
from typing import Dict

import numpy as np

from app.config import get_settings
from app.ml.training import (
    BOOSTER_PATH,
    CALIBRATOR_PATH,
    CLASS_NAMES,
    FEATURE_NAMES,
    METRICS_PATH,
    MODEL_PATH,
    train_and_evaluate_model,
)


def has_ml_artifacts() -> bool:
    return (MODEL_PATH.exists() or BOOSTER_PATH.exists()) and METRICS_PATH.exists()


@lru_cache(maxsize=1)
def get_classifier_bundle() -> dict:
    """Load persisted XGBoost + calibrated model bundle, training once if artifacts are missing or outdated."""
    if get_settings().low_memory_mode and BOOSTER_PATH.exists() and CALIBRATOR_PATH.exists() and METRICS_PATH.exists():
        from app.ml.lightweight_xgb import load_json_booster

        json_booster = load_json_booster(BOOSTER_PATH)
        cal_data = json.loads(CALIBRATOR_PATH.read_text(encoding="utf-8"))
        metrics = json.loads(METRICS_PATH.read_text(encoding="utf-8"))
        return {
            "json_booster": json_booster,
            "sigmoid_ab": cal_data["sigmoid_ab"],
            "class_names": CLASS_NAMES,
            "feature_names": FEATURE_NAMES,
            "metrics": metrics,
        }

    import joblib

    if MODEL_PATH.exists() and METRICS_PATH.exists():
        bundle = joblib.load(MODEL_PATH)
        if bundle.get("class_names") == CLASS_NAMES:
            metrics = json.loads(METRICS_PATH.read_text(encoding="utf-8"))
            bundle["metrics"] = metrics
            return bundle
    result = train_and_evaluate_model(save_artifacts=True)
    return {
        "base_model": result["base_model"],
        "calibrated_model": result["calibrated_model"],
        "class_names": CLASS_NAMES,
        "feature_names": FEATURE_NAMES,
        "metrics": result["metrics"],
    }


def is_ml_model_ready() -> bool:
    try:
        bundle = get_classifier_bundle()
        return (bundle.get("calibrated_model") is not None) or (bundle.get("json_booster") is not None)
    except Exception:
        return False


def get_evaluation_metrics() -> dict:
    if get_settings().low_memory_mode and METRICS_PATH.exists():
        return json.loads(METRICS_PATH.read_text(encoding="utf-8"))
    bundle = get_classifier_bundle()
    return dict(bundle.get("metrics", {}))


def build_feature_vector(features: Dict[str, float]) -> np.ndarray:
    row = [float(features.get(name, 0.0)) for name in FEATURE_NAMES]
    return np.array([row], dtype=np.float32)


def classify_requirement_features(features: Dict[str, float]) -> dict:
    """
    Classify a single requirement's matching features into one of the 6 classes
    and return calibrated probability confidence when calibration Brier score is healthy.
    """
    bundle = get_classifier_bundle()
    metrics = bundle["metrics"]

    X_row = build_feature_vector(features)
    if bundle.get("json_booster") is not None:
        from app.ml.lightweight_xgb import predict_raw_probs

        raw_probs = predict_raw_probs(bundle["json_booster"], X_row)
        ab = bundle["sigmoid_ab"]
        probs = np.array(
            [1.0 / (1.0 + np.exp(a * float(raw_probs[i]) + b)) for i, (a, b) in enumerate(ab)],
            dtype=np.float64,
        )
        total = float(probs.sum())
        if total > 0:
            probs = probs / total
    else:
        cal_model = bundle["calibrated_model"]
        probs = cal_model.predict_proba(X_row)[0]
    pred_idx = int(np.argmax(probs))
    pred_label = CLASS_NAMES[pred_idx]
    confidence = round(float(probs[pred_idx]), 4)

    brier = float(metrics.get("brier_score", 1.0))
    calibrated_ok = brier <= 0.45

    return {
        "predicted_class_idx": pred_idx,
        "match_classification": pred_label,
        "calibrated_confidence": confidence if calibrated_ok else None,
        "confidence_note": (
            f"Calibrated probability ({confidence * 100:.1f}%, validation sigmoid calibration; test Brier={brier:.3f})"
            if calibrated_ok
            else "Confidence withheld because calibration error exceeded threshold."
        ),
        "class_probabilities": {
            CLASS_NAMES[i]: round(float(probs[i]), 4)
            for i in range(len(CLASS_NAMES))
        },
        "feature_vector": X_row,
    }
