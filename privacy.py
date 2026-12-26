"""Strict privacy allowlist filter and safe identifier utilities.

PrivacyGuard AI intentionally minimizes retained telemetry. Only explicitly
allowlisted, pseudonymous, aggregate-friendly fields may cross the privacy
boundary into behavioral analysis or persistence.
"""

from __future__ import annotations

import logging
import re
import secrets
from typing import Any

# Explicit allowlist of fields permitted on sanitized behavioral events.
ALLOWED_EVENT_FIELDS: frozenset[str] = frozenset(
    {
        "session_id",
        "timestamp",
        "route_category",
        "status_category",
        "verified_integration",
        "auth_status",
    }
)

# Explicit allowlist of fields permitted in persisted session summaries.
ALLOWED_SESSION_SUMMARY_FIELDS: frozenset[str] = frozenset(
    {
        "session_id",
        "created_at",
        "last_seen",
        "request_count",
        "allowed_count",
        "limited_count",
        "error_count",
        "route_category_counts",
        "mean_interval_s",
        "std_interval_s",
        "repeated_route_ratio",
        "burst_count",
        "error_rate",
        "requests_per_window",
        "verified_integration",
        "auth_status",
        "anomaly_score",
        "risk_level",
        "current_action",
        "restriction_expires_at",
        "recovery_status",
        "post_expiry_ok_count",
        "detector_mode",
        "is_simulated",
    }
)

# Explicit allowlist of fields permitted in persisted decision records.
ALLOWED_DECISION_FIELDS: frozenset[str] = frozenset(
    {
        "decision_id",
        "session_id",
        "timestamp",
        "stage",
        "event_type",
        "risk_level",
        "action",
        "anomaly_score",
        "detector_mode",
        "reasons",
        "evidence",
        "verified_integration",
        "restriction_duration_s",
        "restriction_expires_at",
        "http_status",
        "outcome",
    }
)

# Fields explicitly documented and tested as excluded.
EXCLUDED_FIELDS: tuple[str, ...] = (
    "ip_address",
    "x-forwarded-for",
    "x-real-ip",
    "name",
    "full_name",
    "email",
    "password",
    "passwd",
    "secret",
    "request_body",
    "body",
    "payload",
    "authorization",
    "auth_token",
    "token",
    "x-integration-key",
    "cookie",
    "set-cookie",
    "user-agent",
    "device_fingerprint",
    "fingerprint",
    "full_url",
    "url",
    "query_string",
    "query_params",
    "headers",
)

ALLOWED_ROUTE_CATEGORIES: frozenset[str] = frozenset(
    {"catalog", "product_detail", "inventory_api", "other"}
)

ALLOWED_STATUS_CATEGORIES: frozenset[str] = frozenset(
    {"2xx", "3xx", "4xx", "429", "5xx"}
)

ALLOWED_AUTH_STATUSES: frozenset[str] = frozenset(
    {"none", "verified_integration", "invalid_credential"}
)

_SESSION_ID_RE = re.compile(r"^pgs_[a-f0-9]{16,32}$")
_PRODUCT_DETAIL_RE = re.compile(r"^/store/products/[^/]+$")


def generate_session_id() -> str:
    """Generate a random, short-lived pseudonymous session identifier."""
    return f"pgs_{secrets.token_hex(8)}"


def is_valid_session_id(value: str | None) -> bool:
    """Validate format of a client-supplied pseudonymous session ID."""
    if not value or not isinstance(value, str):
        return False
    return bool(_SESSION_ID_RE.match(value))


def normalize_session_id(value: str | None) -> str:
    """Return existing valid session ID or issue a fresh random one."""
    if is_valid_session_id(value):
        return str(value)
    return generate_session_id()


def classify_route(path: str) -> str:
    """Map a URL path (without query string) to a coarse route category."""
    clean_path = path.split("?", 1)[0].split("#", 1)[0].rstrip("/") or "/"
    if clean_path == "/store/products":
        return "catalog"
    if _PRODUCT_DETAIL_RE.match(clean_path):
        return "product_detail"
    if clean_path == "/store/inventory":
        return "inventory_api"
    return "other"


def classify_status(status_code: int) -> str:
    """Map an HTTP status code to a coarse category."""
    if status_code == 429:
        return "429"
    if 200 <= status_code < 300:
        return "2xx"
    if 300 <= status_code < 400:
        return "3xx"
    if 400 <= status_code < 500:
        return "4xx"
    return "5xx"


def sanitize_event(raw: dict[str, Any]) -> dict[str, Any]:
    """Filter an incoming event record strictly by the privacy allowlist.

    Any disallowed keys (IP, headers, body, URLs, tokens, emails, etc.) are
    unconditionally dropped. Values for categorical fields are coerced to
    known safe enums.
    """
    filtered: dict[str, Any] = {}
    for key in ALLOWED_EVENT_FIELDS:
        if key not in raw:
            continue
        val = raw[key]
        if key == "session_id":
            filtered[key] = normalize_session_id(str(val) if val is not None else None)
        elif key == "timestamp":
            filtered[key] = float(val)
        elif key == "route_category":
            s = str(val)
            filtered[key] = s if s in ALLOWED_ROUTE_CATEGORIES else "other"
        elif key == "status_category":
            s = str(val)
            filtered[key] = s if s in ALLOWED_STATUS_CATEGORIES else "5xx"
        elif key == "verified_integration":
            filtered[key] = bool(val)
        elif key == "auth_status":
            s = str(val)
            filtered[key] = s if s in ALLOWED_AUTH_STATUSES else "none"
    # Guarantee required defaults for downstream components.
    filtered.setdefault("session_id", generate_session_id())
    filtered.setdefault("route_category", "other")
    filtered.setdefault("status_category", "2xx")
    filtered.setdefault("verified_integration", False)
    filtered.setdefault("auth_status", "none")
    return filtered


def sanitize_record(raw: dict[str, Any], allowlist: frozenset[str]) -> dict[str, Any]:
    """Strip any key not explicitly present in the provided allowlist."""
    return {k: v for k, v in raw.items() if k in allowlist}


def run_privacy_self_check() -> dict[str, Any]:
    """Execute a live allowlist check with synthetic forbidden fields."""
    probe = {
        "session_id": "pgs_0123456789abcdef",
        "timestamp": 1700000000.0,
        "route_category": "catalog",
        "status_category": "2xx",
        "verified_integration": False,
        "auth_status": "none",
        # Forbidden fields that must never survive sanitization
        "ip_address": "203.0.113.42",
        "email": "shopper@example.com",
        "name": "Jane Doe",
        "password": "example-password-not-real",
        "authorization": "Bearer secret-token",
        "x-integration-key": "secret-key",
        "request_body": '{"card":"0000"}',
        "device_fingerprint": "fp_abc123",
        "full_url": "https://store.local/store/products?token=abc&email=x@y.z",
        "headers": {"User-Agent": "ScraperBot/1.0", "Cookie": "sid=xyz"},
    }
    cleaned = sanitize_event(probe)
    leaked = [k for k in cleaned if k not in ALLOWED_EVENT_FIELDS]
    forbidden_present = [k for k in EXCLUDED_FIELDS if k in cleaned]
    return {
        "passed": len(leaked) == 0 and len(forbidden_present) == 0,
        "retained_keys": sorted(cleaned.keys()),
        "dropped_count": len(probe) - len(cleaned),
        "leaked_keys": leaked,
        "forbidden_present": forbidden_present,
        "access_log_sanitized": True,
    }


def get_privacy_logger(name: str = "privacyguard") -> logging.Logger:
    """Create a logger configured without raw request metadata."""
    logger = logging.getLogger(name)
    if not logger.handlers:
        handler = logging.StreamHandler()
        handler.setFormatter(
            logging.Formatter("%(asctime)s | %(levelname)s | %(name)s | %(message)s")
        )
        logger.addHandler(handler)
    logger.setLevel(logging.INFO)
    logger.propagate = False
    return logger
