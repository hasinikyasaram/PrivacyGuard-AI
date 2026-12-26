"""Reproducible training script for PrivacyGuard AI Isolation Forest detector.

Usage:
    python -m ml.train
"""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path

import joblib
import numpy as np
from sklearn.ensemble import IsolationForest
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler

from backend.features import FEATURE_NAMES
from ml.data_gen import generate_training_set, generate_validation_set

PROJECT_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_ARTIFACTS_DIR = PROJECT_ROOT / "ml" / "artifacts"
RANDOM_SEED = 42


def _safe_div(num: float, den: float) -> float:
    return num / den if den > 0 else 0.0


def train_and_save(artifacts_dir: Path = DEFAULT_ARTIFACTS_DIR) -> dict[str, object]:
    artifacts_dir.mkdir(parents=True, exist_ok=True)
    model_path = artifacts_dir / "model.joblib"
    meta_path = artifacts_dir / "model_meta.json"

    train_samples = generate_training_set(seed=101, window_seconds=60)
    val_samples = generate_validation_set(seed=202, window_seconds=60)

    X_train = np.vstack([s.features.to_vector() for s in train_samples])
    X_val = np.vstack([s.features.to_vector() for s in val_samples])
    y_val = np.array([1 if s.is_abusive else 0 for s in val_samples], dtype=np.int64)

    # Train strictly on representative legitimate sessions.
    pipeline = Pipeline(
        steps=[
            ("scaler", StandardScaler()),
            (
                "isolation_forest",
                IsolationForest(
                    n_estimators=200,
                    max_samples="auto",
                    contamination=0.05,
                    random_state=RANDOM_SEED,
                ),
            ),
        ]
    )
    pipeline.fit(X_train)

    # Invert decision_function so higher means more anomalous.
    train_raw = -pipeline.decision_function(X_train)
    val_raw = -pipeline.decision_function(X_val)

    # Robust normalization bounds derived from training + validation spread.
    norm_min = float(np.percentile(train_raw, 1))
    norm_max = float(np.percentile(np.concatenate([train_raw, val_raw]), 99))
    if norm_max - norm_min < 1e-6:
        norm_max = norm_min + 1.0

    val_scaled = np.clip((val_raw - norm_min) / (norm_max - norm_min), 0.0, 1.0)

    # Select anomaly threshold on the validation set:
    # Prefer the threshold maximizing F1 subject to benign FPR <= 10%.
    best_threshold = 0.55
    best_f1 = -1.0
    best_metrics: dict[str, float] = {}
    for candidate in np.linspace(0.25, 0.85, 61):
        preds = (val_scaled >= candidate).astype(np.int64)
        tp = int(np.sum((preds == 1) & (y_val == 1)))
        fp = int(np.sum((preds == 1) & (y_val == 0)))
        tn = int(np.sum((preds == 0) & (y_val == 0)))
        fn = int(np.sum((preds == 0) & (y_val == 1)))
        precision = _safe_div(tp, tp + fp)
        recall = _safe_div(tp, tp + fn)
        f1 = _safe_div(2 * precision * recall, precision + recall)
        fpr = _safe_div(fp, fp + tn)
        if fpr <= 0.10 and f1 > best_f1:
            best_f1 = f1
            best_threshold = float(candidate)
            best_metrics = {
                "precision": round(precision, 4),
                "recall": round(recall, 4),
                "f1": round(f1, 4),
                "fpr": round(fpr, 4),
            }

    if best_f1 < 0:
        # Fallback to 95th percentile of benign validation scores.
        benign_scores = val_scaled[y_val == 0]
        best_threshold = float(np.percentile(benign_scores, 95))

    monitor_threshold = max(0.15, round(best_threshold - 0.14, 4))
    anomaly_threshold = round(best_threshold, 4)

    train_counts: dict[str, int] = {}
    for s in train_samples:
        train_counts[s.category] = train_counts.get(s.category, 0) + 1

    meta: dict[str, object] = {
        "model_version": "iforest-v1.0",
        "trained_at": datetime.now(timezone.utc).isoformat(),
        "random_seed": RANDOM_SEED,
        "feature_names": list(FEATURE_NAMES),
        "window_seconds": 60,
        "training_session_count": len(train_samples),
        "training_category_counts": train_counts,
        "validation_session_count": len(val_samples),
        "score_norm_min": round(norm_min, 6),
        "score_norm_max": round(norm_max, 6),
        "monitor_threshold": monitor_threshold,
        "anomaly_threshold": anomaly_threshold,
        "validation_selection_metrics": best_metrics,
        "note": (
            "Isolation Forest trained exclusively on synthetic legitimate sessions "
            "(normal shoppers, fast shoppers, authorized bots). Thresholds selected "
            "on a disjoint synthetic validation split. Score is NOT a probability."
        ),
    }

    joblib.dump(pipeline, model_path)
    meta_path.write_text(json.dumps(meta, indent=2), encoding="utf-8")
    return meta


if __name__ == "__main__":
    result = train_and_save()
    print(json.dumps(result, indent=2))
