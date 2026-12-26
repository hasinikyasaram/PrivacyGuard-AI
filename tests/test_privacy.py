"""Tests for strict privacy allowlist filtering and field exclusion."""

from backend.privacy import (
    ALLOWED_EVENT_FIELDS,
    EXCLUDED_FIELDS,
    classify_route,
    classify_status,
    generate_session_id,
    is_valid_session_id,
    run_privacy_self_check,
    sanitize_event,
)


def test_allowlist_strips_all_forbidden_fields() -> None:
    raw = {
        "session_id": "pgs_abcdef0123456789",
        "timestamp": 1700000000.0,
        "route_category": "catalog",
        "status_category": "2xx",
        "verified_integration": False,
        "auth_status": "none",
        # Forbidden fields
        "ip_address": "198.51.100.1",
        "x-forwarded-for": "198.51.100.2",
        "name": "Alice Smith",
        "email": "alice@example.com",
        "password": "synthetic-password",
        "authorization": "Bearer xyz",
        "x-integration-key": "super-secret",
        "request_body": '{"secret": true}',
        "device_fingerprint": "fp_999",
        "full_url": "https://example.com/store/products?token=abc",
        "query_params": {"email": "alice@example.com"},
        "headers": {"User-Agent": "Bot/1.0", "Cookie": "sid=123"},
    }
    cleaned = sanitize_event(raw)
    assert set(cleaned.keys()).issubset(ALLOWED_EVENT_FIELDS)
    for forbidden in EXCLUDED_FIELDS:
        assert forbidden not in cleaned


def test_invalid_session_id_replaced_with_random_pseudonymous_id() -> None:
    raw = {
        "session_id": "alice@example.com-192.168.1.1",
        "timestamp": 1700000000.0,
        "route_category": "/store/products?email=bob@example.com",
        "status_category": "999",
    }
    cleaned = sanitize_event(raw)
    assert is_valid_session_id(cleaned["session_id"])
    assert "alice" not in cleaned["session_id"]
    assert cleaned["route_category"] == "other"
    assert cleaned["status_category"] == "5xx"


def test_route_classification_drops_query_strings() -> None:
    assert classify_route("/store/products?search=tote&token=secret") == "catalog"
    assert classify_route("/store/products/prod-101?ref=email") == "product_detail"
    assert classify_route("/store/inventory?key=abc") == "inventory_api"
    assert classify_route("/admin/secret") == "other"


def test_status_classification_and_self_check() -> None:
    assert classify_status(200) == "2xx"
    assert classify_status(401) == "4xx"
    assert classify_status(429) == "429"
    assert classify_status(503) == "5xx"
    assert is_valid_session_id(generate_session_id())
    result = run_privacy_self_check()
    assert result["passed"] is True
    assert result["leaked_keys"] == []
    assert result["dropped_count"] >= 8
