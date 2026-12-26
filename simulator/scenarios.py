"""Scenario definitions for the PrivacyGuard AI interactive traffic simulator.

Ground-truth scenario labels are kept strictly inside this module and are NEVER
passed to the detector or behavioral feature extractor.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Literal

ScenarioId = Literal[
    "normal_shopper",
    "fast_shopper",
    "authorized_bot",
    "suspicious_scraper",
    "recovery_test",
]


@dataclass(frozen=True)
class ScenarioSpec:
    scenario_id: ScenarioId
    title: str
    description: str
    expected_outcome: str
    total_steps: int
    ground_truth_label: str  # Kept separate from detector inputs!


SCENARIO_SPECS: dict[ScenarioId, ScenarioSpec] = {
    "normal_shopper": ScenarioSpec(
        scenario_id="normal_shopper",
        title="Normal Shopper",
        description="Browses catalog and varied product pages with natural pauses.",
        expected_outcome="Allowed throughout (low risk).",
        total_steps=6,
        ground_truth_label="legitimate",
    ),
    "fast_shopper": ScenarioSpec(
        scenario_id="fast_shopper",
        title="Fast Shopper",
        description="Browses rapidly across varied products without repetitive scraping.",
        expected_outcome="Allowed or gently monitored without hard restriction.",
        total_steps=9,
        ground_truth_label="legitimate",
    ),
    "authorized_bot": ScenarioSpec(
        scenario_id="authorized_bot",
        title="Authorized Inventory Bot",
        description="Queries /store/inventory with a server-verified credential inside quota.",
        expected_outcome="Allowed (verified integration within quota).",
        total_steps=7,
        ground_truth_label="legitimate_authorized",
    ),
    "suspicious_scraper": ScenarioSpec(
        scenario_id="suspicious_scraper",
        title="Suspicious Scraper",
        description="Sends a rapid, repetitive burst targeting product endpoints.",
        expected_outcome="Temporary rate limit applied; excess requests receive HTTP 429.",
        total_steps=26,
        ground_truth_label="abusive",
    ),
    "recovery_test": ScenarioSpec(
        scenario_id="recovery_test",
        title="Recovery Test",
        description="Triggers a short 4s restriction, observes HTTP 429, waits for expiry, then sends calm requests to confirm reassessment.",
        expected_outcome="Restricted -> 429 -> Expired (reassessing) -> Recovered.",
        total_steps=22,
        ground_truth_label="recovery_sequence",
    ),
}
