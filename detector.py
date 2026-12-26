"""Anomaly detector wrapper with Scikit-learn Isolation Forest and rules fallback.

Important: Isolation Forest outputs an anomaly score derived from average path
length in isolation trees — it is NOT a calibrated probability that a visitor
is a bot.
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import joblib
import numpy as np

from backend.features import BehaviorFeatures, FEATURE_NAMES


@dataclass(frozen=True)
class DetectionResult:
    anomaly_score: float  # Scaled indicator (higher = more unusual relative to training baseline). NOT a probability.
    raw_model_score: float | None
    is_anomalous: bool
    is_monitor_worthy: bool
    detector_mode: str  # "isolation_forest" | "rules_only_fallback"
    model_version: str | None
    degraded_reason: str | None
    corroborating_signals: tuple[str, ...]
    signal_count: int
    score_explanation: str

    def to_dict(self) -> dict[str, Any]:
        return {
            "anomaly_score": round(self.anomaly_score, 4),
            "raw_model_score": round(self.raw_model_score, 4) if self.raw_model_score is not None else None,
            "is_anomalous": self.is_anomalous,
            "is_monitor_worthy": self.is_monitor_worthy,
            "detector_mode": self.detector_mode,
            "model_version": self.model_version,
            "degraded_reason": self.degraded_reason,
            "corroborating_signals": list(self.corroborating_signals),
            "signal_count": self.signal_count,
            "score_explanation": self.score_explanation,
            "is_probability": False,
        }


def compute_corroborating_signals(
    features: BehaviorFeatures,
    auth_status: str = "none",
) -> tuple[str, ...]:
    """Identify independent behavioral signals from sanitized features.

    Used by both the Isolation Forest policy layer and the rules-only fallback
    so restrictions are never triggered by a single anomaly score alone.
    """
    signals: list[str] = []
    if features.requests_per_window >= 20:
        signals.append("elevated_request_rate")
    if features.observation_count >= 5 and features.mean_interval_s <= 0.45:
        signals.append("short_inter_request_interval")
    if features.burst_count >= 4:
        signals.append("rapid_burst_activity")
    if features.observation_count >= 6 and features.repeated_route_ratio >= 0.85:
        signals.append("high_route_repetition")
    if features.observation_count >= 4 and features.error_rate >= 0.20:
        signals.append("elevated_error_rate")
    if auth_status == "invalid_credential":
        signals.append("invalid_integration_credential")
    return tuple(signals)


class AnomalyDetector:
    """Loads a trained Isolation Forest artifact or falls back cleanly to rules."""

    def __init__(
        self,
        model_path: Path,
        meta_path: Path,
        force_fallback: bool = False,
    ) -> None:
        self.model_path = Path(model_path)
        self.meta_path = Path(meta_path)
        self.pipeline: Any | None = None
        self.meta: dict[str, Any] = {}
        self.mode: str = "rules_only_fallback"
        self.degraded_reason: str | None = None

        # Default thresholds (overridden by validation-selected metadata when model loads).
        self.monitor_threshold: float = 0.48
        self.anomaly_threshold: float = 0.60
        self.raw_min: float = -0.35
        self.raw_max: float = 0.35
        self.model_version: str | None = None

        if force_fallback:
            self.degraded_reason = "Rules-only fallback explicitly requested."
            return

        self._load_model()

    def _load_model(self) -> None:
        if not self.model_path.exists():
            self.degraded_reason = (
                f"Trained model artifact not found at {self.model_path.name}. "
                "Running in degraded rules-only fallback mode. Run `python -m ml.train` to restore ML scoring."
            )
            return
        try:
            self.pipeline = joblib.load(self.model_path)
            if self.meta_path.exists():
                self.meta = json.loads(self.meta_path.read_text(encoding="utf-8"))
                self.monitor_threshold = float(self.meta.get("monitor_threshold", self.monitor_threshold))
                self.anomaly_threshold = float(self.meta.get("anomaly_threshold", self.anomaly_threshold))
                self.raw_min = float(self.meta.get("score_norm_min", self.raw_min))
                self.raw_max = float(self.meta.get("score_norm_max", self.raw_max))
                self.model_version = str(self.meta.get("model_version", "iso-v1"))
            else:
                self.model_version = "iso-v1"
            self.mode = "isolation_forest"
            self.degraded_reason = None
        except Exception as exc:  # pragma: no cover - defensive load guard
            self.pipeline = None
            self.mode = "rules_only_fallback"
            self.degraded_reason = (
                f"Failed to load Isolation Forest model ({type(exc).__name__}). "
                "Running in degraded rules-only fallback mode."
            )

    def _normalize_raw_score(self, raw_anomaly: float) -> float:
        """Map inverted decision_function (-decision_function) to a readable 0..1 relative scale.

        Note: this min-max scaling is strictly for dashboard readability; it is
        NOT a probability or confidence percentage.
        """
        span = max(1e-6, self.raw_max - self.raw_min)
        scaled = (raw_anomaly - self.raw_min) / span
        return float(np.clip(scaled, 0.0, 1.0))

    def score(
        self,
        features: BehaviorFeatures,
        auth_status: str = "none",
    ) -> DetectionResult:
        signals = compute_corroborating_signals(features, auth_status=auth_status)

        # Very early cold-start sessions avoid noisy anomaly alerts.
        if features.observation_count < 3:
            cold_explanation = (
                "Insufficient observations (<3 requests) in current window to assess "
                "behavioral anomaly reliably. Continuing to observe."
            )
            if auth_status == "invalid_credential":
                cold_explanation = (
                    "Invalid integration credential observed on an early request. "
                    "Monitoring while collecting additional behavioral evidence."
                )
            return DetectionResult(
                anomaly_score=0.0,
                raw_model_score=None,
                is_anomalous=False,
                is_monitor_worthy=auth_status == "invalid_credential",
                detector_mode=self.mode,
                model_version=self.model_version,
                degraded_reason=self.degraded_reason,
                corroborating_signals=signals,
                signal_count=len(signals),
                score_explanation=cold_explanation,
            )

        if self.mode == "isolation_forest" and self.pipeline is not None:
            vec = features.to_vector().reshape(1, -1)
            # decision_function > 0 means typical (inlier); < 0 means more isolated (outlier).
            raw_decision = float(self.pipeline.decision_function(vec)[0])
            raw_anomaly = -raw_decision
            scaled_score = self._normalize_raw_score(raw_anomaly)
            is_anom = scaled_score >= self.anomaly_threshold
            is_mon = scaled_score >= self.monitor_threshold
            explanation = (
                f"Isolation Forest anomaly indicator {scaled_score:.2f} "
                f"(threshold {self.anomaly_threshold:.2f}, monitor {self.monitor_threshold:.2f}). "
                "Measures how unusual this session's behavioral vector is relative to legitimate "
                "training traffic — NOT a probability that the visitor is a bot."
            )
            return DetectionResult(
                anomaly_score=scaled_score,
                raw_model_score=raw_anomaly,
                is_anomalous=is_anom,
                is_monitor_worthy=is_mon,
                detector_mode="isolation_forest",
                model_version=self.model_version,
                degraded_reason=None,
                corroborating_signals=signals,
                signal_count=len(signals),
                score_explanation=explanation,
            )

        # Rules-only fallback mode: derive a bounded heuristic indicator strictly
        # from corroborating signals, and label the degraded state clearly.
        heuristic_score = min(1.0, len(signals) * 0.24)
        is_anom = len(signals) >= 2
        is_mon = len(signals) >= 1
        explanation = (
            f"Rules-only fallback indicator {heuristic_score:.2f} based on {len(signals)} "
            "behavioral signal(s). ML model is unavailable, so scoring relies solely on "
            "transparent heuristics — NOT a probability."
        )
        return DetectionResult(
            anomaly_score=heuristic_score,
            raw_model_score=None,
            is_anomalous=is_anom,
            is_monitor_worthy=is_mon,
            detector_mode="rules_only_fallback",
            model_version=None,
            degraded_reason=self.degraded_reason,
            corroborating_signals=signals,
            signal_count=len(signals),
            score_explanation=explanation,
        )

    def get_status(self) -> dict[str, Any]:
        return {
            "mode": self.mode,
            "model_loaded": self.pipeline is not None,
            "model_version": self.model_version,
            "degraded": self.mode != "isolation_forest",
            "degraded_reason": self.degraded_reason,
            "monitor_threshold": round(self.monitor_threshold, 4),
            "anomaly_threshold": round(self.anomaly_threshold, 4),
            "feature_names": list(FEATURE_NAMES),
            "score_note": "Anomaly score indicates isolation relative to benign training data, not bot probability.",
        }
