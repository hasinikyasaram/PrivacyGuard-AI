"""Behavioral feature extraction over bounded rolling windows.

Guarantees:
- Identical calculation for offline training and online inference.
- Causal only: uses events with timestamp <= current_timestamp (never future events).
- Safe for cold-start sessions with 1 or 2 observations (no NaNs or divide-by-zero).
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Sequence

import numpy as np

FEATURE_NAMES: tuple[str, ...] = (
    "requests_per_window",
    "mean_interval_s",
    "std_interval_s",
    "repeated_route_ratio",
    "burst_count",
    "error_rate",
)

# Threshold for defining two consecutive requests as part of a rapid burst.
BURST_INTERVAL_THRESHOLD_SECONDS = 0.35


@dataclass(frozen=True)
class BehaviorFeatures:
    requests_per_window: float
    mean_interval_s: float
    std_interval_s: float
    repeated_route_ratio: float
    burst_count: float
    error_rate: float
    observation_count: int
    window_seconds: int

    def to_vector(self) -> np.ndarray:
        """Return ordered 1D float64 vector matching FEATURE_NAMES."""
        return np.array(
            [
                self.requests_per_window,
                self.mean_interval_s,
                self.std_interval_s,
                self.repeated_route_ratio,
                self.burst_count,
                self.error_rate,
            ],
            dtype=np.float64,
        )

    def to_dict(self) -> dict[str, float | int]:
        return {
            "requests_per_window": round(self.requests_per_window, 2),
            "mean_interval_s": round(self.mean_interval_s, 4),
            "std_interval_s": round(self.std_interval_s, 4),
            "repeated_route_ratio": round(self.repeated_route_ratio, 4),
            "burst_count": int(self.burst_count),
            "error_rate": round(self.error_rate, 4),
            "observation_count": self.observation_count,
            "window_seconds": self.window_seconds,
        }


def extract_features(
    events: Sequence[dict[str, object]],
    now_ts: float,
    window_seconds: int = 60,
    burst_threshold_s: float = BURST_INTERVAL_THRESHOLD_SECONDS,
) -> BehaviorFeatures:
    """Compute causal rolling-window behavioral features at ``now_ts``.

    Only sanitized events within ``[now_ts - window_seconds, now_ts]`` are
    included; future events (``timestamp > now_ts``) are strictly ignored.
    """
    window_start = now_ts - float(window_seconds)
    window_events = [
        e for e in events if window_start <= float(e["timestamp"]) <= float(now_ts)
    ]
    window_events.sort(key=lambda e: float(e["timestamp"]))

    count = len(window_events)
    if count == 0:
        return BehaviorFeatures(
            requests_per_window=0.0,
            mean_interval_s=float(window_seconds),
            std_interval_s=0.0,
            repeated_route_ratio=0.0,
            burst_count=0.0,
            error_rate=0.0,
            observation_count=0,
            window_seconds=window_seconds,
        )

    timestamps = [float(e["timestamp"]) for e in window_events]
    if count >= 2:
        intervals = [max(0.0, timestamps[i] - timestamps[i - 1]) for i in range(1, count)]
        mean_interval = float(sum(intervals) / len(intervals))
        if len(intervals) >= 2:
            variance = sum((x - mean_interval) ** 2 for x in intervals) / len(intervals)
            std_interval = math.sqrt(max(0.0, variance))
        else:
            # With only one inter-arrival gap, default spread is neutral (0.0).
            std_interval = 0.0
        burst_count = float(sum(1 for dt in intervals if dt <= burst_threshold_s))
    else:
        # Cold-start: 1 observation has no inter-arrival gap yet.
        mean_interval = float(window_seconds)
        std_interval = 0.0
        burst_count = 0.0

    # Repeated route ratio: fraction of requests repeating an already-seen
    # route category inside the window (0.0 when only 1 request).
    if count >= 2:
        route_counts: dict[str, int] = {}
        for e in window_events:
            rc = str(e.get("route_category", "other"))
            route_counts[rc] = route_counts.get(rc, 0) + 1
        repeated_requests = sum(c - 1 for c in route_counts.values() if c > 1)
        repeated_route_ratio = repeated_requests / float(count - 1)
    else:
        repeated_route_ratio = 0.0

    error_count = sum(
        1
        for e in window_events
        if str(e.get("status_category", "2xx")) in {"4xx", "429", "5xx"}
    )
    error_rate = error_count / float(count)

    return BehaviorFeatures(
        requests_per_window=float(count),
        mean_interval_s=mean_interval,
        std_interval_s=std_interval,
        repeated_route_ratio=min(1.0, max(0.0, repeated_route_ratio)),
        burst_count=burst_count,
        error_rate=min(1.0, max(0.0, error_rate)),
        observation_count=count,
        window_seconds=window_seconds,
    )
