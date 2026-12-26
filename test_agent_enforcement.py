"""Tests for decision policy, enforcement, expiry, recovery, revocation, and retention cleanup."""

from backend.agent import PrivacyGuardAgent
from backend.cleanup import RetentionCleanupService
from backend.config import Settings
from backend.database import HybridStorage
from backend.detector import AnomalyDetector
from backend.enforcement import EnforcementEngine
from backend.privacy import generate_session_id
from tests.conftest import FakeClock


def _build_stack(settings: Settings, clock: FakeClock):
    detector = AnomalyDetector(settings.model_path, settings.model_meta_path)
    enforcement = EnforcementEngine(
        max_duration_s=settings.max_rate_limit_duration_seconds,
        default_duration_s=settings.default_rate_limit_duration_seconds,
        authorized_quota_per_window=settings.authorized_integration_quota_per_window,
        window_seconds=settings.feature_window_seconds,
        app_wide_rps_cap=settings.app_wide_requests_per_second_cap,
        clock=clock,
    )
    storage = HybridStorage(settings)
    agent = PrivacyGuardAgent(settings, detector, enforcement, storage, clock=clock)
    cleanup = RetentionCleanupService(settings, agent, clock=clock)
    return agent, enforcement, cleanup, storage


def test_normal_traffic_allowed(test_settings: Settings, fake_clock: FakeClock) -> None:
    agent, _, _, _ = _build_stack(test_settings, fake_clock)
    sid = generate_session_id()
    pauses = [2.1, 3.6, 1.9, 4.4, 2.7, 3.9]
    for idx, pause in enumerate(pauses):
        fake_clock.advance(pause)
        route = "catalog" if idx % 2 == 0 else "product_detail"
        check = agent.evaluate_preflight(sid, route, "none")
        assert check.allowed is True
        res = agent.process_completed_request(
            {
                "session_id": sid,
                "timestamp": fake_clock(),
                "route_category": route,
                "status_category": "2xx",
                "verified_integration": False,
                "auth_status": "none",
            }
        )
        assert res["session"]["current_action"] == "allow"


def test_authorized_integration_quota_enforced(test_settings: Settings, fake_clock: FakeClock) -> None:
    agent, _, _, _ = _build_stack(test_settings, fake_clock)
    sid = generate_session_id()
    # Quota is 5 in test_settings
    for _ in range(5):
        fake_clock.advance(1.0)
        check = agent.evaluate_preflight(sid, "inventory_api", "verified_integration")
        assert check.allowed is True
        agent.process_completed_request(
            {
                "session_id": sid,
                "timestamp": fake_clock(),
                "route_category": "inventory_api",
                "status_category": "2xx",
                "verified_integration": True,
                "auth_status": "verified_integration",
            }
        )
    # 6th request exceeds quota -> HTTP 429 with Retry-After!
    fake_clock.advance(1.0)
    over = agent.evaluate_preflight(sid, "inventory_api", "verified_integration")
    assert over.allowed is False
    assert over.http_status == 429
    assert over.retry_after_s >= 1
    assert over.reason_code == "authorized_integration_quota_exceeded"


def test_restriction_expiry_does_not_claim_recovery_before_reassessment(
    test_settings: Settings, fake_clock: FakeClock
) -> None:
    agent, enforcement, _, _ = _build_stack(test_settings, fake_clock)
    sid = generate_session_id()

    # Drive repetitive burst until limited
    limited = False
    for _ in range(25):
        fake_clock.advance(0.08)
        check = agent.evaluate_preflight(sid, "product_detail", "none")
        if not check.allowed:
            limited = True
            assert check.http_status == 429
            assert check.retry_after_s >= 1
            break
        agent.process_completed_request(
            {
                "session_id": sid,
                "timestamp": fake_clock(),
                "route_category": "product_detail",
                "status_category": "2xx",
                "verified_integration": False,
                "auth_status": "none",
            },
            duration_override_s=5,
        )
    assert limited is True
    assert enforcement.get_restriction(sid) is not None

    # Advance past expiry (5s) without sending new acceptable requests
    fake_clock.advance(6.0)
    expired_sids = agent.sweep_expired_restrictions()
    assert sid in expired_sids
    detail = agent.get_session_detail(sid)
    assert detail is not None
    # Expiry alone must NOT claim recovery!
    assert detail["recovery_status"] == "expired_reassessing"

    # Send 3 calm acceptable requests -> NOW recovery is confirmed!
    for i in range(3):
        fake_clock.advance(2.0)
        check = agent.evaluate_preflight(sid, "catalog", "none")
        assert check.allowed is True
        agent.process_completed_request(
            {
                "session_id": sid,
                "timestamp": fake_clock(),
                "route_category": "catalog" if i % 2 == 0 else "product_detail",
                "status_category": "2xx",
                "verified_integration": False,
                "auth_status": "none",
            }
        )
    detail_after = agent.get_session_detail(sid)
    assert detail_after is not None
    assert detail_after["recovery_status"] == "recovered"
    assert detail_after["current_action"] == "allow"


def test_operator_revocation(test_settings: Settings, fake_clock: FakeClock) -> None:
    agent, enforcement, _, _ = _build_stack(test_settings, fake_clock)
    sid = generate_session_id()
    agent.process_completed_request(
        {
            "session_id": sid,
            "timestamp": fake_clock(),
            "route_category": "inventory_api",
            "status_category": "4xx",
            "verified_integration": False,
            "auth_status": "invalid_credential",
        }
    )
    restriction = enforcement.apply_temporary_limit(sid, "dec_manual_1", "test limit", duration_s=30)
    assert enforcement.get_restriction(sid) is not None

    revoked = agent.revoke_restriction(restriction.decision_id)
    assert revoked is not None and revoked["revoked"] is True
    assert enforcement.get_restriction(sid) is None
    assert agent.get_session_detail(sid)["recovery_status"] == "expired_reassessing"


def test_retention_cleanup_expires_inactive_sessions(
    test_settings: Settings, fake_clock: FakeClock
) -> None:
    agent, _, cleanup, storage = _build_stack(test_settings, fake_clock)
    old_sid = generate_session_id()
    fresh_sid = generate_session_id()

    agent.process_completed_request(
        {
            "session_id": old_sid,
            "timestamp": fake_clock(),
            "route_category": "catalog",
            "status_category": "2xx",
            "verified_integration": False,
            "auth_status": "none",
        }
    )

    # Advance 16 minutes (past 15m inactivity TTL)
    fake_clock.advance(16 * 60)
    agent.process_completed_request(
        {
            "session_id": fresh_sid,
            "timestamp": fake_clock(),
            "route_category": "catalog",
            "status_category": "2xx",
            "verified_integration": False,
            "auth_status": "none",
        }
    )

    status = cleanup.run_cleanup()
    assert status["last_deleted_sessions"] == 1
    assert agent.get_session_detail(old_sid) is None
    assert agent.get_session_detail(fresh_sid) is not None
    db_sessions = {s["session_id"] for s in storage.list_sessions()}
    assert old_sid not in db_sessions
    assert fresh_sid in db_sessions


def test_app_wide_safeguard_against_session_rotation(
    test_settings: Settings, fake_clock: FakeClock
) -> None:
    test_settings.app_wide_requests_per_second_cap = 3
    agent, _, _, _ = _build_stack(test_settings, fake_clock)
    statuses = []
    for _ in range(5):
        # Rotate session ID on every request
        check = agent.evaluate_preflight(generate_session_id(), "catalog", "none")
        statuses.append(check.http_status)
    assert statuses.count(200) == 3
    assert statuses.count(429) == 2
