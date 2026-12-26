"""Database storage abstraction: SQLite (default) + optional Supabase REST adapter.

Only sanitized session summaries, structured decisions, and aggregate metrics
are persisted. Live rate limiting remains in-memory inside EnforcementEngine so
requests never block on cloud database writes.
"""

from __future__ import annotations

import json
import sqlite3
import threading
from abc import ABC, abstractmethod
from pathlib import Path
from typing import Any

import httpx

from backend.config import Settings
from backend.privacy import (
    ALLOWED_DECISION_FIELDS,
    ALLOWED_SESSION_SUMMARY_FIELDS,
    get_privacy_logger,
    sanitize_record,
)

logger = get_privacy_logger("privacyguard.db")


class StorageBackend(ABC):
    name: str = "abstract"

    @abstractmethod
    def upsert_session(self, session: dict[str, Any]) -> None: ...

    @abstractmethod
    def insert_decision(self, decision: dict[str, Any]) -> None: ...

    @abstractmethod
    def record_metric_snapshot(self, metric: dict[str, Any]) -> None: ...

    @abstractmethod
    def list_sessions(self, limit: int = 200) -> list[dict[str, Any]]: ...

    @abstractmethod
    def list_decisions(self, session_id: str | None = None, limit: int = 200) -> list[dict[str, Any]]: ...

    @abstractmethod
    def delete_sessions_by_ids(self, session_ids: list[str]) -> dict[str, int]: ...

    @abstractmethod
    def reset_all(self) -> None: ...

    @abstractmethod
    def status(self) -> dict[str, Any]: ...


class SQLiteStorage(StorageBackend):
    """Default local SQLite storage with WAL mode and parameterized queries."""

    name = "sqlite"

    def __init__(self, db_path: Path) -> None:
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._lock = threading.RLock()
        self._last_error: str | None = None
        self._conn = sqlite3.connect(str(self.db_path), check_same_thread=False)
        self._conn.row_factory = sqlite3.Row
        self._init_schema()

    def _init_schema(self) -> None:
        with self._lock:
            self._conn.execute("PRAGMA journal_mode=WAL;")
            self._conn.executescript(
                """
                CREATE TABLE IF NOT EXISTS sessions (
                    session_id TEXT PRIMARY KEY,
                    created_at REAL NOT NULL,
                    last_seen REAL NOT NULL,
                    verified_integration INTEGER NOT NULL DEFAULT 0,
                    auth_status TEXT NOT NULL DEFAULT 'none',
                    risk_level TEXT NOT NULL DEFAULT 'low',
                    current_action TEXT NOT NULL DEFAULT 'allow',
                    recovery_status TEXT NOT NULL DEFAULT 'normal',
                    is_simulated INTEGER NOT NULL DEFAULT 0
                );

                CREATE TABLE IF NOT EXISTS behavior_summaries (
                    session_id TEXT PRIMARY KEY,
                    updated_at REAL NOT NULL,
                    request_count INTEGER NOT NULL DEFAULT 0,
                    allowed_count INTEGER NOT NULL DEFAULT 0,
                    limited_count INTEGER NOT NULL DEFAULT 0,
                    error_count INTEGER NOT NULL DEFAULT 0,
                    requests_per_window REAL NOT NULL DEFAULT 0,
                    mean_interval_s REAL NOT NULL DEFAULT 0,
                    std_interval_s REAL NOT NULL DEFAULT 0,
                    repeated_route_ratio REAL NOT NULL DEFAULT 0,
                    burst_count INTEGER NOT NULL DEFAULT 0,
                    error_rate REAL NOT NULL DEFAULT 0,
                    anomaly_score REAL NOT NULL DEFAULT 0,
                    detector_mode TEXT NOT NULL DEFAULT 'isolation_forest',
                    route_category_counts_json TEXT NOT NULL DEFAULT '{}',
                    restriction_expires_at REAL,
                    post_expiry_ok_count INTEGER NOT NULL DEFAULT 0,
                    FOREIGN KEY (session_id) REFERENCES sessions(session_id) ON DELETE CASCADE
                );

                CREATE TABLE IF NOT EXISTS decisions (
                    decision_id TEXT PRIMARY KEY,
                    session_id TEXT NOT NULL,
                    timestamp REAL NOT NULL,
                    stage TEXT NOT NULL,
                    event_type TEXT NOT NULL,
                    risk_level TEXT NOT NULL,
                    action TEXT NOT NULL,
                    anomaly_score REAL NOT NULL DEFAULT 0,
                    detector_mode TEXT NOT NULL DEFAULT 'isolation_forest',
                    reasons_json TEXT NOT NULL DEFAULT '[]',
                    evidence_json TEXT NOT NULL DEFAULT '{}',
                    verified_integration INTEGER NOT NULL DEFAULT 0,
                    restriction_duration_s INTEGER,
                    restriction_expires_at REAL,
                    http_status INTEGER,
                    outcome TEXT NOT NULL DEFAULT ''
                );

                CREATE TABLE IF NOT EXISTS aggregate_metrics (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    timestamp REAL NOT NULL,
                    total_requests INTEGER NOT NULL DEFAULT 0,
                    allowed_requests INTEGER NOT NULL DEFAULT 0,
                    limited_requests INTEGER NOT NULL DEFAULT 0,
                    active_restrictions INTEGER NOT NULL DEFAULT 0,
                    suspicious_sessions INTEGER NOT NULL DEFAULT 0
                );

                CREATE INDEX IF NOT EXISTS idx_sessions_last_seen ON sessions(last_seen);
                CREATE INDEX IF NOT EXISTS idx_decisions_session ON decisions(session_id);
                CREATE INDEX IF NOT EXISTS idx_decisions_ts ON decisions(timestamp DESC);
                """
            )
            self._conn.commit()

    def upsert_session(self, session: dict[str, Any]) -> None:
        clean = sanitize_record(session, ALLOWED_SESSION_SUMMARY_FIELDS)
        with self._lock:
            try:
                self._conn.execute(
                    """
                    INSERT INTO sessions (
                        session_id, created_at, last_seen, verified_integration,
                        auth_status, risk_level, current_action, recovery_status, is_simulated
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                    ON CONFLICT(session_id) DO UPDATE SET
                        last_seen=excluded.last_seen,
                        verified_integration=excluded.verified_integration,
                        auth_status=excluded.auth_status,
                        risk_level=excluded.risk_level,
                        current_action=excluded.current_action,
                        recovery_status=excluded.recovery_status,
                        is_simulated=excluded.is_simulated
                    """,
                    (
                        clean["session_id"],
                        float(clean["created_at"]),
                        float(clean["last_seen"]),
                        int(bool(clean.get("verified_integration", False))),
                        str(clean.get("auth_status", "none")),
                        str(clean.get("risk_level", "low")),
                        str(clean.get("current_action", "allow")),
                        str(clean.get("recovery_status", "normal")),
                        int(bool(clean.get("is_simulated", False))),
                    ),
                )
                self._conn.execute(
                    """
                    INSERT INTO behavior_summaries (
                        session_id, updated_at, request_count, allowed_count, limited_count,
                        error_count, requests_per_window, mean_interval_s, std_interval_s,
                        repeated_route_ratio, burst_count, error_rate, anomaly_score,
                        detector_mode, route_category_counts_json, restriction_expires_at,
                        post_expiry_ok_count
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    ON CONFLICT(session_id) DO UPDATE SET
                        updated_at=excluded.updated_at,
                        request_count=excluded.request_count,
                        allowed_count=excluded.allowed_count,
                        limited_count=excluded.limited_count,
                        error_count=excluded.error_count,
                        requests_per_window=excluded.requests_per_window,
                        mean_interval_s=excluded.mean_interval_s,
                        std_interval_s=excluded.std_interval_s,
                        repeated_route_ratio=excluded.repeated_route_ratio,
                        burst_count=excluded.burst_count,
                        error_rate=excluded.error_rate,
                        anomaly_score=excluded.anomaly_score,
                        detector_mode=excluded.detector_mode,
                        route_category_counts_json=excluded.route_category_counts_json,
                        restriction_expires_at=excluded.restriction_expires_at,
                        post_expiry_ok_count=excluded.post_expiry_ok_count
                    """,
                    (
                        clean["session_id"],
                        float(clean["last_seen"]),
                        int(clean.get("request_count", 0)),
                        int(clean.get("allowed_count", 0)),
                        int(clean.get("limited_count", 0)),
                        int(clean.get("error_count", 0)),
                        float(clean.get("requests_per_window", 0.0)),
                        float(clean.get("mean_interval_s", 0.0)),
                        float(clean.get("std_interval_s", 0.0)),
                        float(clean.get("repeated_route_ratio", 0.0)),
                        int(clean.get("burst_count", 0)),
                        float(clean.get("error_rate", 0.0)),
                        float(clean.get("anomaly_score", 0.0)),
                        str(clean.get("detector_mode", "isolation_forest")),
                        json.dumps(clean.get("route_category_counts", {})),
                        clean.get("restriction_expires_at"),
                        int(clean.get("post_expiry_ok_count", 0)),
                    ),
                )
                self._conn.commit()
                self._last_error = None
            except sqlite3.Error as exc:
                self._last_error = f"SQLite write failed: {exc}"
                logger.error("SQLite upsert_session error: %s", type(exc).__name__)

    def insert_decision(self, decision: dict[str, Any]) -> None:
        clean = sanitize_record(decision, ALLOWED_DECISION_FIELDS)
        with self._lock:
            try:
                self._conn.execute(
                    """
                    INSERT OR REPLACE INTO decisions (
                        decision_id, session_id, timestamp, stage, event_type,
                        risk_level, action, anomaly_score, detector_mode,
                        reasons_json, evidence_json, verified_integration,
                        restriction_duration_s, restriction_expires_at, http_status, outcome
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        clean["decision_id"],
                        clean["session_id"],
                        float(clean["timestamp"]),
                        str(clean.get("stage", "decide")),
                        str(clean.get("event_type", "decision")),
                        str(clean.get("risk_level", "low")),
                        str(clean.get("action", "allow")),
                        float(clean.get("anomaly_score", 0.0)),
                        str(clean.get("detector_mode", "isolation_forest")),
                        json.dumps(clean.get("reasons", [])),
                        json.dumps(clean.get("evidence", {})),
                        int(bool(clean.get("verified_integration", False))),
                        clean.get("restriction_duration_s"),
                        clean.get("restriction_expires_at"),
                        clean.get("http_status"),
                        str(clean.get("outcome", "")),
                    ),
                )
                self._conn.commit()
                self._last_error = None
            except sqlite3.Error as exc:
                self._last_error = f"SQLite decision write failed: {exc}"
                logger.error("SQLite insert_decision error: %s", type(exc).__name__)

    def record_metric_snapshot(self, metric: dict[str, Any]) -> None:
        with self._lock:
            try:
                self._conn.execute(
                    """
                    INSERT INTO aggregate_metrics (
                        timestamp, total_requests, allowed_requests, limited_requests,
                        active_restrictions, suspicious_sessions
                    ) VALUES (?, ?, ?, ?, ?, ?)
                    """,
                    (
                        float(metric["timestamp"]),
                        int(metric["total_requests"]),
                        int(metric["allowed_requests"]),
                        int(metric["limited_requests"]),
                        int(metric["active_restrictions"]),
                        int(metric["suspicious_sessions"]),
                    ),
                )
                self._conn.commit()
            except sqlite3.Error as exc:
                self._last_error = f"SQLite metric write failed: {exc}"

    def list_sessions(self, limit: int = 200) -> list[dict[str, Any]]:
        with self._lock:
            rows = self._conn.execute(
                """
                SELECT s.*, b.request_count, b.allowed_count, b.limited_count, b.error_count,
                       b.requests_per_window, b.mean_interval_s, b.std_interval_s,
                       b.repeated_route_ratio, b.burst_count, b.error_rate, b.anomaly_score,
                       b.detector_mode, b.route_category_counts_json, b.restriction_expires_at,
                       b.post_expiry_ok_count
                FROM sessions s
                LEFT JOIN behavior_summaries b ON b.session_id = s.session_id
                ORDER BY s.last_seen DESC
                LIMIT ?
                """,
                (int(limit),),
            ).fetchall()
            out: list[dict[str, Any]] = []
            for r in rows:
                d = dict(r)
                d["verified_integration"] = bool(d["verified_integration"])
                d["is_simulated"] = bool(d["is_simulated"])
                d["route_category_counts"] = json.loads(
                    d.pop("route_category_counts_json", "{}") or "{}"
                )
                out.append(d)
            return out

    def list_decisions(self, session_id: str | None = None, limit: int = 200) -> list[dict[str, Any]]:
        with self._lock:
            if session_id:
                rows = self._conn.execute(
                    "SELECT * FROM decisions WHERE session_id = ? ORDER BY timestamp DESC LIMIT ?",
                    (session_id, int(limit)),
                ).fetchall()
            else:
                rows = self._conn.execute(
                    "SELECT * FROM decisions ORDER BY timestamp DESC LIMIT ?",
                    (int(limit),),
                ).fetchall()
            out: list[dict[str, Any]] = []
            for r in rows:
                d = dict(r)
                d["verified_integration"] = bool(d["verified_integration"])
                d["reasons"] = json.loads(d.pop("reasons_json", "[]") or "[]")
                d["evidence"] = json.loads(d.pop("evidence_json", "{}") or "{}")
                out.append(d)
            return out

    def delete_sessions_by_ids(self, session_ids: list[str]) -> dict[str, int]:
        if not session_ids:
            return {"sessions": 0, "summaries": 0, "decisions": 0}
        placeholders = ",".join("?" for _ in session_ids)
        with self._lock:
            cur_d = self._conn.execute(
                f"DELETE FROM decisions WHERE session_id IN ({placeholders})", session_ids
            )
            cur_b = self._conn.execute(
                f"DELETE FROM behavior_summaries WHERE session_id IN ({placeholders})", session_ids
            )
            cur_s = self._conn.execute(
                f"DELETE FROM sessions WHERE session_id IN ({placeholders})", session_ids
            )
            self._conn.commit()
            return {
                "sessions": max(0, cur_s.rowcount),
                "summaries": max(0, cur_b.rowcount),
                "decisions": max(0, cur_d.rowcount),
            }

    def reset_all(self) -> None:
        with self._lock:
            self._conn.executescript(
                """
                DELETE FROM decisions;
                DELETE FROM behavior_summaries;
                DELETE FROM sessions;
                DELETE FROM aggregate_metrics;
                """
            )
            self._conn.commit()

    def get_table_counts(self) -> dict[str, int]:
        with self._lock:
            counts: dict[str, int] = {}
            for table in ("sessions", "behavior_summaries", "decisions", "aggregate_metrics"):
                row = self._conn.execute(f"SELECT COUNT(*) AS c FROM {table}").fetchone()
                counts[table] = int(row["c"]) if row else 0
            return counts

    def status(self) -> dict[str, Any]:
        return {
            "backend": "sqlite",
            "connected": self._last_error is None,
            "supabase_configured": False,
            "location": self.db_path.name,
            "counts": self.get_table_counts(),
            "last_error": self._last_error,
        }


class SupabaseRestAdapter:
    """Optional server-side Supabase PostgreSQL REST adapter.

    Uses the service_role key exclusively on the backend. Failures are tracked
    visibly so the dashboard never hides storage outages.
    """

    def __init__(self, url: str, service_role_key: str) -> None:
        self.base_url = url.rstrip("/") + "/rest/v1"
        self._headers = {
            "apikey": service_role_key,
            "Authorization": f"Bearer {service_role_key}",
            "Content-Type": "application/json",
            "Prefer": "resolution=merge-duplicates,return=minimal",
        }
        self.last_error: str | None = None
        self.last_sync_ok: bool = False
        self._client = httpx.Client(timeout=4.0)

    def sync_session(self, session: dict[str, Any]) -> None:
        clean = sanitize_record(session, ALLOWED_SESSION_SUMMARY_FIELDS)
        session_row = {
            "session_id": clean["session_id"],
            "created_at": clean["created_at"],
            "last_seen": clean["last_seen"],
            "verified_integration": bool(clean.get("verified_integration", False)),
            "auth_status": str(clean.get("auth_status", "none")),
            "risk_level": str(clean.get("risk_level", "low")),
            "current_action": str(clean.get("current_action", "allow")),
            "recovery_status": str(clean.get("recovery_status", "normal")),
            "is_simulated": bool(clean.get("is_simulated", False)),
        }
        summary_row = {
            "session_id": clean["session_id"],
            "updated_at": clean["last_seen"],
            "request_count": int(clean.get("request_count", 0)),
            "allowed_count": int(clean.get("allowed_count", 0)),
            "limited_count": int(clean.get("limited_count", 0)),
            "error_count": int(clean.get("error_count", 0)),
            "requests_per_window": float(clean.get("requests_per_window", 0.0)),
            "mean_interval_s": float(clean.get("mean_interval_s", 0.0)),
            "std_interval_s": float(clean.get("std_interval_s", 0.0)),
            "repeated_route_ratio": float(clean.get("repeated_route_ratio", 0.0)),
            "burst_count": int(clean.get("burst_count", 0)),
            "error_rate": float(clean.get("error_rate", 0.0)),
            "anomaly_score": float(clean.get("anomaly_score", 0.0)),
            "detector_mode": str(clean.get("detector_mode", "isolation_forest")),
            "route_category_counts": clean.get("route_category_counts", {}),
            "restriction_expires_at": clean.get("restriction_expires_at"),
            "post_expiry_ok_count": int(clean.get("post_expiry_ok_count", 0)),
        }
        try:
            r1 = self._client.post(f"{self.base_url}/sessions", headers=self._headers, json=session_row)
            r1.raise_for_status()
            r2 = self._client.post(
                f"{self.base_url}/behavior_summaries", headers=self._headers, json=summary_row
            )
            r2.raise_for_status()
            self.last_error = None
            self.last_sync_ok = True
        except Exception as exc:
            self.last_sync_ok = False
            self.last_error = f"Supabase sync failed ({type(exc).__name__})"

    def sync_decision(self, decision: dict[str, Any]) -> None:
        clean = sanitize_record(decision, ALLOWED_DECISION_FIELDS)
        try:
            r = self._client.post(f"{self.base_url}/decisions", headers=self._headers, json=clean)
            r.raise_for_status()
            self.last_error = None
            self.last_sync_ok = True
        except Exception as exc:
            self.last_sync_ok = False
            self.last_error = f"Supabase decision sync failed ({type(exc).__name__})"

    def delete_sessions(self, session_ids: list[str]) -> None:
        if not session_ids:
            return
        in_list = ",".join(session_ids)
        try:
            for table in ("decisions", "behavior_summaries", "sessions"):
                r = self._client.delete(
                    f"{self.base_url}/{table}",
                    headers=self._headers,
                    params={"session_id": f"in.({in_list})"},
                )
                r.raise_for_status()
            self.last_error = None
        except Exception as exc:
            self.last_sync_ok = False
            self.last_error = f"Supabase cleanup failed ({type(exc).__name__})"


class HybridStorage(SQLiteStorage):
    """Uses SQLite as fast local durability + mirrors sanitized rows to Supabase if configured."""

    def __init__(self, settings: Settings) -> None:
        super().__init__(settings.sqlite_db_path)
        self.supabase: SupabaseRestAdapter | None = None
        if settings.supabase_enabled:
            self.supabase = SupabaseRestAdapter(
                url=settings.supabase_url,
                service_role_key=settings.supabase_service_role_key,
            )
            self.name = "sqlite+supabase"

    def upsert_session(self, session: dict[str, Any]) -> None:
        super().upsert_session(session)
        if self.supabase is not None:
            self.supabase.sync_session(session)

    def insert_decision(self, decision: dict[str, Any]) -> None:
        super().insert_decision(decision)
        if self.supabase is not None:
            self.supabase.sync_decision(decision)

    def delete_sessions_by_ids(self, session_ids: list[str]) -> dict[str, int]:
        counts = super().delete_sessions_by_ids(session_ids)
        if self.supabase is not None and session_ids:
            self.supabase.delete_sessions(session_ids)
        return counts

    def status(self) -> dict[str, Any]:
        base = super().status()
        if self.supabase is not None:
            base["backend"] = "sqlite+supabase"
            base["supabase_configured"] = True
            base["supabase_connected"] = self.supabase.last_sync_ok and self.supabase.last_error is None
            if self.supabase.last_error:
                base["last_error"] = self.supabase.last_error
        return base
