"""Local in-memory gateway enforcement engine with expiry, quotas, and revocation.

Design notes:
- Single-instance in-memory state for the MVP. Distributed deployments require
  shared enforcement state (e.g., Redis or durable gateway store).
- Supports an injectable clock for deterministic expiry and recovery tests.
- Enforces quotas on authorized integrations too.
- Never permanently blocks a session; every restriction has a bounded TTL.
- Includes an application-wide safeguard cap to mitigate session-ID rotation.
"""

from __future__ import annotations

import math
import threading
import time
from collections import deque
from dataclasses import dataclass
from typing import Callable


@dataclass
class ActiveRestriction:
    session_id: str
    decision_id: str
    applied_at: float
    expires_at: float
    duration_s: int
    reason: str
    revoked_at: float | None = None
    rejected_count: int = 0
    allowed_during_limit: int = 0
    quota_window_ts: deque[float] | None = None


@dataclass(frozen=True)
class EnforcementCheck:
    allowed: bool
    http_status: int
    retry_after_s: int
    reason_code: str
    decision_id: str | None = None
    restriction_expires_at: float | None = None
    expired_restriction: ActiveRestriction | None = None


class EnforcementEngine:
    """Enforces temporary rate limits, integration quotas, and app-wide caps."""

    def __init__(
        self,
        max_duration_s: int = 120,
        default_duration_s: int = 20,
        authorized_quota_per_window: int = 20,
        window_seconds: int = 60,
        limited_allowance_per_window: int = 2,
        app_wide_rps_cap: int = 40,
        clock: Callable[[], float] | None = None,
    ) -> None:
        self.max_duration_s = max_duration_s
        self.default_duration_s = min(default_duration_s, max_duration_s)
        self.authorized_quota_per_window = authorized_quota_per_window
        self.window_seconds = window_seconds
        self.limited_allowance_per_window = limited_allowance_per_window
        self.app_wide_rps_cap = app_wide_rps_cap
        self._clock = clock or time.time

        self._lock = threading.RLock()
        self._restrictions: dict[str, ActiveRestriction] = {}
        self._decision_to_session: dict[str, str] = {}
        self._integration_windows: dict[str, deque[float]] = {}
        self._app_wide_ts: deque[float] = deque()
        self._app_wide_blocked_count: int = 0

    def now(self) -> float:
        return float(self._clock())

    def expire_due_restrictions(self, now_ts: float | None = None) -> list[ActiveRestriction]:
        """Expire any restrictions whose TTL has elapsed and return them."""
        now = self.now() if now_ts is None else now_ts
        expired: list[ActiveRestriction] = []
        with self._lock:
            due_ids = [
                sid
                for sid, r in self._restrictions.items()
                if r.expires_at <= now
            ]
            for sid in due_ids:
                r = self._restrictions.pop(sid)
                self._decision_to_session.pop(r.decision_id, None)
                expired.append(r)
        return expired

    def check_request(
        self,
        session_id: str,
        verified_integration: bool,
        route_category: str,
        now_ts: float | None = None,
    ) -> EnforcementCheck:
        """Pre-flight gateway check before serving a protected store route."""
        now = self.now() if now_ts is None else now_ts
        expired_for_session: ActiveRestriction | None = None

        with self._lock:
            # 1. Expire finished restriction for this session first.
            existing = self._restrictions.get(session_id)
            if existing is not None and existing.expires_at <= now:
                expired_for_session = self._restrictions.pop(session_id)
                self._decision_to_session.pop(existing.decision_id, None)
                existing = None

            # 2. Check active temporary rate limit on this session.
            if existing is not None:
                if existing.quota_window_ts is None:
                    existing.quota_window_ts = deque()
                while existing.quota_window_ts and existing.quota_window_ts[0] < now - 10.0:
                    existing.quota_window_ts.popleft()

                # Allow a small trickle so recovery/compliance can be tested? No:
                # during an active rate limit, enforce the configured strict cap.
                remaining_s = max(1, int(math.ceil(existing.expires_at - now)))
                existing.rejected_count += 1
                return EnforcementCheck(
                    allowed=False,
                    http_status=429,
                    retry_after_s=remaining_s,
                    reason_code="temporary_rate_limit_active",
                    decision_id=existing.decision_id,
                    restriction_expires_at=existing.expires_at,
                    expired_restriction=expired_for_session,
                )

            # 3. Check authorized integration quota (even verified bots have quotas!).
            if verified_integration and route_category == "inventory_api":
                dq = self._integration_windows.setdefault(session_id, deque())
                cutoff = now - float(self.window_seconds)
                while dq and dq[0] < cutoff:
                    dq.popleft()
                if len(dq) >= self.authorized_quota_per_window:
                    retry_after = max(
                        1, int(math.ceil((dq[0] + float(self.window_seconds)) - now))
                    )
                    return EnforcementCheck(
                        allowed=False,
                        http_status=429,
                        retry_after_s=retry_after,
                        reason_code="authorized_integration_quota_exceeded",
                        expired_restriction=expired_for_session,
                    )
                dq.append(now)

            # 4. Application-wide safeguard against session-ID rotation floods.
            one_sec_ago = now - 1.0
            while self._app_wide_ts and self._app_wide_ts[0] < one_sec_ago:
                self._app_wide_ts.popleft()
            if len(self._app_wide_ts) >= self.app_wide_rps_cap:
                self._app_wide_blocked_count += 1
                return EnforcementCheck(
                    allowed=False,
                    http_status=429,
                    retry_after_s=1,
                    reason_code="app_wide_safeguard_cap",
                    expired_restriction=expired_for_session,
                )
            self._app_wide_ts.append(now)

            return EnforcementCheck(
                allowed=True,
                http_status=200,
                retry_after_s=0,
                reason_code="allowed",
                expired_restriction=expired_for_session,
            )

    def apply_temporary_limit(
        self,
        session_id: str,
        decision_id: str,
        reason: str,
        duration_s: int | None = None,
        now_ts: float | None = None,
    ) -> ActiveRestriction:
        """Apply a bounded temporary rate limit to a session."""
        now = self.now() if now_ts is None else now_ts
        bounded_duration = max(
            1,
            min(
                self.default_duration_s if duration_s is None else int(duration_s),
                self.max_duration_s,
            ),
        )
        with self._lock:
            existing = self._restrictions.get(session_id)
            if existing is not None and existing.expires_at > now:
                # Preserve existing active limit rather than compounding indefinitely.
                return existing
            restriction = ActiveRestriction(
                session_id=session_id,
                decision_id=decision_id,
                applied_at=now,
                expires_at=now + float(bounded_duration),
                duration_s=bounded_duration,
                reason=reason,
            )
            self._restrictions[session_id] = restriction
            self._decision_to_session[decision_id] = session_id
            return restriction

    def revoke(self, identifier: str, now_ts: float | None = None) -> ActiveRestriction | None:
        """Revoke an active restriction by either decision_id or session_id."""
        now = self.now() if now_ts is None else now_ts
        with self._lock:
            session_id = self._decision_to_session.pop(identifier, identifier)
            restriction = self._restrictions.pop(session_id, None)
            if restriction is not None:
                self._decision_to_session.pop(restriction.decision_id, None)
                restriction.revoked_at = now
            return restriction

    def get_restriction(self, session_id: str, now_ts: float | None = None) -> ActiveRestriction | None:
        now = self.now() if now_ts is None else now_ts
        with self._lock:
            r = self._restrictions.get(session_id)
            if r is not None and r.expires_at <= now:
                self._restrictions.pop(session_id, None)
                self._decision_to_session.pop(r.decision_id, None)
                return None
            return r

    def active_restrictions(self, now_ts: float | None = None) -> list[ActiveRestriction]:
        self.expire_due_restrictions(now_ts)
        with self._lock:
            return list(self._restrictions.values())

    def remove_session(self, session_id: str) -> None:
        """Purge expired session state during retention cleanup."""
        with self._lock:
            r = self._restrictions.pop(session_id, None)
            if r is not None:
                self._decision_to_session.pop(r.decision_id, None)
            self._integration_windows.pop(session_id, None)

    def clear_all(self) -> None:
        with self._lock:
            self._restrictions.clear()
            self._decision_to_session.clear()
            self._integration_windows.clear()
            self._app_wide_ts.clear()
            self._app_wide_blocked_count = 0

    @property
    def app_wide_blocked_count(self) -> int:
        with self._lock:
            return self._app_wide_blocked_count
