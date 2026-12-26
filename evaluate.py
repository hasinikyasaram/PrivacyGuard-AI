"""Reproducible held-out evaluation comparing three detection approaches:
A. Simple rate threshold baseline
B. Behavioral rules (corroborating signals without ML)
C. Isolation Forest + behavioral policy (PrivacyGuard AI)

Usage:
    python -m ml.evaluate
"""

from __future__ import annotations

import json
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Callable

from backend.detector import AnomalyDetector, compute_corroborating_signals
from ml.data_gen import SessionSample, generate_test_set

PROJECT_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_ARTIFACTS_DIR = PROJECT_ROOT / "ml" / "artifacts"


def _safe_div(num: float, den: float) -> float:
    return num / den if den > 0 else 0.0


def compute_classification_metrics(
    labels: list[bool],
    predictions: list[bool],
    latencies_ms: list[float],
) -> dict[str, object]:
    """Compute binary confusion matrix and standard metrics safely."""
    tp = sum(1 for y, p in zip(labels, predictions) if y and p)
    fp = sum(1 for y, p in zip(labels, predictions) if (not y) and p)
    tn = sum(1 for y, p in zip(labels, predictions) if (not y) and (not p))
    fn = sum(1 for y, p in zip(labels, predictions) if y and (not p))

    precision = _safe_div(tp, tp + fp)
    recall = _safe_div(tp, tp + fn)
    fpr = _safe_div(fp, fp + tn)
    accuracy = _safe_div(tp + tn, len(labels))
    f1 = _safe_div(2 * precision * recall, precision + recall)
    avg_latency = _safe_div(sum(latencies_ms), len(latencies_ms))

    return {
        "tp": tp,
        "fp": fp,
        "tn": tn,
        "fn": fn,
        "precision": round(precision, 4),
        "recall": round(recall, 4),
        "false_positive_rate": round(fpr, 4),
        "accuracy": round(accuracy, 4),
        "f1": round(f1, 4),
        "avg_latency_ms": round(avg_latency, 4),
        "confusion_matrix": {
            "actual_abusive_pred_limited": tp,
            "actual_benign_pred_limited": fp,
            "actual_benign_pred_allowed": tn,
            "actual_abusive_pred_allowed": fn,
        },
    }


def _evaluate_approach(
    samples: list[SessionSample],
    predictor: Callable[[SessionSample], bool],
) -> tuple[dict[str, object], list[dict[str, object]]]:
    labels: list[bool] = []
    preds: list[bool] = []
    latencies: list[float] = []
    per_cat: dict[str, dict[str, int]] = {}

    for sample in samples:
        t0 = time.perf_counter()
        pred = predictor(sample)
        dt_ms = (time.perf_counter() - t0) * 1000.0
        labels.append(sample.is_abusive)
        preds.append(pred)
        latencies.append(dt_ms)

        bucket = per_cat.setdefault(
            sample.category,
            {"total": 0, "flagged": 0, "allowed": 0, "is_abusive": int(sample.is_abusive)},
        )
        bucket["total"] += 1
        if pred:
            bucket["flagged"] += 1
        else:
            bucket["allowed"] += 1

    metrics = compute_classification_metrics(labels, preds, latencies)
    breakdown: list[dict[str, object]] = []
    for cat, stats in sorted(per_cat.items()):
        total = stats["total"]
        flagged = stats["flagged"]
        is_abusive = bool(stats["is_abusive"])
        breakdown.append(
            {
                "category": cat,
                "ground_truth": "abusive" if is_abusive else "legitimate",
                "total": total,
                "flagged": flagged,
                "allowed": stats["allowed"],
                "flag_rate": round(_safe_div(flagged, total), 4),
                "correct_rate": round(
                    _safe_div(flagged if is_abusive else stats["allowed"], total), 4
                ),
            }
        )
    return metrics, breakdown


def run_evaluation(artifacts_dir: Path = DEFAULT_ARTIFACTS_DIR) -> dict[str, object]:
    artifacts_dir.mkdir(parents=True, exist_ok=True)
    model_path = artifacts_dir / "model.joblib"
    meta_path = artifacts_dir / "model_meta.json"
    eval_path = artifacts_dir / "evaluation.json"

    detector = AnomalyDetector(model_path=model_path, meta_path=meta_path)
    test_samples = generate_test_set(seed=303, window_seconds=60)

    # A. Rate threshold baseline (requests_per_window >= 20)
    def rate_baseline(sample: SessionSample) -> bool:
        return sample.features.requests_per_window >= 20.0

    # B. Behavioral rules (corroborating signals without ML, respecting verified auth quota)
    def behavioral_rules(sample: SessionSample) -> bool:
        if sample.verified_integration and sample.features.requests_per_window <= 20:
            return False
        signals = compute_corroborating_signals(sample.features, auth_status=sample.auth_status)
        return len(signals) >= 2

    # C. Isolation Forest + behavioral policy (never restricts on anomaly score alone)
    def ml_policy(sample: SessionSample) -> bool:
        if sample.verified_integration and sample.features.requests_per_window <= 20:
            return False
        if sample.auth_status == "invalid_credential" and sample.features.requests_per_window >= 4:
            return True
        res = detector.score(sample.features, auth_status=sample.auth_status)
        if res.detector_mode == "isolation_forest":
            return (res.is_anomalous and res.signal_count >= 1) or res.signal_count >= 3
        return res.signal_count >= 2

    rate_metrics, rate_breakdown = _evaluate_approach(test_samples, rate_baseline)
    rules_metrics, rules_breakdown = _evaluate_approach(test_samples, behavioral_rules)
    ml_metrics, ml_breakdown = _evaluate_approach(test_samples, ml_policy)

    category_counts: dict[str, int] = {}
    unseen_count = 0
    for s in test_samples:
        category_counts[s.category] = category_counts.get(s.category, 0) + 1
        if s.is_unseen_variant:
            unseen_count += 1

    # Honest automated comparison summary (never claim ML wins if it doesn't).
    ml_f1 = float(ml_metrics["f1"])  # type: ignore[arg-type]
    rules_f1 = float(rules_metrics["f1"])  # type: ignore[arg-type]
    rate_f1 = float(rate_metrics["f1"])  # type: ignore[arg-type]
    if ml_f1 > max(rules_f1, rate_f1):
        comparison_note = (
            f"On this synthetic held-out set, Isolation Forest + policy achieved F1 {ml_f1:.3f}, "
            f"outperforming behavioral rules ({rules_f1:.3f}) and the rate baseline ({rate_f1:.3f})."
        )
    elif ml_f1 == rules_f1 and ml_f1 >= rate_f1:
        comparison_note = (
            f"On this synthetic held-out set, Isolation Forest + policy tied behavioral rules "
            f"(F1 {ml_f1:.3f}) and met or exceeded the rate baseline ({rate_f1:.3f})."
        )
    else:
        comparison_note = (
            f"On this synthetic held-out set, Isolation Forest + policy (F1 {ml_f1:.3f}) did not "
            f"outperform every simpler baseline (rules F1 {rules_f1:.3f}, rate F1 {rate_f1:.3f}). "
            "ML adds unsupervised novelty visibility rather than replacing deterministic safeguards."
        )

    report: dict[str, object] = {
        "evaluated_at": datetime.now(timezone.utc).isoformat(),
        "detector_mode": detector.mode,
        "model_version": detector.model_version,
        "dataset": {
            "type": "synthetic_held_out",
            "random_seed": 303,
            "total_test_sessions": len(test_samples),
            "legitimate_sessions": sum(1 for s in test_samples if not s.is_abusive),
            "abusive_sessions": sum(1 for s in test_samples if s.is_abusive),
            "unseen_variant_sessions": unseen_count,
            "category_counts": category_counts,
            "description": (
                "Disjoint session-level synthetic test set: 100 normal shoppers, 50 fast shoppers "
                "(including 15 unseen bursty comparison shoppers), 50 authorized inventory bots, and "
                "100 abusive simulated sessions (60 scrapers, 20 slow enumeration scrapers, "
                "20 invalid-credential probes). Labels are never supplied to detector inputs."
            ),
        },
        "primary_approach": "isolation_forest_plus_policy",
        "approaches": {
            "rate_threshold_baseline": {
                "label": "Rate Threshold Baseline",
                "description": "Flags sessions with >= 20 requests in the 60s window.",
                "metrics": rate_metrics,
                "by_category": rate_breakdown,
            },
            "behavioral_rules": {
                "label": "Behavioral Rules",
                "description": "Requires >= 2 corroborating signals; respects verified bot quota.",
                "metrics": rules_metrics,
                "by_category": rules_breakdown,
            },
            "isolation_forest_plus_policy": {
                "label": "Isolation Forest + Policy",
                "description": "Combines Isolation Forest anomaly scoring with corroborating signals and verified-auth quotas.",
                "metrics": ml_metrics,
                "by_category": ml_breakdown,
            },
        },
        "comparison_note": comparison_note,
        "synthetic_disclaimer": (
            "These metrics are measured on synthetic traffic sessions and do NOT establish "
            "real-world production accuracy. Real deployments require site-specific labeled baselines "
            "and ongoing false-positive monitoring."
        ),
    }

    eval_path.write_text(json.dumps(report, indent=2), encoding="utf-8")
    return report


if __name__ == "__main__":
    output = run_evaluation()
    print(json.dumps(output, indent=2))
