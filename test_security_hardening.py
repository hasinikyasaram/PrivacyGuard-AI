"""Comprehensive security hardening tests for public deployment readiness."""

from __future__ import annotations

import asyncio
import fnmatch
import logging
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from backend.config import PROJECT_ROOT, Settings
from backend.main import create_app
from tests.conftest import FakeClock

_STRONG_OP = "OpToken!9fK2mP7xQ4vR8wZ3nB6tY1cL5jH"
_STRONG_SESS = "SessSec!4dN8qW2zV7mJ1kP5rX9bC3tG6yF"
_STRONG_INT = "IntKey!7hT3xM9vL2pQ6nR1wZ8bK4cD5sJ"


def _csrf_login(client: TestClient, token: str) -> tuple[dict[str, str], object]:
    st = client.get("/auth/status")
    csrf = st.json()["csrf_token"]
    r = client.post("/auth/login", json={"token": token}, headers={"X-CSRF-Token": csrf})
    new_csrf = r.json().get("csrf_token", csrf)
    return {"X-CSRF-Token": new_csrf}, r


def test_login_rate_limiting_and_no_raw_ip_in_telemetry(
    test_app, test_settings: Settings, fake_clock: FakeClock
) -> None:
    client = TestClient(test_app)
    st = client.get("/auth/status")
    csrf = st.json()["csrf_token"]

    # Repeated failed login attempts (even with spoofed X-Forwarded-For rotation!)
    # must be throttled because TRUST_PROXY_HEADERS=false ignores spoofable headers.
    for idx in range(test_settings.login_max_attempts - 1):
        r = client.post(
            "/auth/login",
            json={"token": f"bad-{idx}"},
            headers={"X-CSRF-Token": csrf, "X-Forwarded-For": f"198.51.100.{idx + 1}"},
        )
        assert r.status_code == 401

    # Attempt reaching threshold triggers 429 + Retry-After
    throttled = client.post(
        "/auth/login",
        json={"token": "bad-final"},
        headers={"X-CSRF-Token": csrf, "X-Forwarded-For": "203.0.113.99"},
    )
    assert throttled.status_code == 429
    assert int(throttled.headers["retry-after"]) >= 1

    # Even the valid operator token is blocked while locked out
    blocked_valid = client.post(
        "/auth/login",
        json={"token": test_settings.operator_token},
        headers={"X-CSRF-Token": csrf},
    )
    assert blocked_valid.status_code == 429

    # Advance fake clock past lockout duration -> valid login succeeds again
    fake_clock.advance(test_settings.login_lockout_seconds + 1)
    csrf_headers, ok = _csrf_login(client, test_settings.operator_token)
    assert ok.status_code == 200

    # Raw IP addresses must NEVER appear anywhere in stored telemetry or sessions
    sessions_json = client.get("/sessions").text
    actions_json = client.get("/actions").text
    for raw_ip in ("testclient", "198.51.100", "203.0.113"):
        assert raw_ip not in sessions_json
        assert raw_ip not in actions_json
    assert client.post("/demo/reset", headers=csrf_headers).status_code == 200


def test_csrf_protection_for_all_state_changing_routes(
    test_app, test_settings: Settings
) -> None:
    client = TestClient(test_app)
    st = client.get("/auth/status")
    anon_csrf = st.json()["csrf_token"]

    # 1. Login without CSRF or with wrong CSRF or untrusted Origin is rejected (403)
    assert client.post("/auth/login", json={"token": test_settings.operator_token}).status_code == 403
    assert (
        client.post(
            "/auth/login",
            json={"token": test_settings.operator_token},
            headers={"X-CSRF-Token": "forged.token"},
        ).status_code
        == 403
    )
    assert (
        client.post(
            "/auth/login",
            json={"token": test_settings.operator_token},
            headers={"X-CSRF-Token": anon_csrf, "Origin": "https://evil.example.com"},
        ).status_code
        == 403
    )
    assert (
        client.post(
            "/auth/login",
            json={"token": test_settings.operator_token},
            headers={"X-CSRF-Token": anon_csrf, "Sec-Fetch-Site": "cross-site"},
        ).status_code
        == 403
    )

    # 2. Authenticate properly
    csrf_headers, ok = _csrf_login(client, test_settings.operator_token)
    assert ok.status_code == 200

    # Old anonymous CSRF token is no longer valid once logged in (session-bound CSRF!)
    assert (
        client.post("/cleanup", headers={"X-CSRF-Token": anon_csrf}).status_code == 403
    )

    # 3. Missing CSRF or untrusted Origin on simulate, cleanup, revoke, reset, logout -> 403
    for path, payload in (
        ("/simulate", {"scenario_id": "normal_shopper"}),
        ("/cleanup", None),
        ("/actions/dec_missing/revoke", None),
        ("/demo/reset", None),
        ("/auth/logout", None),
    ):
        assert client.post(path, json=payload).status_code == 403, f"Missing CSRF on {path}"
        assert (
            client.post(
                path,
                json=payload,
                headers={**csrf_headers, "Origin": "https://attacker.example"},
            ).status_code
            == 403
        ), f"Untrusted origin allowed on {path}"

    # 4. Valid CSRF succeeds on cleanup/reset/logout
    assert client.post("/cleanup", headers=csrf_headers).status_code == 200
    assert client.post("/demo/reset", headers=csrf_headers).status_code == 200
    assert client.post("/auth/logout", headers=csrf_headers).status_code == 200


def test_session_logout_invalidation_and_idle_expiry(
    test_app, test_settings: Settings, fake_clock: FakeClock
) -> None:
    client = TestClient(test_app)
    csrf_headers, ok = _csrf_login(client, test_settings.operator_token)
    assert ok.status_code == 200
    captured_session_cookie = client.cookies.get(test_settings.operator_cookie_name)
    assert captured_session_cookie

    assert client.get("/metrics").status_code == 200

    # Logout invalidates token server-side immediately
    assert client.post("/auth/logout", headers=csrf_headers).status_code == 200
    assert client.get("/metrics").status_code == 401

    # Replaying the exact pre-logout cookie MUST STILL fail (server-side revocation)
    replay_client = TestClient(test_app)
    replay_client.cookies.set(test_settings.operator_cookie_name, captured_session_cookie)
    assert replay_client.get("/metrics").status_code == 401

    # New session expires after idle timeout even if /metrics is polled passively!
    _, ok2 = _csrf_login(client, test_settings.operator_token)
    assert ok2.status_code == 200
    fake_clock.advance(test_settings.operator_session_idle_seconds + 1)
    # Passive polling after idle expiry must return 401
    assert client.get("/metrics").status_code == 401


def test_production_mode_requirements_headers_cookies_and_docs_disabled(tmp_path: Path, caplog) -> None:
    # Missing production secrets must fail fast
    with pytest.raises(RuntimeError):
        Settings(
            app_env="production",
            operator_token="",
            session_secret=_STRONG_SESS,
            integration_key=_STRONG_INT,
            sqlite_db_path=tmp_path / "p1.db",
        )

    # Weak or duplicated secrets in production must fail fast
    with pytest.raises(RuntimeError):
        Settings(
            app_env="production",
            operator_token="short",
            session_secret=_STRONG_SESS,
            integration_key=_STRONG_INT,
            sqlite_db_path=tmp_path / "p2.db",
        )
    with pytest.raises(RuntimeError):
        Settings(
            app_env="production",
            operator_token=_STRONG_OP,
            session_secret=_STRONG_OP,
            integration_key=_STRONG_INT,
            sqlite_db_path=tmp_path / "p3.db",
        )

    # Wildcard CORS origin must be rejected
    with pytest.raises(RuntimeError):
        Settings(
            app_env="production",
            cors_origins=["*"],
            operator_token=_STRONG_OP,
            session_secret=_STRONG_SESS,
            integration_key=_STRONG_INT,
            sqlite_db_path=tmp_path / "p4.db",
        )

    prod_settings = Settings(
        app_env="production",
        cors_origins=[],
        operator_token=_STRONG_OP,
        session_secret=_STRONG_SESS,
        integration_key=_STRONG_INT,
        sqlite_db_path=tmp_path / "prod.db",
        model_path=PROJECT_ROOT / "ml" / "artifacts" / "model.joblib",
        model_meta_path=PROJECT_ROOT / "ml" / "artifacts" / "model_meta.json",
        evaluation_path=PROJECT_ROOT / "ml" / "artifacts" / "evaluation.json",
    )

    caplog.set_level(logging.INFO)
    app = create_app(settings_override=prod_settings, frontend_dist_dir=PROJECT_ROOT / "frontend" / "dist")
    with TestClient(app, base_url="https://privacyguard.example.com") as client:
        # OpenAPI docs must be disabled in production
        assert client.get("/docs").status_code == 404
        assert client.get("/redoc").status_code == 404
        assert client.get("/openapi.json").status_code == 404

        # Built SPA served at / with full security headers + HSTS
        root_resp = client.get("/")
        assert root_resp.status_code == 200
        assert "PrivacyGuard AI" in root_resp.text
        assert "default-src 'self'" in root_resp.headers["content-security-policy"]
        assert "script-src 'self'" in root_resp.headers["content-security-policy"]
        assert "frame-ancestors 'none'" in root_resp.headers["content-security-policy"]
        assert root_resp.headers["x-content-type-options"] == "nosniff"
        assert root_resp.headers["referrer-policy"] == "strict-origin-when-cross-origin"
        assert root_resp.headers["x-frame-options"] == "DENY"
        assert "strict-transport-security" in root_resp.headers

        # Login sets Secure, HttpOnly, SameSite=strict cookies
        csrf_headers, login_resp = _csrf_login(client, _STRONG_OP)
        assert login_resp.status_code == 200
        set_cookies = login_resp.headers.get_list("set-cookie")
        op_cookie_hdr = [c for c in set_cookies if prod_settings.operator_cookie_name in c][0].lower()
        assert "httponly" in op_cookie_hdr
        assert "secure" in op_cookie_hdr
        assert "samesite=strict" in op_cookie_hdr

        # Same-origin /api/metrics works with authenticated session
        assert client.get("/api/metrics").status_code == 200
        assert client.post("/api/auth/logout", headers=csrf_headers).status_code == 200

    # Production startup logs must never expose any secret
    all_logs = "\n".join(r.getMessage() for r in caplog.records)
    assert _STRONG_OP not in all_logs
    assert _STRONG_SESS not in all_logs
    assert _STRONG_INT not in all_logs


def test_demo_scenarios_still_work_end_to_end(test_settings: Settings) -> None:
    test_settings.authorized_integration_quota_per_window = 20

    async def _run() -> None:
        app = create_app(settings_override=test_settings)
        sim = app.state.simulator
        for scenario_id, expected_action in (
            ("normal_shopper", "allow"),
            ("authorized_bot", "allow"),
            ("suspicious_scraper", "temp_rate_limit"),
        ):
            await sim.start_scenario(scenario_id)
            while sim.is_running():
                await asyncio.sleep(0.1)
            st = sim.get_status()
            assert st["status"] == "completed"
            detail = app.state.agent.get_session_detail(st["session_id"])
            assert detail is not None
            assert detail["current_action"] == expected_action
            if scenario_id == "suspicious_scraper":
                assert st["limited_responses"] > 0

    asyncio.run(_run())


def test_secrets_absent_from_built_frontend_and_gitignore_covers_secrets() -> None:
    dist_dir = PROJECT_ROOT / "frontend" / "dist"
    assert dist_dir.exists(), "Run `npm --prefix frontend run build` first."

    forbidden_strings = [
        "PRIVACYGUARD_OPERATOR_TOKEN",
        "PRIVACYGUARD_SESSION_SECRET",
        "PRIVACYGUARD_INTEGRATION_KEY",
        "SUPABASE_SERVICE_ROLE_KEY",
        "DEV OPERATOR TOKEN",
    ]
    for secret_file in (".operator_token", ".session_secret", ".integration_key"):
        p = PROJECT_ROOT / secret_file
        if p.exists():
            val = p.read_text(encoding="utf-8").strip()
            if val:
                forbidden_strings.append(val)

    scanned_files = 0
    for f in dist_dir.rglob("*"):
        if f.is_file() and f.suffix in {".html", ".js", ".css"}:
            scanned_files += 1
            text = f.read_text(encoding="utf-8", errors="ignore")
            for needle in forbidden_strings:
                assert needle not in text, f"Forbidden secret/marker '{needle}' found in {f.name}"
    assert scanned_files >= 2

    # Verify .gitignore excludes secrets while allowing .env.example
    lines = [
        ln.strip()
        for ln in (PROJECT_ROOT / ".gitignore").read_text(encoding="utf-8").splitlines()
        if ln.strip() and not ln.strip().startswith("#")
    ]
    for should_ignore in (".session_secret", ".operator_token", ".integration_key", ".env", ".env.production"):
        assert any(fnmatch.fnmatch(should_ignore, pat) for pat in lines), f"{should_ignore} not ignored"
    assert "!.env.example" in lines
