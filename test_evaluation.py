"""Tests for evaluation metrics computation (including zero-denominator safety)."""

from ml.evaluate import compute_classification_metrics, run_evaluation


def test_zero_denominator_safety() -> None:
    metrics = compute_classification_metrics(
        labels=[False, False, False],
        predictions=[False, False, False],
        latencies_ms=[1.0, 1.0, 1.0],
    )
    assert metrics["precision"] == 0.0
    assert metrics["recall"] == 0.0
    assert metrics["f1"] == 0.0
    assert metrics["false_positive_rate"] == 0.0
    assert metrics["accuracy"] == 1.0


def test_evaluation_pipeline_outputs_required_structure(tmp_path) -> None:
    report = run_evaluation(artifacts_dir=tmp_path)
    assert report["dataset"]["total_test_sessions"] == 300
    assert "rate_threshold_baseline" in report["approaches"]
    assert "behavioral_rules" in report["approaches"]
    assert "isolation_forest_plus_policy" in report["approaches"]
    assert "synthetic" in report["synthetic_disclaimer"].lower()
