"""Shared pytest fixtures including a deterministic fake clock."""

from __future__ import annotations

from pathlib import Path

import pytest

from backend.config import PROJECT_ROOT, Settings
from backend.main import create_app


class FakeClock:
    def __init__(self, start: float = 1_700_000_000.0) -> None:
        self._now = float(start)

    def __call__(self) -> float:
        return self._now

    def advance(self, seconds: float) -> float:
        self._now += float(seconds)
        return self._now


@pytest.fixture
def fake_clock() -> FakeClock:
    return FakeClock()


@pytest.fixture
def test_settings(tmp_path: Path) -> Settings:
    return Settings(
        app_env="test",
        operator_token="test-operator-token-secret",
        session_secret="test-session-secret-key",
        integration_key="test-verified-integration-key",
        sqlite_db_path=tmp_path / "test_privacyguard.db",
        supabase_url="",
        supabase_service_role_key="",
        model_path=PROJECT_ROOT / "ml" / "artifacts" / "model.joblib",
        model_meta_path=PROJECT_ROOT / "ml" / "artifacts" / "model_meta.json",
        evaluation_path=PROJECT_ROOT / "ml" / "artifacts" / "evaluation.json",
        session_inactivity_ttl_minutes=15,
        session_max_lifetime_minutes=60,
        default_rate_limit_duration_seconds=20,
        max_rate_limit_duration_seconds=120,
        recovery_observations_required=3,
        authorized_integration_quota_per_window=5,
        app_wide_requests_per_second_cap=50,
    )


@pytest.fixture
def test_app(test_settings: Settings, fake_clock: FakeClock):
    return create_app(settings_override=test_settings, clock=fake_clock)
