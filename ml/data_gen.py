"""Deterministic synthetic session generator for training, validation, and testing.

Ground-truth labels are stored separately in SessionSample.label and are NEVER
passed into feature extraction or the detector.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Literal

import numpy as np

from backend.features import BehaviorFeatures, extract_features
from backend.privacy import generate_session_id

TrafficCategory = Literal[
    "normal_shopper",
    "fast_shopper",
    "authorized_bot",
    "suspicious_scraper",
    "slow_enum_scraper",
    "credential_probe",
]


@dataclass(frozen=True)
class SessionSample:
    """One synthetic session split cleanly into unlabeled events and separate metadata."""

    session_id: str
    category: TrafficCategory
    is_abusive: bool  # Ground-truth label (evaluation/threshold selection only!)
    verified_integration: bool
    auth_status: str
    events: list[dict[str, object]]
    features: BehaviorFeatures
    is_unseen_variant: bool = False


def _simulate_session(
    rng: np.random.Generator,
    category: TrafficCategory,
    base_ts: float,
    window_seconds: int = 60,
    unseen_variant: bool = False,
) -> SessionSample:
    events: list[dict[str, object]] = []
    t = base_ts
    verified = False
    auth_status = "none"
    is_abusive = False

    if category == "normal_shopper":
        n_req = int(rng.integers(4, 12))
        for i in range(n_req):
            if i > 0:
                t += float(rng.lognormal(mean=1.25, sigma=0.45))
            route = "catalog" if (i == 0 or rng.random() < 0.45) else "product_detail"
            status = "4xx" if rng.random() < 0.02 else "2xx"
            events.append(
                {
                    "timestamp": t,
                    "route_category": route,
                    "status_category": status,
                    "verified_integration": False,
                    "auth_status": "none",
                }
            )

    elif category == "fast_shopper":
        # Include some unseen overlapping comparison-shopper bursts in test.
        if unseen_variant:
            n_req = int(rng.integers(14, 24))
            for i in range(n_req):
                if i > 0:
                    # Occasional quick tab-opening bursts followed by reading pauses.
                    if rng.random() < 0.35:
                        t += float(rng.uniform(0.18, 0.38))
                    else:
                        t += float(rng.uniform(1.2, 3.0))
                route = "product_detail" if rng.random() < 0.62 else "catalog"
                status = "4xx" if rng.random() < 0.04 else "2xx"
                events.append(
                    {
                        "timestamp": t,
                        "route_category": route,
                        "status_category": status,
                        "verified_integration": False,
                        "auth_status": "none",
                    }
                )
        else:
            n_req = int(rng.integers(9, 20))
            for i in range(n_req):
                if i > 0:
                    t += float(rng.uniform(0.65, 2.2))
                route = "catalog" if rng.random() < 0.45 else "product_detail"
                status = "4xx" if rng.random() < 0.03 else "2xx"
                events.append(
                    {
                        "timestamp": t,
                        "route_category": route,
                        "status_category": status,
                        "verified_integration": False,
                        "auth_status": "none",
                    }
                )

    elif category == "authorized_bot":
        verified = True
        auth_status = "verified_integration"
        n_req = int(rng.integers(6, 17))
        for i in range(n_req):
            if i > 0:
                t += float(rng.uniform(1.8, 4.5))
            events.append(
                {
                    "timestamp": t,
                    "route_category": "inventory_api",
                    "status_category": "2xx",
                    "verified_integration": True,
                    "auth_status": "verified_integration",
                }
            )

    elif category == "suspicious_scraper":
        is_abusive = True
        n_req = int(rng.integers(18, 42))
        dominant_route = "product_detail" if rng.random() < 0.8 else "catalog"
        for i in range(n_req):
            if i > 0:
                t += float(rng.uniform(0.04, 0.28))
            route = dominant_route if rng.random() < 0.92 else "catalog"
            status = "4xx" if rng.random() < 0.14 else "2xx"
            events.append(
                {
                    "timestamp": t,
                    "route_category": route,
                    "status_category": status,
                    "verified_integration": False,
                    "auth_status": "none",
                }
            )

    elif category == "slow_enum_scraper":
        # Harder/unseen overlapping abusive pattern: slower rate, high repetition + errors.
        is_abusive = True
        n_req = int(rng.integers(16, 28))
        for i in range(n_req):
            if i > 0:
                t += float(rng.uniform(0.32, 0.95))
            route = "product_detail" if rng.random() < 0.95 else "catalog"
            status = "4xx" if rng.random() < 0.30 else "2xx"
            events.append(
                {
                    "timestamp": t,
                    "route_category": route,
                    "status_category": status,
                    "verified_integration": False,
                    "auth_status": "none",
                }
            )

    elif category == "credential_probe":
        # Unauthorized bot repeatedly probing inventory endpoint with invalid creds.
        is_abusive = True
        auth_status = "invalid_credential"
        n_req = int(rng.integers(8, 20))
        for i in range(n_req):
            if i > 0:
                t += float(rng.uniform(0.10, 0.65))
            events.append(
                {
                    "timestamp": t,
                    "route_category": "inventory_api",
                    "status_category": "4xx",
                    "verified_integration": False,
                    "auth_status": "invalid_credential",
                }
            )

    # Ensure strictly non-empty causal extraction at the session's latest event.
    last_ts = float(events[-1]["timestamp"])
    features = extract_features(events, now_ts=last_ts, window_seconds=window_seconds)

    return SessionSample(
        session_id=generate_session_id(),
        category=category,
        is_abusive=is_abusive,
        verified_integration=verified,
        auth_status=auth_status,
        events=events,
        features=features,
        is_unseen_variant=unseen_variant,
    )


def generate_training_set(seed: int = 101, window_seconds: int = 60) -> list[SessionSample]:
    """Representative legitimate-only training sessions for Isolation Forest."""
    rng = np.random.default_rng(seed)
    samples: list[SessionSample] = []
    base_ts = 1_700_000_000.0
    counts: list[tuple[TrafficCategory, int]] = [
        ("normal_shopper", 240),
        ("fast_shopper", 120),
        ("authorized_bot", 90),
    ]
    for category, n in counts:
        for i in range(n):
            samples.append(
                _simulate_session(
                    rng,
                    category=category,
                    base_ts=base_ts + i * 100.0,
                    window_seconds=window_seconds,
                    unseen_variant=False,
                )
            )
    return samples


def generate_validation_set(seed: int = 202, window_seconds: int = 60) -> list[SessionSample]:
    """Disjoint validation set used solely to select anomaly thresholds."""
    rng = np.random.default_rng(seed)
    samples: list[SessionSample] = []
    base_ts = 1_701_000_000.0
    counts: list[tuple[TrafficCategory, int, bool]] = [
        ("normal_shopper", 80, False),
        ("fast_shopper", 40, False),
        ("authorized_bot", 40, False),
        ("suspicious_scraper", 50, False),
        ("slow_enum_scraper", 15, True),
        ("credential_probe", 15, True),
    ]
    for category, n, unseen in counts:
        for i in range(n):
            samples.append(
                _simulate_session(
                    rng,
                    category=category,
                    base_ts=base_ts + i * 100.0,
                    window_seconds=window_seconds,
                    unseen_variant=unseen,
                )
            )
    return samples


def generate_test_set(seed: int = 303, window_seconds: int = 60) -> list[SessionSample]:
    """Held-out synthetic test set matching the documented evaluation protocol:
    - 100 normal shoppers
    - 50 fast shoppers (15 unseen overlapping comparison-shopper variants)
    - 50 authorized bots
    - 100 abusive simulated sessions (60 scrapers, 20 slow enum scrapers, 20 credential probes)
    """
    rng = np.random.default_rng(seed)
    samples: list[SessionSample] = []
    base_ts = 1_702_000_000.0
    spec: list[tuple[TrafficCategory, int, bool]] = [
        ("normal_shopper", 100, False),
        ("fast_shopper", 35, False),
        ("fast_shopper", 15, True),
        ("authorized_bot", 50, False),
        ("suspicious_scraper", 60, False),
        ("slow_enum_scraper", 20, True),
        ("credential_probe", 20, True),
    ]
    idx = 0
    for category, n, unseen in spec:
        for _ in range(n):
            samples.append(
                _simulate_session(
                    rng,
                    category=category,
                    base_ts=base_ts + idx * 100.0,
                    window_seconds=window_seconds,
                    unseen_variant=unseen,
                )
            )
            idx += 1
    return samples
