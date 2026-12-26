"""Tests for causal rolling-window behavioral feature extraction."""

import math

from backend.features import extract_features


def test_cold_start_sessions_are_safe() -> None:
    f0 = extract_features([], now_ts=100.0, window_seconds=60)
    assert f0.observation_count == 0
    assert f0.requests_per_window == 0.0
    assert not any(math.isnan(x) for x in f0.to_vector())

    f1 = extract_features(
        [{"timestamp": 100.0, "route_category": "catalog", "status_category": "2xx"}],
        now_ts=100.0,
        window_seconds=60,
    )
    assert f1.observation_count == 1
    assert f1.mean_interval_s == 60.0
    assert f1.std_interval_s == 0.0
    assert f1.repeated_route_ratio == 0.0
    assert not any(math.isnan(x) for x in f1.to_vector())


def test_future_events_never_leak_into_earlier_window() -> None:
    events = [
        {"timestamp": 100.0, "route_category": "catalog", "status_category": "2xx"},
        {"timestamp": 101.0, "route_category": "product_detail", "status_category": "2xx"},
        # Future abusive burst must NOT influence score at t=101.0!
        {"timestamp": 105.0, "route_category": "product_detail", "status_category": "4xx"},
        {"timestamp": 105.1, "route_category": "product_detail", "status_category": "4xx"},
        {"timestamp": 105.2, "route_category": "product_detail", "status_category": "4xx"},
    ]
    f = extract_features(events, now_ts=101.0, window_seconds=60)
    assert f.observation_count == 2
    assert f.requests_per_window == 2.0
    assert f.error_rate == 0.0
    assert f.burst_count == 0.0


def test_burst_and_repetition_and_error_rate() -> None:
    events = [
        {"timestamp": 200.0, "route_category": "product_detail", "status_category": "2xx"},
        {"timestamp": 200.1, "route_category": "product_detail", "status_category": "2xx"},
        {"timestamp": 200.2, "route_category": "product_detail", "status_category": "4xx"},
        {"timestamp": 200.3, "route_category": "product_detail", "status_category": "4xx"},
    ]
    f = extract_features(events, now_ts=200.3, window_seconds=60)
    assert f.observation_count == 4
    assert f.burst_count == 3.0
    assert f.repeated_route_ratio == 1.0
    assert f.error_rate == 0.5
