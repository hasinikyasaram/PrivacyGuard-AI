"""Integration tests exercising protected store endpoints and authenticated dashboard APIs."""

from fastapi.testclient import TestClient

from backend.config import Settings
from backend.privacy import generate_session_id


def _login_with_csrf(client: TestClient, token: str) -> tuple[dict[str, str], object]:
    """Perform realistic browser login flow: fetch CSRF -> POST /auth/login."""
    st = client.get("/auth/status")
    assert st.status_code == 200
    csrf = st.json()["csrf_token"]
    resp = client.post(
        "/auth/login",
        json={"token": token},
        headers={"X-CSRF-Token": csrf},
    )
    return {"X-CSRF-Token": resp.json().get("csrf_token", csrf)}, resp


def test_health_is_minimal_and_store_catalog_is_public(test_app) -> None:
    client = TestClient(test_app)
    r_health = client.get("/health")
    assert r_health.status_code == 200
    body = r_health.json()
    assert body["status"] == "ok"
    assert "detector_ready" in body
    assert "storage_ready" in body
    # Internal operational details must NOT be exposed on public /health
    for hidden in ("env", "storage", "detector", "simulation_running", "sqlite_db_path"):
        assert hidden not in body

    r_products = client.get("/store/products")
    assert r_products.status_code == 200
    products = r_products.json()["products"]
    assert len(products) >= 5
    first_id = products[0]["id"]

    r_detail = client.get(f"/store/products/{first_id}")
    assert r_detail.status_code == 200
    assert r_detail.json()["product"]["id"] == first_id
    # Internal stock qty must not leak on public product detail endpoint
    assert "stock_qty" not in r_detail.json()["product"]


def test_inventory_rejects_spoofed_flag_and_accepts_verified_key(
    test_app, test_settings: Settings
) -> None:
    client = TestClient(test_app)
    sid = generate_session_id()

    # Spoofed client header MUST NOT be trusted!
    r_spoof = client.get(
        "/store/inventory",
        headers={"X-Session-ID": sid, "X-Authorized-Bot": "true"},
    )
    assert r_spoof.status_code == 401

    # Invalid integration credential rejected
    r_bad = client.get(
        "/store/inventory",
        headers={"X-Session-ID": sid, "X-Integration-Key": "wrong-key"},
    )
    assert r_bad.status_code == 401

    # Valid server-side key accepted
    r_ok = client.get(
        "/store/inventory",
        headers={"X-Session-ID": generate_session_id(), "X-Integration-Key": test_settings.integration_key},
    )
    assert r_ok.status_code == 200
    assert len(r_ok.json()["inventory"]) >= 5


def test_operator_telemetry_and_actions_require_authentication(
    test_app, test_settings: Settings
) -> None:
    client = TestClient(test_app)

    # Anonymous calls to protected telemetry endpoints MUST fail with 401
    for path in (
        "/metrics",
        "/sessions",
        "/sessions/pgs_0000000000000000",
        "/actions",
        "/evaluation",
        "/privacy/status",
        "/simulate/status",
        "/api/metrics",
        "/api/sessions",
        "/api/actions",
        "/api/evaluation",
        "/api/privacy/status",
        "/api/simulate/status",
    ):
        assert client.get(path).status_code == 401, f"{path} should require auth"

    # Anonymous calls to operator actions MUST fail with 401
    assert client.post("/simulate", json={"scenario_id": "normal_shopper"}).status_code == 401
    assert client.post("/cleanup").status_code == 401
    assert client.post("/actions/dec_none/revoke").status_code == 401
    assert client.post("/demo/reset").status_code == 401

    # Valid CSRF + wrong operator token -> 401
    st = client.get("/auth/status")
    anon_csrf = st.json()["csrf_token"]
    bad_login = client.post(
        "/auth/login",
        json={"token": "wrong-token"},
        headers={"X-CSRF-Token": anon_csrf},
    )
    assert bad_login.status_code == 401

    # Valid operator login -> sets HttpOnly session cookie + rotated CSRF token
    csrf_headers, good_login = _login_with_csrf(client, test_settings.operator_token)
    assert good_login.status_code == 200
    assert good_login.json()["authenticated"] is True

    # Now protected telemetry and CSRF-guarded mutating endpoints work
    assert client.get("/metrics").status_code == 200
    assert client.get("/sessions").status_code == 200
    assert client.get("/actions").status_code == 200
    assert client.get("/privacy/status").json()["verification"]["passed"] is True
    assert client.get("/evaluation").json()["dataset"]["total_test_sessions"] == 300
    assert client.get("/simulate/status").status_code == 200

    assert client.post("/cleanup", headers=csrf_headers).status_code == 200
    assert client.post("/demo/reset", headers=csrf_headers).status_code == 200


def test_end_to_end_gateway_enforces_429_and_retry_after(test_app) -> None:
    client = TestClient(test_app)
    sid = generate_session_id()
    saw_429 = False
    for _ in range(30):
        resp = client.get("/store/products/prod-101", headers={"X-Session-ID": sid})
        if resp.status_code == 429:
            saw_429 = True
            assert "retry-after" in {k.lower() for k in resp.headers.keys()}
            break
    assert saw_429 is True
