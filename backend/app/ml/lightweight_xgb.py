"""Pure-NumPy/Python XGBoost JSON booster inference and exact TreeSHAP for low-memory deployments."""

from __future__ import annotations

import json
from pathlib import Path
from typing import List, Sequence, Tuple

import numpy as np


def load_json_booster(booster_path: Path) -> dict:
    """Load trees and class mapping from an XGBoost JSON model file."""
    data = json.loads(booster_path.read_text(encoding="utf-8"))
    learner = data["learner"]
    gb_model = learner["gradient_booster"]["model"]
    num_class = int(learner["learner_model_param"]["num_class"])
    trees = gb_model["trees"]
    tree_info = [int(c) for c in gb_model["tree_info"]]
    return {
        "num_class": num_class,
        "trees": trees,
        "tree_info": tree_info,
    }


def predict_raw_probs(json_booster: dict, x_row: np.ndarray) -> np.ndarray:
    """Compute multiclass softprob probabilities directly from XGBoost JSON trees."""
    x = np.asarray(x_row, dtype=np.float64).ravel()
    num_class = json_booster["num_class"]
    logits = np.zeros(num_class, dtype=np.float64)

    for tree, cls_idx in zip(json_booster["trees"], json_booster["tree_info"]):
        lc = tree["left_children"]
        rc = tree["right_children"]
        si = tree["split_indices"]
        sc = tree["split_conditions"]
        node = 0
        while lc[node] != -1:
            node = lc[node] if x[si[node]] < sc[node] else rc[node]
        logits[cls_idx] += sc[node]

    shifted = logits - np.max(logits)
    exp_vals = np.exp(shifted)
    return exp_vals / np.sum(exp_vals)


def _extend_path(path: List[List[float]], pzero: float, pone: float, feat: int) -> List[List[float]]:
    d = len(path)
    out = [p[:] for p in path] + [[float(feat), pzero, pone, 1.0 if d == 0 else 0.0]]
    for i in range(d - 1, -1, -1):
        out[i + 1][3] += pone * out[i][3] * (i + 1) / (d + 1)
        out[i][3] = pzero * out[i][3] * (d - i) / (d + 1)
    return out


def _unwind_path(path: List[List[float]], idx: int) -> List[List[float]]:
    d = len(path) - 1
    n = path[idx][2]
    z = path[idx][1]
    out = [p[:] for p in path]
    next_one = out[d][3]
    if n != 0.0:
        for i in range(d - 1, -1, -1):
            tmp = out[i][3]
            out[i][3] = next_one * (d + 1) / ((i + 1) * n)
            next_one = tmp - out[i][3] * z * (d - i) / (d + 1)
    else:
        for i in range(d - 1, -1, -1):
            out[i][3] = out[i][3] * (d + 1) / (z * (d - i))
    for i in range(idx, d):
        out[i][0], out[i][1], out[i][2] = out[i + 1][0], out[i + 1][1], out[i + 1][2]
    return out[:-1]


def _unwound_path_sum(path: List[List[float]], idx: int) -> float:
    d = len(path) - 1
    n = path[idx][2]
    z = path[idx][1]
    total = 0.0
    next_one = path[d][3]
    if n != 0.0:
        for i in range(d - 1, -1, -1):
            w = next_one * (d + 1) / ((i + 1) * n)
            total += w
            next_one = path[i][3] - w * z * (d - i) / (d + 1)
    else:
        for i in range(d - 1, -1, -1):
            total += path[i][3] * (d + 1) / (z * (d - i))
    return total


def _tree_shap_accumulate(tree: dict, x: np.ndarray, phi: np.ndarray) -> None:
    lc = tree["left_children"]
    rc = tree["right_children"]
    si = tree["split_indices"]
    sc = tree["split_conditions"]
    sh = tree["sum_hessian"]

    def recurse(node: int, path: List[List[float]], pz: float, po: float, pfeat: int) -> None:
        cur = _extend_path(path, pz, po, pfeat)
        if lc[node] == -1:
            leaf_val = sc[node]
            for i in range(1, len(cur)):
                w = _unwound_path_sum(cur, i)
                phi[int(cur[i][0])] += w * (cur[i][2] - cur[i][1]) * leaf_val
            return

        feat = si[node]
        hot, cold = (lc[node], rc[node]) if x[feat] < sc[node] else (rc[node], lc[node])
        cov = sh[node] or 1.0
        iz, io, found_idx = 1.0, 1.0, -1
        for i in range(1, len(cur)):
            if int(cur[i][0]) == feat:
                found_idx = i
                break
        if found_idx != -1:
            iz, io = cur[found_idx][1], cur[found_idx][2]
            cur = _unwind_path(cur, found_idx)
        recurse(hot, cur, iz * (sh[hot] / cov), io, feat)
        recurse(cold, cur, iz * (sh[cold] / cov), 0.0, feat)

    recurse(0, [], 1.0, 1.0, -1)


def compute_json_tree_shap(
    json_booster: dict,
    x_row: np.ndarray,
    predicted_class_idx: int,
    num_features: int,
) -> np.ndarray:
    """Compute exact TreeSHAP feature contributions for one class using XGBoost JSON trees."""
    x = np.asarray(x_row, dtype=np.float64).ravel()
    phi = np.zeros(num_features, dtype=np.float64)
    for tree, cls_idx in zip(json_booster["trees"], json_booster["tree_info"]):
        if cls_idx == predicted_class_idx:
            _tree_shap_accumulate(tree, x, phi)
    return phi
