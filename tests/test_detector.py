"""Tests for Isolation Forest scoring and missing-model rules-only fallback."""

from pathlib import Path

from backend.config import PROJECT_ROOT
from backend.detector import AnomalyDetector
from backend.features import BehaviorFeatures


def test_loaded_model_scores_and_never_labels_probability() -> None:
    detector = AnomalyDetector(
        model_path=PROJECT_ROOT / "ml" / "artifacts" / "model.joblib",
        meta_path=PROJECT_ROOT / "ml" / "artifacts" / "model_meta.json",
    )
    assert detector.mode == "isolation_forest"

    benign = BehaviorFeatures(
        requests_per_window=6,
        mean_interval_s=3.8,
        std_interval_s=1.1,
        repeated_route_ratio=0.4,
        burst_count=0,
        error_rate=0.0,
        observation_count=6,
        window_seconds=60,
    )
    scraper = BehaviorFeatures(
        requests_per_window=30,
        mean_interval_s=0.12,
        std_interval_s=0.04,
        repeated_route_ratio=0.96,
        burst_count=26,
        error_rate=0.22,
        observation_count=30,
        window_seconds=60,
    )
    res_benign = detector.score(benign)
    res_scraper = detector.score(scraper)
    assert res_scraper.anomaly_score > res_benign.anomaly_score
    assert res_scraper.is_anomalous is True
    assert "not a probability" in res_scraper.score_explanation.lower()
    assert res_scraper.to_dict()["is_probability"] is False


def test_missing_model_activates_clear_rules_fallback(tmp_path: Path) -> None:
    detector = AnomalyDetector(
        model_path=tmp_path / "does_not_exist.joblib",
        meta_path=tmp_path / "does_not_exist.json",
    )
    assert detector.mode == "rules_only_fallback"
    assert detector.get_status()["degraded"] is True
    assert detector.degraded_reason is not None

    scraper = BehaviorFeatures(
        requests_per_window=28,
        mean_interval_s=0.15,
        std_interval_s=0.05,
        repeated_route_ratio=0.95,
        burst_count=22,
        error_rate=0.25,
        observation_count=28,
        window_seconds=60,
    )
    res = detector.score(scraper)
    assert res.detector_mode == "rules_only_fallback"
    assert res.is_anomalous is True
    assert res.signal_count >= 2
