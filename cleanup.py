"""Automated retention expiry cleanup service."""

from __future__ import annotations

import threading
import time
from typing import Any, Callable

from backend.agent import PrivacyGuardAgent
from backend.config import Settings


class RetentionCleanupService:
    """Enforces inactivity TTL and maximum lifetime on session-linked data."""

    def __init__(
        self,
        settings: Settings,
        agent: PrivacyGuardAgent,
        clock: Callable[[], float] | None = None,
    ) -> None:
        self.settings = settings
        self.agent = agent
        self._clock = clock or time.time
        self._lock = threading.RLock()
        self.last_cleanup_at: float | None = None
        self.last_deleted_sessions: int = 0
        self.last_deleted_summaries: int = 0
        self.last_deleted_decisions: int = 0
        self.total_deleted_sessions: int = 0
        self.total_deleted_decisions: int = 0
        self.run_count: int = 0

    def run_cleanup(self, now_ts: float | None = None) -> dict[str, Any]:
        now = float(self._clock()) if now_ts is None else now_ts
        inactivity_s = float(self.settings.session_inactivity_ttl_minutes * 60)
        max_lifetime_s = float(self.settings.session_max_lifetime_minutes * 60)

        counts = self.agent.expire_old_sessions(
            inactivity_ttl_s=inactivity_s,
            max_lifetime_s=max_lifetime_s,
            now_ts=now,
        )
        with self._lock:
            self.last_cleanup_at = now
            self.last_deleted_sessions = counts["expired_sessions"]
            self.last_deleted_summaries = counts["deleted_db_summaries"]
            self.last_deleted_decisions = counts["deleted_db_decisions"]
            self.total_deleted_sessions += counts["expired_sessions"]
            self.total_deleted_decisions += counts["deleted_db_decisions"]
            self.run_count += 1
            return self.get_status()

    def get_status(self) -> dict[str, Any]:
        with self._lock:
            return {
                "last_cleanup_at": self.last_cleanup_at,
                "last_deleted_sessions": self.last_deleted_sessions,
                "last_deleted_summaries": self.last_deleted_summaries,
                "last_deleted_decisions": self.last_deleted_decisions,
                "total_deleted_sessions": self.total_deleted_sessions,
                "total_deleted_decisions": self.total_deleted_decisions,
                "run_count": self.run_count,
                "inactivity_ttl_minutes": self.settings.session_inactivity_ttl_minutes,
                "max_lifetime_minutes": self.settings.session_max_lifetime_minutes,
                "cleanup_interval_seconds": self.settings.cleanup_interval_seconds,
            }
