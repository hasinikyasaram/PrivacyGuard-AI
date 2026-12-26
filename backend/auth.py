"""Server-side authentication, session registry, login throttling, and CSRF protection.

Security guarantees:
- Operator credentials and integration keys are verified via constant-time comparison.
- Operator browser sessions use HMAC-SHA256 signed HttpOnly cookies backed by a
  server-side session store so logout immediately invalidates tokens and both
  idle and absolute timeouts are enforced.
- Login attempts are rate-limited using only trusted client connection info
  (ignoring spoofable proxy headers unless explicitly configured), hashed with
  an HMAC secret so raw IP addresses are never stored or logged in telemetry.
- State-changing browser requests require trusted-origin validation plus a
  signed HttpOnly double-submit CSRF token bound to the active session.
"""

from __future__ import annotations

import base64
import hashlib
import hmac
import json
import math
import re
import secrets
import threading
import time
from collections import deque
from dataclasses import dataclass
from typing import Callable, Optional
from urllib.parse import urlparse

from fastapi import HTTPException, Request, status

from backend.config import Settings

_SAFE_HOST_RE = re.compile(r"^[a-zA-Z0-9.\-]+(:\d{1,5})?$")


def _b64url_encode(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode("ascii")


def _b64url_decode(data: str) -> bytes:
    padding = "=" * (-len(data) % 4)
    return base64.urlsafe_b64decode(data + padding)


def verify_operator_token(candidate: str | None, settings: Settings) -> bool:
    if not candidate or not settings.operator_token:
        return False
    return hmac.compare_digest(candidate.encode("utf-8"), settings.operator_token.encode("utf-8"))


def verify_integration_key(candidate: str | None, settings: Settings) -> str:
    """Return auth_status: 'none', 'verified_integration', or 'invalid_credential'."""
    if not candidate:
        return "none"
    if hmac.compare_digest(candidate.encode("utf-8"), settings.integration_key.encode("utf-8")):
        return "verified_integration"
    return "invalid_credential"


def get_trusted_client_fingerprint(request: Request, settings: Settings) -> str:
    """Derive a non-reversible client fingerprint without storing raw IP addresses.

    Proxy headers (X-Forwarded-For) are ignored unless TRUST_PROXY_HEADERS=true.
    When enabled behind trusted edge proxies, the right-most proxy hops are used
    instead of the client-spoofable left-most entry.
    """
    raw_client = request.client.host if (request.client and request.client.host) else "unknown"
    if settings.trust_proxy_headers:
        xff = request.headers.get("x-forwarded-for", "")
        if xff:
            parts = [p.strip() for p in xff.split(",") if p.strip()]
            if parts:
                idx = max(0, len(parts) - settings.trusted_proxy_count)
                raw_client = parts[idx]
    return hmac.new(
        settings.session_secret.encode("utf-8"),
        f"login-client:{raw_client}".encode("utf-8"),
        hashlib.sha256,
    ).hexdigest()[:24]


@dataclass(frozen=True)
class ThrottleDecision:
    allowed: bool
    retry_after_s: int = 0


class LoginRateLimiter:
    """Sliding-window rate limiter & temporary lockout for repeated failed logins."""

    def __init__(
        self,
        max_attempts: int = 5,
        window_seconds: int = 300,
        lockout_seconds: int = 60,
        global_max_failures_per_window: int = 30,
        clock: Callable[[], float] | None = None,
    ) -> None:
        self.max_attempts = max(1, max_attempts)
        self.window_seconds = max(10, window_seconds)
        self.lockout_seconds = max(5, lockout_seconds)
        self.global_max_failures = max(self.max_attempts * 2, global_max_failures_per_window)
        self._clock = clock or time.time
        self._lock = threading.RLock()
        self._failures: dict[str, deque[float]] = {}
        self._lockouts: dict[str, float] = {}
        self._global_failures: deque[float] = deque()
        self._global_lockout_until: float = 0.0

    def _now(self) -> float:
        return float(self._clock())

    def _prune(self, now: float) -> None:
        cutoff = now - float(self.window_seconds)
        for key in list(self._failures.keys()):
            dq = self._failures[key]
            while dq and dq[0] < cutoff:
                dq.popleft()
            if not dq:
                self._failures.pop(key, None)
        for key in list(self._lockouts.keys()):
            if self._lockouts[key] <= now:
                self._lockouts.pop(key, None)
        while self._global_failures and self._global_failures[0] < cutoff:
            self._global_failures.popleft()

    def check(self, client_fp: str) -> ThrottleDecision:
        now = self._now()
        with self._lock:
            self._prune(now)
            if self._global_lockout_until > now:
                retry = max(1, int(math.ceil(self._global_lockout_until - now)))
                return ThrottleDecision(allowed=False, retry_after_s=retry)
            until = self._lockouts.get(client_fp)
            if until is not None and until > now:
                retry = max(1, int(math.ceil(until - now)))
                return ThrottleDecision(allowed=False, retry_after_s=retry)
            return ThrottleDecision(allowed=True, retry_after_s=0)

    def record_failure(self, client_fp: str) -> ThrottleDecision:
        """Record a failed login attempt; returns ThrottleDecision if threshold exceeded."""
        now = self._now()
        with self._lock:
            self._prune(now)
            dq = self._failures.setdefault(client_fp, deque())
            dq.append(now)
            self._global_failures.append(now)

            if len(self._global_failures) >= self.global_max_failures:
                self._global_lockout_until = now + float(self.lockout_seconds)
                return ThrottleDecision(allowed=False, retry_after_s=self.lockout_seconds)

            if len(dq) >= self.max_attempts:
                self._lockouts[client_fp] = now + float(self.lockout_seconds)
                return ThrottleDecision(allowed=False, retry_after_s=self.lockout_seconds)
            return ThrottleDecision(allowed=True, retry_after_s=0)

    def record_success(self, client_fp: str) -> None:
        with self._lock:
            self._failures.pop(client_fp, None)
            self._lockouts.pop(client_fp, None)

    def clear(self) -> None:
        with self._lock:
            self._failures.clear()
            self._lockouts.clear()
            self._global_failures.clear()
            self._global_lockout_until = 0.0


@dataclass
class ActiveOperatorSession:
    jti: str
    created_at: float
    expires_at: float
    idle_expires_at: float
    csrf_binding: str


class OperatorSessionStore:
    """Server-side registry enabling immediate logout revocation and idle timeout."""

    def __init__(self, clock: Callable[[], float] | None = None) -> None:
        self._clock = clock or time.time
        self._lock = threading.RLock()
        self._sessions: dict[str, ActiveOperatorSession] = {}

    def _now(self) -> float:
        return float(self._clock())

    def _prune(self, now: float) -> None:
        expired = [
            jti
            for jti, sess in self._sessions.items()
            if sess.expires_at <= now or sess.idle_expires_at <= now
        ]
        for jti in expired:
            self._sessions.pop(jti, None)

    def create_session(self, settings: Settings) -> tuple[str, str, str]:
        """Issue (signed_session_token, jti, csrf_binding)."""
        now = self._now()
        jti = f"ops_{secrets.token_hex(16)}"
        csrf_binding = hashlib.sha256(jti.encode("utf-8")).hexdigest()[:16]
        abs_exp = now + float(settings.operator_session_ttl_seconds)
        idle_exp = min(abs_exp, now + float(settings.operator_session_idle_seconds))
        with self._lock:
            self._prune(now)
            self._sessions[jti] = ActiveOperatorSession(
                jti=jti,
                created_at=now,
                expires_at=abs_exp,
                idle_expires_at=idle_exp,
                csrf_binding=csrf_binding,
            )

        payload = {
            "role": "operator",
            "jti": jti,
            "iat": int(now),
            "exp": int(abs_exp),
        }
        encoded = _b64url_encode(json.dumps(payload, separators=(",", ":")).encode("utf-8"))
        sig = hmac.new(
            settings.session_secret.encode("utf-8"),
            f"session:{encoded}".encode("ascii"),
            hashlib.sha256,
        ).digest()
        return f"{encoded}.{_b64url_encode(sig)}", jti, csrf_binding

    def verify_session_token(
        self,
        token: str | None,
        settings: Settings,
        touch: bool = True,
    ) -> ActiveOperatorSession | None:
        if not token or "." not in token:
            return None
        parts = token.split(".", 1)
        if len(parts) != 2:
            return None
        encoded, provided_sig = parts
        expected_sig = _b64url_encode(
            hmac.new(
                settings.session_secret.encode("utf-8"),
                f"session:{encoded}".encode("ascii"),
                hashlib.sha256,
            ).digest()
        )
        if not hmac.compare_digest(provided_sig, expected_sig):
            return None
        try:
            payload = json.loads(_b64url_decode(encoded).decode("utf-8"))
        except (ValueError, UnicodeDecodeError):
            return None

        now = self._now()
        jti = payload.get("jti")
        if (
            payload.get("role") != "operator"
            or not isinstance(jti, str)
            or float(payload.get("exp", 0)) <= now
        ):
            return None

        with self._lock:
            self._prune(now)
            sess = self._sessions.get(jti)
            if sess is None:
                return None
            if sess.expires_at <= now or sess.idle_expires_at <= now:
                self._sessions.pop(jti, None)
                return None
            if touch:
                sess.idle_expires_at = min(
                    sess.expires_at, now + float(settings.operator_session_idle_seconds)
                )
            return sess

    def revoke_token(self, token: str | None, settings: Settings) -> bool:
        sess = self.verify_session_token(token, settings, touch=False)
        if sess is None:
            return False
        with self._lock:
            return self._sessions.pop(sess.jti, None) is not None

    def revoke_jti(self, jti: str) -> bool:
        with self._lock:
            return self._sessions.pop(jti, None) is not None

    def clear(self) -> None:
        with self._lock:
            self._sessions.clear()


# ---------------------------------------------------------------------------
# CSRF Tokens & Origin Validation
# ---------------------------------------------------------------------------

def create_csrf_token(
    settings: Settings,
    binding: str = "anon",
    now_ts: Optional[float] = None,
) -> str:
    now = now_ts if now_ts is not None else time.time()
    payload = {
        "sub": binding,
        "nonce": secrets.token_hex(12),
        "exp": int(now + max(settings.operator_session_ttl_seconds, 3600)),
    }
    encoded = _b64url_encode(json.dumps(payload, separators=(",", ":")).encode("utf-8"))
    sig = hmac.new(
        settings.session_secret.encode("utf-8"),
        f"csrf:{encoded}".encode("ascii"),
        hashlib.sha256,
    ).digest()
    return f"{encoded}.{_b64url_encode(sig)}"


def parse_valid_csrf_token(
    token: str | None,
    settings: Settings,
    expected_binding: str,
    now_ts: Optional[float] = None,
) -> bool:
    if not token or "." not in token:
        return False
    parts = token.split(".", 1)
    if len(parts) != 2:
        return False
    encoded, provided_sig = parts
    expected_sig = _b64url_encode(
        hmac.new(
            settings.session_secret.encode("utf-8"),
            f"csrf:{encoded}".encode("ascii"),
            hashlib.sha256,
        ).digest()
    )
    if not hmac.compare_digest(provided_sig, expected_sig):
        return False
    try:
        payload = json.loads(_b64url_decode(encoded).decode("utf-8"))
    except (ValueError, UnicodeDecodeError):
        return False
    now = now_ts if now_ts is not None else time.time()
    sub = payload.get("sub")
    exp = float(payload.get("exp", 0))
    return isinstance(sub, str) and hmac.compare_digest(sub, expected_binding) and exp > now


def _extract_request_origin(request: Request) -> str | None:
    origin = request.headers.get("origin")
    if origin:
        return origin.strip().rstrip("/")
    referer = request.headers.get("referer")
    if referer:
        parsed = urlparse(referer.strip())
        if parsed.scheme and parsed.netloc:
            return f"{parsed.scheme}://{parsed.netloc}".rstrip("/")
    return None


def _is_trusted_origin(origin: str, request: Request, settings: Settings) -> bool:
    normalized = origin.lower().rstrip("/")
    if normalized == "null" or "*" in normalized:
        return False
    if normalized in {o.lower() for o in settings.trusted_origins}:
        return True

    # Allow exact same-origin requests (e.g., same-origin Docker deployment or Vite dev)
    # provided Host is syntactically safe and passes ALLOWED_HOSTS when configured.
    effective_host = (
        request.headers.get("x-forwarded-host") if settings.trust_proxy_headers else None
    ) or request.headers.get("host", "")
    effective_host = effective_host.split(",")[0].strip()
    if not effective_host or not _SAFE_HOST_RE.match(effective_host):
        return False

    if settings.allowed_hosts:
        host_only = effective_host.split(":", 1)[0].lower()
        allowed_lower = {h.lower() for h in settings.allowed_hosts}
        if effective_host.lower() not in allowed_lower and host_only not in allowed_lower:
            return False

    effective_scheme = (
        request.headers.get("x-forwarded-proto") if settings.trust_proxy_headers else None
    ) or request.url.scheme
    effective_scheme = effective_scheme.split(",")[0].strip().lower()
    if effective_scheme not in {"http", "https"}:
        return False

    server_origin = f"{effective_scheme}://{effective_host}".lower()
    return normalized == server_origin


def validate_csrf_and_origin(
    request: Request,
    settings: Settings,
    expected_binding: str,
    now_ts: Optional[float] = None,
) -> None:
    """Enforce trusted origin and double-submit CSRF token validation."""
    sec_fetch_site = (request.headers.get("sec-fetch-site") or "").strip().lower()
    if sec_fetch_site == "cross-site":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Cross-site state-changing request rejected.",
        )

    req_origin = _extract_request_origin(request)
    if req_origin is not None and not _is_trusted_origin(req_origin, request, settings):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Untrusted request origin.",
        )

    cookie_csrf = request.cookies.get(settings.csrf_cookie_name)
    header_csrf = request.headers.get("x-csrf-token")
    if not cookie_csrf or not header_csrf:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Missing CSRF token.",
        )
    if not hmac.compare_digest(cookie_csrf, header_csrf):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="CSRF token mismatch.",
        )
    if not parse_valid_csrf_token(header_csrf, settings, expected_binding=expected_binding, now_ts=now_ts):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Invalid or expired CSRF token.",
        )


def authenticate_operator_request(
    request: Request,
    settings: Settings,
    session_store: OperatorSessionStore,
    touch_session: bool = True,
) -> tuple[bool, str, ActiveOperatorSession | None]:
    """Return (authenticated, auth_mechanism, active_session).

    auth_mechanism is 'bearer', 'cookie', or 'none'.
    """
    auth_header = request.headers.get("authorization", "")
    if auth_header.lower().startswith("bearer "):
        bearer_token = auth_header[7:].strip()
        if verify_operator_token(bearer_token, settings):
            return True, "bearer", None
        sess = session_store.verify_session_token(bearer_token, settings, touch=touch_session)
        if sess is not None:
            return True, "bearer", sess

    cookie_token = request.cookies.get(settings.operator_cookie_name)
    sess = session_store.verify_session_token(cookie_token, settings, touch=touch_session)
    if sess is not None:
        return True, "cookie", sess

    return False, "none", None


def require_operator(request: Request) -> None:
    """FastAPI dependency protecting dashboard telemetry and mutating operator routes."""
    settings: Settings = request.app.state.settings
    session_store: OperatorSessionStore = request.app.state.operator_sessions
    clock: Callable[[], float] | None = getattr(request.app.state, "clock", None)
    now_ts = float(clock()) if clock is not None else None

    # Passive polling GET routes (/metrics, /sessions, /actions, /simulate/status)
    # should not keep an idle operator session alive indefinitely.
    path = request.url.path
    is_passive_poll = request.method.upper() == "GET" and path.endswith(
        ("/metrics", "/sessions", "/actions", "/simulate/status")
    )
    authed, mechanism, sess = authenticate_operator_request(
        request, settings, session_store, touch_session=not is_passive_poll
    )
    if not authed:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Operator authentication required. Sign in via the operator console or provide a valid Bearer token.",
        )

    if request.method.upper() in {"POST", "PUT", "PATCH", "DELETE"}:
        if mechanism == "cookie":
            assert sess is not None
            validate_csrf_and_origin(
                request,
                settings,
                expected_binding=sess.csrf_binding,
                now_ts=now_ts,
            )
        else:
            # Even for Bearer clients, reject explicit untrusted browser origins if present.
            req_origin = _extract_request_origin(request)
            if req_origin is not None and not _is_trusted_origin(req_origin, request, settings):
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail="Untrusted request origin.",
                )
