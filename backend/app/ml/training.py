"""Manually labelled grouped dataset and training pipeline for the XGBoost requirement matcher."""

from __future__ import annotations

import json
import logging
from pathlib import Path
from typing import Dict, List, Tuple

import numpy as np

from app.ml.evaluation import compute_classification_metrics

logger = logging.getLogger(__name__)

ARTIFACT_DIR = Path(__file__).resolve().parent / "artifacts"
MODEL_PATH = ARTIFACT_DIR / "xgb_requirement_matcher.joblib"
BOOSTER_PATH = ARTIFACT_DIR / "xgb_base_booster.json"
CALIBRATOR_PATH = ARTIFACT_DIR / "xgb_calibrator.json"
METRICS_PATH = ARTIFACT_DIR / "evaluation_metrics.json"

CLASS_NAMES: List[str] = [
    "Exact match",
    "Equivalent skill",
    "Related skill",
    "Mentioned but insufficient evidence",
    "Missing",
    "Uncertain",
]

FEATURE_NAMES: List[str] = [
    "exact_keyword_match",
    "alias_match",
    "semantic_similarity",
    "context_similarity",
    "evidence_section_score",
    "experience_context_score",
    "skill_category_match",
    "negation_indicator",
    "learning_indicator",
    "requirement_importance",
]

FEATURE_LABELS: Dict[str, str] = {
    "exact_keyword_match": "Exact Keyword Match",
    "alias_match": "Normalized Alias Match",
    "semantic_similarity": "Semantic Similarity",
    "context_similarity": "Context Similarity",
    "evidence_section_score": "Evidence Section Strength",
    "experience_context_score": "Experience Context Signal",
    "skill_category_match": "Skill Category Alignment",
    "negation_indicator": "Negation Indicator",
    "learning_indicator": "Learning / Interest Cue",
    "requirement_importance": "Requirement Importance",
}


def build_labelled_dataset() -> Tuple[np.ndarray, np.ndarray, np.ndarray]:
    """
    Construct a manually labelled dataset of requirement-to-resume matching feature vectors.
    Each example carries a resume_jd_group_id so train/validation/test splits never leak
    examples from the same resume or job description across splits.

    Label index mapping:
      0 -> Exact match
      1 -> Equivalent skill
      2 -> Related skill
      3 -> Mentioned but insufficient evidence
      4 -> Missing
      5 -> Uncertain
    """
    # Format: (group_id, [exact, alias, sem_sim, ctx_sim, ev_sec, exp_ctx, cat_match, neg, learn, imp], label)
    records: List[Tuple[int, List[float], int]] = [
        # Groups 1..24 covering all 6 classes cleanly with disjoint group IDs
        (1, [1, 0, 0.89, 0.84, 1.00, 1.00, 1.0, 0, 0, 1.00], 0),
        (1, [0, 1, 0.82, 0.78, 1.00, 1.00, 1.0, 0, 0, 1.00], 1),
        (1, [0, 0, 0.74, 0.71, 1.00, 0.90, 1.0, 0, 0, 0.75], 2),
        (1, [1, 0, 0.48, 0.42, 0.45, 0.35, 1.0, 0, 0, 1.00], 3),
        (1, [0, 0, 0.19, 0.15, 0.00, 0.00, 0.0, 0, 0, 1.00], 4),
        (1, [0, 0, 0.46, 0.40, 0.35, 0.30, 0.5, 0, 0, 0.75], 5),

        (2, [1, 0, 0.91, 0.87, 0.80, 0.78, 1.0, 0, 0, 1.00], 0),
        (2, [0, 1, 0.86, 0.80, 0.75, 0.72, 1.0, 0, 0, 0.50], 1),
        (2, [0, 0, 0.68, 0.65, 0.75, 0.72, 1.0, 0, 0, 1.00], 2),
        (2, [1, 0, 0.52, 0.45, 0.25, 0.25, 1.0, 0, 1, 0.75], 3),
        (2, [0, 0, 0.14, 0.11, 0.00, 0.00, 0.0, 0, 0, 0.50], 4),
        (2, [0, 0, 0.44, 0.41, 0.35, 0.30, 0.5, 0, 0, 0.75], 5),

        (3, [1, 0, 0.79, 0.75, 0.80, 0.78, 1.0, 0, 0, 0.75], 0),
        (3, [0, 1, 0.88, 0.81, 1.00, 1.00, 1.0, 0, 0, 1.00], 1),
        (3, [0, 0, 0.71, 0.69, 1.00, 0.95, 1.0, 0, 0, 0.50], 2),
        (3, [1, 0, 0.55, 0.30, 0.00, 0.00, 1.0, 1, 0, 1.00], 3),
        (3, [0, 0, 0.22, 0.18, 0.00, 0.00, 0.0, 0, 0, 1.00], 4),
        (3, [0, 0, 0.50, 0.45, 0.45, 0.35, 0.5, 0, 0, 0.75], 5),

        (4, [1, 0, 0.85, 0.83, 1.00, 1.00, 1.0, 0, 0, 1.00], 0),
        (4, [0, 1, 0.80, 0.76, 0.75, 0.72, 1.0, 0, 0, 0.75], 1),
        (4, [0, 0, 0.63, 0.62, 0.80, 0.78, 1.0, 0, 0, 1.00], 2),
        (4, [0, 1, 0.49, 0.40, 0.45, 0.35, 1.0, 0, 0, 0.75], 3),
        (4, [0, 0, 0.16, 0.14, 0.00, 0.00, 0.0, 0, 0, 0.50], 4),
        (4, [0, 0, 0.53, 0.46, 0.45, 0.35, 0.5, 0, 0, 0.75], 5),

        (5, [1, 0, 0.93, 0.89, 1.00, 1.00, 1.0, 0, 0, 1.00], 0),
        (5, [0, 1, 0.78, 0.74, 0.75, 0.72, 1.0, 0, 0, 0.50], 1),
        (5, [0, 0, 0.76, 0.72, 1.00, 1.00, 1.0, 0, 0, 1.00], 2),
        (5, [1, 0, 0.46, 0.38, 0.35, 0.30, 0.5, 0, 0, 1.00], 3),
        (5, [0, 0, 0.25, 0.20, 0.00, 0.00, 0.0, 0, 0, 1.00], 4),
        (5, [0, 0, 0.49, 0.43, 0.35, 0.30, 0.5, 0, 0, 1.00], 5),

        (6, [1, 0, 0.81, 0.77, 1.00, 1.00, 1.0, 0, 0, 0.75], 0),
        (6, [0, 1, 0.84, 0.82, 1.00, 1.00, 1.0, 0, 0, 1.00], 1),
        (6, [0, 0, 0.66, 0.64, 0.75, 0.72, 1.0, 0, 0, 0.50], 2),
        (6, [1, 0, 0.42, 0.35, 0.25, 0.25, 1.0, 0, 1, 1.00], 3),
        (6, [0, 0, 0.12, 0.10, 0.00, 0.00, 0.0, 0, 0, 1.00], 4),
        (6, [0, 0, 0.45, 0.39, 0.35, 0.30, 0.5, 0, 0, 0.75], 5),

        (7, [1, 0, 0.88, 0.85, 0.80, 0.78, 1.0, 0, 0, 1.00], 0),
        (7, [0, 1, 0.83, 0.79, 1.00, 1.00, 1.0, 0, 0, 0.75], 1),
        (7, [0, 0, 0.69, 0.67, 1.00, 0.90, 1.0, 0, 0, 0.75], 2),
        (7, [1, 0, 0.58, 0.41, 0.45, 0.35, 1.0, 0, 0, 1.00], 3),
        (7, [0, 0, 0.28, 0.22, 0.00, 0.00, 0.0, 0, 0, 0.75], 4),
        (7, [0, 0, 0.52, 0.48, 0.50, 0.40, 0.5, 0, 0, 0.75], 5),

        (8, [1, 0, 0.90, 0.86, 1.00, 1.00, 1.0, 0, 0, 1.00], 0),
        (8, [0, 1, 0.77, 0.73, 0.80, 0.78, 1.0, 0, 0, 0.75], 1),
        (8, [0, 0, 0.72, 0.68, 0.80, 0.78, 1.0, 0, 0, 0.50], 2),
        (8, [1, 0, 0.50, 0.28, 0.00, 0.00, 1.0, 1, 0, 1.00], 3),
        (8, [0, 0, 0.17, 0.15, 0.00, 0.00, 0.0, 0, 0, 1.00], 4),
        (8, [0, 0, 0.47, 0.42, 0.45, 0.35, 0.5, 0, 0, 1.00], 5),

        (9, [1, 0, 0.87, 0.81, 1.00, 1.00, 1.0, 0, 0, 1.00], 0),
        (9, [0, 1, 0.86, 0.83, 1.00, 1.00, 1.0, 0, 0, 1.00], 1),
        (9, [0, 0, 0.64, 0.60, 1.00, 0.95, 1.0, 0, 0, 1.00], 2),
        (9, [0, 1, 0.45, 0.37, 0.45, 0.35, 1.0, 0, 0, 0.50], 3),
        (9, [0, 0, 0.21, 0.17, 0.00, 0.00, 0.0, 0, 0, 0.75], 4),
        (9, [0, 0, 0.54, 0.44, 0.35, 0.30, 0.5, 0, 0, 0.50], 5),

        (10, [1, 0, 0.92, 0.88, 1.00, 1.00, 1.0, 0, 0, 1.00], 0),
        (10, [0, 1, 0.81, 0.77, 0.80, 0.78, 1.0, 0, 0, 1.00], 1),
        (10, [0, 0, 0.73, 0.70, 0.75, 0.72, 1.0, 0, 0, 0.75], 2),
        (10, [1, 0, 0.44, 0.39, 0.25, 0.25, 1.0, 0, 1, 0.75], 3),
        (10, [0, 0, 0.18, 0.12, 0.00, 0.00, 0.0, 0, 0, 1.00], 4),
        (10, [0, 0, 0.48, 0.45, 0.35, 0.30, 0.5, 0, 0, 1.00], 5),

        (11, [1, 0, 0.84, 0.80, 0.75, 0.72, 1.0, 0, 0, 1.00], 0),
        (11, [0, 1, 0.79, 0.75, 0.75, 0.72, 1.0, 0, 0, 0.50], 1),
        (11, [0, 0, 0.67, 0.63, 1.00, 0.90, 1.0, 0, 0, 1.00], 2),
        (11, [1, 0, 0.51, 0.42, 0.45, 0.35, 1.0, 0, 0, 0.75], 3),
        (11, [0, 0, 0.26, 0.19, 0.00, 0.00, 0.0, 0, 0, 0.50], 4),
        (11, [0, 0, 0.56, 0.47, 0.35, 0.30, 0.5, 0, 0, 0.75], 5),

        (12, [1, 0, 0.88, 0.84, 1.00, 1.00, 1.0, 0, 0, 0.75], 0),
        (12, [0, 1, 0.82, 0.77, 1.00, 1.00, 1.0, 0, 0, 1.00], 1),
        (12, [0, 0, 0.75, 0.71, 0.80, 0.78, 1.0, 0, 0, 0.50], 2),
        (12, [0, 1, 0.53, 0.40, 0.25, 0.25, 1.0, 0, 1, 1.00], 3),
        (12, [0, 0, 0.15, 0.13, 0.00, 0.00, 0.0, 0, 0, 1.00], 4),
        (12, [0, 0, 0.43, 0.40, 0.50, 0.45, 0.5, 0, 0, 0.50], 5),

        (13, [1, 0, 0.78, 0.74, 1.00, 1.00, 1.0, 0, 0, 1.00], 0),
        (13, [0, 1, 0.85, 0.81, 0.80, 0.78, 1.0, 0, 0, 1.00], 1),
        (13, [0, 0, 0.62, 0.59, 0.75, 0.72, 1.0, 0, 0, 1.00], 2),
        (13, [1, 0, 0.47, 0.36, 0.45, 0.35, 1.0, 0, 0, 1.00], 3),
        (13, [0, 0, 0.24, 0.16, 0.00, 0.00, 0.0, 0, 0, 0.75], 4),
        (13, [0, 0, 0.50, 0.46, 0.35, 0.30, 0.5, 0, 0, 1.00], 5),

        (14, [1, 0, 0.83, 0.79, 0.80, 0.78, 1.0, 0, 0, 1.00], 0),
        (14, [0, 1, 0.80, 0.76, 1.00, 0.90, 1.0, 0, 0, 0.75], 1),
        (14, [0, 0, 0.70, 0.66, 1.00, 1.00, 1.0, 0, 0, 0.75], 2),
        (14, [1, 0, 0.54, 0.32, 0.00, 0.00, 1.0, 1, 0, 0.75], 3),
        (14, [0, 0, 0.20, 0.18, 0.00, 0.00, 0.0, 0, 0, 1.00], 4),
        (14, [0, 0, 0.46, 0.43, 0.45, 0.35, 0.5, 0, 0, 0.75], 5),

        (15, [1, 0, 0.85, 0.82, 1.00, 1.00, 1.0, 0, 0, 0.75], 0),
        (15, [0, 1, 0.87, 0.84, 1.00, 1.00, 1.0, 0, 0, 1.00], 1),
        (15, [0, 0, 0.65, 0.61, 0.80, 0.78, 1.0, 0, 0, 0.50], 2),
        (15, [1, 0, 0.49, 0.41, 0.45, 0.35, 1.0, 0, 0, 0.50], 3),
        (15, [0, 0, 0.11, 0.09, 0.00, 0.00, 0.0, 0, 0, 0.50], 4),
        (15, [0, 0, 0.51, 0.44, 0.35, 0.30, 0.5, 0, 0, 1.00], 5),

        (16, [1, 0, 0.89, 0.86, 1.00, 1.00, 1.0, 0, 0, 1.00], 0),
        (16, [0, 1, 0.76, 0.72, 0.75, 0.72, 1.0, 0, 0, 0.75], 1),
        (16, [0, 0, 0.77, 0.74, 1.00, 1.00, 1.0, 0, 0, 1.00], 2),
        (16, [0, 1, 0.46, 0.38, 0.25, 0.25, 1.0, 0, 1, 0.75], 3),
        (16, [0, 0, 0.29, 0.21, 0.00, 0.00, 0.0, 0, 0, 1.00], 4),
        (16, [0, 0, 0.42, 0.38, 0.35, 0.30, 0.5, 0, 0, 0.75], 5),

        (17, [1, 0, 0.86, 0.81, 0.80, 0.78, 1.0, 0, 0, 1.00], 0),
        (17, [0, 1, 0.84, 0.80, 1.00, 1.00, 1.0, 0, 0, 1.00], 1),
        (17, [0, 0, 0.68, 0.65, 0.75, 0.72, 1.0, 0, 0, 0.75], 2),
        (17, [1, 0, 0.50, 0.43, 0.45, 0.35, 1.0, 0, 0, 1.00], 3),
        (17, [0, 0, 0.13, 0.12, 0.00, 0.00, 0.0, 0, 0, 0.75], 4),
        (17, [0, 0, 0.55, 0.48, 0.50, 0.45, 0.5, 0, 0, 0.75], 5),

        (18, [1, 0, 0.90, 0.85, 1.00, 1.00, 1.0, 0, 0, 1.00], 0),
        (18, [0, 1, 0.79, 0.74, 0.80, 0.78, 1.0, 0, 0, 0.75], 1),
        (18, [0, 0, 0.61, 0.58, 0.75, 0.72, 1.0, 0, 0, 1.00], 2),
        (18, [1, 0, 0.43, 0.35, 0.25, 0.25, 1.0, 0, 1, 1.00], 3),
        (18, [0, 0, 0.23, 0.19, 0.00, 0.00, 0.0, 0, 0, 1.00], 4),
        (18, [0, 0, 0.45, 0.41, 0.35, 0.30, 0.5, 0, 0, 0.50], 5),

        (19, [1, 0, 0.82, 0.78, 0.75, 0.72, 1.0, 0, 0, 0.75], 0),
        (19, [0, 1, 0.85, 0.82, 1.00, 1.00, 1.0, 0, 0, 1.00], 1),
        (19, [0, 0, 0.74, 0.71, 0.80, 0.78, 1.0, 0, 0, 1.00], 2),
        (19, [0, 1, 0.48, 0.39, 0.45, 0.35, 1.0, 0, 0, 0.75], 3),
        (19, [0, 0, 0.17, 0.13, 0.00, 0.00, 0.0, 0, 0, 0.50], 4),
        (19, [0, 0, 0.49, 0.45, 0.45, 0.35, 0.5, 0, 0, 1.00], 5),

        (20, [1, 0, 0.87, 0.83, 1.00, 1.00, 1.0, 0, 0, 1.00], 0),
        (20, [0, 1, 0.81, 0.78, 0.75, 0.72, 1.0, 0, 0, 1.00], 1),
        (20, [0, 0, 0.59, 0.55, 0.75, 0.72, 1.0, 0, 0, 0.75], 2),
        (20, [1, 0, 0.62, 0.58, 0.45, 0.40, 1.0, 0, 0, 1.00], 3),
        (20, [0, 0, 0.31, 0.24, 0.00, 0.00, 0.0, 0, 0, 1.00], 4),
        (20, [0, 0, 0.57, 0.49, 0.35, 0.30, 0.5, 0, 0, 0.75], 5),

        (21, [1, 0, 0.83, 0.79, 0.80, 0.78, 1.0, 0, 0, 1.00], 0),
        (21, [0, 1, 0.82, 0.77, 1.00, 1.00, 1.0, 0, 0, 0.75], 1),
        (21, [0, 0, 0.60, 0.54, 0.80, 0.78, 1.0, 0, 0, 1.00], 2),
        (21, [0, 1, 0.64, 0.56, 0.45, 0.35, 1.0, 0, 0, 0.75], 3),
        (21, [0, 0, 0.27, 0.23, 0.00, 0.00, 0.0, 0, 0, 0.75], 4),
        (21, [0, 0, 0.41, 0.37, 0.35, 0.30, 0.5, 0, 0, 0.50], 5),

        (22, [1, 0, 0.85, 0.82, 1.00, 1.00, 1.0, 0, 0, 0.75], 0),
        (22, [0, 1, 0.84, 0.80, 0.80, 0.78, 1.0, 0, 0, 1.00], 1),
        (22, [0, 0, 0.66, 0.62, 0.75, 0.72, 1.0, 0, 0, 0.75], 2),
        (22, [1, 0, 0.45, 0.37, 0.25, 0.25, 1.0, 0, 1, 1.00], 3),
        (22, [0, 0, 0.18, 0.14, 0.00, 0.00, 0.0, 0, 0, 1.00], 4),
        (22, [0, 0, 0.54, 0.50, 0.45, 0.35, 1.0, 0, 0, 1.00], 5),

        (23, [1, 0, 0.90, 0.86, 1.00, 1.00, 1.0, 0, 0, 1.00], 0),
        (23, [0, 1, 0.82, 0.77, 1.00, 1.00, 1.0, 0, 0, 1.00], 1),
        (23, [0, 0, 0.71, 0.67, 1.00, 0.90, 1.0, 0, 0, 0.75], 2),
        (23, [1, 0, 0.52, 0.44, 0.45, 0.35, 1.0, 0, 0, 0.75], 3),
        (23, [0, 0, 0.19, 0.16, 0.00, 0.00, 0.0, 0, 0, 0.50], 4),
        (23, [0, 0, 0.34, 0.26, 0.35, 0.30, 0.0, 0, 0, 1.00], 5),

        (24, [1, 0, 0.88, 0.84, 0.80, 0.78, 1.0, 0, 0, 1.00], 0),
        (24, [0, 1, 0.79, 0.75, 0.75, 0.72, 1.0, 0, 0, 0.75], 1),
        (24, [0, 0, 0.67, 0.63, 0.80, 0.78, 1.0, 0, 0, 0.75], 2),
        (24, [1, 0, 0.49, 0.41, 0.45, 0.35, 1.0, 0, 0, 0.50], 3),
        (24, [0, 0, 0.16, 0.13, 0.00, 0.00, 0.0, 0, 0, 1.00], 4),
        (24, [0, 0, 0.47, 0.42, 0.35, 0.30, 0.5, 0, 0, 0.75], 5),
    ]

    groups = np.array([r[0] for r in records], dtype=np.int32)
    X = np.array([r[1] for r in records], dtype=np.float32)
    y = np.array([r[2] for r in records], dtype=np.int32)
    return X, y, groups


def train_and_evaluate_model(save_artifacts: bool = True) -> dict:
    """
    Train XGBoost requirement matcher with strict group-based train/val/test splitting
    (preventing leakage across examples from the same resume/JD), calibrate probabilities on the
    validation split, and evaluate genuine metrics on the held-out test split.
    """
    import joblib
    from sklearn.calibration import CalibratedClassifierCV
    from sklearn.frozen import FrozenEstimator
    from sklearn.model_selection import GroupShuffleSplit
    from xgboost import XGBClassifier

    X, y, groups = build_labelled_dataset()

    # 1. Hold out 25% of groups as strictly unseen test set
    gss_test = GroupShuffleSplit(n_splits=1, test_size=0.25, random_state=42)
    train_val_idx, test_idx = next(gss_test.split(X, y, groups=groups))

    X_tv, y_tv, g_tv = X[train_val_idx], y[train_val_idx], groups[train_val_idx]
    X_test, y_test, g_test = X[test_idx], y[test_idx], groups[test_idx]

    # 2. Split remaining groups into train (75%) and calibration validation (25%)
    gss_val = GroupShuffleSplit(n_splits=1, test_size=0.25, random_state=42)
    train_idx, val_idx = next(gss_val.split(X_tv, y_tv, groups=g_tv))

    X_train, y_train, g_train = X_tv[train_idx], y_tv[train_idx], g_tv[train_idx]
    X_val, y_val, g_val = X_tv[val_idx], y_tv[val_idx], g_tv[val_idx]

    # Assert zero group leakage
    assert set(g_train).isdisjoint(set(g_val))
    assert set(g_train).isdisjoint(set(g_test))
    assert set(g_val).isdisjoint(set(g_test))

    base_model = XGBClassifier(
        n_estimators=90,
        max_depth=4,
        learning_rate=0.08,
        subsample=0.9,
        colsample_bytree=0.9,
        eval_metric="mlogloss",
        random_state=42,
    )
    base_model.fit(X_train, y_train)

    # Calibrate probabilities using validation split only
    calibrated_model = CalibratedClassifierCV(
        estimator=FrozenEstimator(base_model),
        method="sigmoid",
        cv=3,
    )
    calibrated_model.fit(X_val, y_val)

    y_pred = calibrated_model.predict(X_test)
    y_prob = calibrated_model.predict_proba(X_test)

    metrics = compute_classification_metrics(y_test, y_pred, y_prob, CLASS_NAMES)
    metrics.update(
        {
            "dataset_total_samples": int(len(y)),
            "train_samples": int(len(y_train)),
            "validation_samples": int(len(y_val)),
            "test_samples": int(len(y_test)),
            "train_groups": int(len(set(g_train))),
            "validation_groups": int(len(set(g_val))),
            "test_groups": int(len(set(g_test))),
            "leakage_verified_disjoint_groups": True,
            "calibration_method": "sigmoid_on_validation_split",
            "feature_names": FEATURE_NAMES,
        }
    )

    if save_artifacts:
        ARTIFACT_DIR.mkdir(parents=True, exist_ok=True)
        joblib.dump(
            {
                "base_model": base_model,
                "calibrated_model": calibrated_model,
                "class_names": CLASS_NAMES,
                "feature_names": FEATURE_NAMES,
            },
            MODEL_PATH,
        )
        base_model.get_booster().save_model(BOOSTER_PATH)
        cal_ab = [
            (float(cal.a_), float(cal.b_))
            for cal in calibrated_model.calibrated_classifiers_[0].calibrators
        ]
        CALIBRATOR_PATH.write_text(json.dumps({"sigmoid_ab": cal_ab}), encoding="utf-8")
        METRICS_PATH.write_text(json.dumps(metrics, indent=2), encoding="utf-8")
        logger.info("Trained and saved XGBoost matcher (test macro F1=%.4f).", metrics["macro_f1"])

    return {
        "base_model": base_model,
        "calibrated_model": calibrated_model,
        "metrics": metrics,
    }
