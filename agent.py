"""Bounded 7-stage decision agent for PrivacyGuard AI.

Workflow stages:
1. Observe     - ingest sanitized behavioral event (allowlist only)
2. Analyze     - compute causal rolling-window features & anomaly score
3. Investigate - inspect corroborating signals & server-verified integration permissions
4. Decide      - select proportionate action (allow | monitor | temp_rate_limit)
5. Act         - apply temporary restriction or quota via EnforcementEngine
6. Verify      - track enforcement outcomes (2xx allowed vs 429 rejected)
7. Recover     - expire restrictions and reassess subsequent acceptable activity
                 (never claims recovery until enough acceptable requests occur)
"""

from __future__ import annotations

import secrets
import threading
import time
from collections import deque
from dataclasses import dataclass, field
from typing import Any, Callable

from backend.config import Settings
from backend.database import StorageBackend
from backend.detector import AnomalyDetector, DetectionResult
from backend.enforcement import ActiveRestriction, EnforcementCheck, EnforcementEngine
from backend.features import BehaviorFeatures, extract_features
from backend.privacy import ALLOWED_EVENT_FIELDS, sanitize_event


@dataclass
class SessionState:
    session_id: str
    created_at: float
    last_seen: float
    events: deque[dict[str, Any]] = field(default_factory=lambda: deque(maxlen=120))
    request_count: int = 0
    allowed_count: int = 0
    limited_count: int = 0
    error_count: int = 0
    route_category_counts: dict[str, int] = field(default_factory=dict)
    verified_integration: bool = False
    auth_status: str = "none"
    anomaly_score: float = 0.0
    score_explanation: str = "Awaiting sufficient observations."
    corroborating_signals: list[str] = field(default_factory=list)
    detector_mode: str = "isolation_forest"
    risk_level: str = "low"  # low | medium | high
    current_action: str = "allow"  # allow | monitor | temp_rate_limit
    restriction_expires_at: float | None = None
    recovery_status: str = "normal"  # normal | restricted | expired_reassessing | recovered
    post_expiry_ok_count: int = 0
    last_features: dict[str, Any] = field(default_factory=dict)
    is_simulated: bool = False
    last_decision_id: str | None = None

    def to_summary_dict(self, now_ts: float) -> dict[str, Any]:
        remaining_s = (
            max(0, int(round(self.restriction_expires_at - now_ts)))
            if self.restriction_expires_at and self.restriction_expires_at > now_ts
            else 0
        )
        return {
            "session_id": self.session_id,
            "created_at": self.created_at,
            "last_seen": self.last_seen,
            "request_count": self.request_count,
            "allowed_count": self.allowed_count,
            "limited_count": self.limited_count,
            "error_count": self.error_count,
            "route_category_counts": dict(self.route_category_counts),
            "requests_per_window": self.last_features.get("requests_per_window", 0.0),
            "mean_interval_s": self.last_features.get("mean_interval_s", 0.0),
            "std_interval_s": self.last_features.get("std_interval_s", 0.0),
            "repeated_route_ratio": self.last_features.get("repeated_route_ratio", 0.0),
            "burst_count": self.last_features.get("burst_count", 0),
            "error_rate": self.last_features.get("error_rate", 0.0),
            "verified_integration": self.verified_integration,
            "auth_status": self.auth_status,
            "anomaly_score": round(self.anomaly_score, 4),
            "score_explanation": self.score_explanation,
            "corroborating_signals": list(self.corroborating_signals),
            "detector_mode": self.detector_mode,
            "risk_level": self.risk_level,
            "current_action": self.current_action,
            "restriction_expires_at": self.restriction_expires_at,
            "restriction_remaining_s": remaining_s,
            "recovery_status": self.recovery_status,
            "post_expiry_ok_count": self.post_expiry_ok_count,
            "is_simulated": self.is_simulated,
            "last_decision_id": self.last_decision_id,
        }


def _new_decision_id() -> str:
    return f"dec_{secrets.token_hex(6)}"


class PrivacyGuardAgent:
    """Coordinates privacy filtering, ML detection, policy decisions, enforcement, and recovery."""

    def __init__(
        self,
        settings: Settings,
        detector: AnomalyDetector,
        enforcement: EnforcementEngine,
        storage: StorageBackend,
        clock: Callable[[], float] | None = None,
    ) -> None:
        self.settings = settings
        self.detector = detector
        self.enforcement = enforcement
        self.storage = storage
        self._clock = clock or time.time

        self._lock = threading.RLock()
        self._sessions: dict[str, SessionState] = {}
        self._decisions: deque[dict[str, Any]] = deque(maxlen=600)
        # Time-bucketed traffic series (1-second buckets, bounded last 180 buckets)
        self._traffic_buckets: deque[dict[str, int]] = deque(maxlen=180)
        self._total_requests = 0
        self._allowed_requests = 0
        self._limited_requests = 0

    def now(self) -> float:
        return float(self._clock())

    def _get_or_create_session(
        self, session_id: str, now_ts: float, is_simulated: bool = False
    ) -> SessionState:
        sess = self._sessions.get(session_id)
        if sess is None:
            sess = SessionState(
                session_id=session_id,
                created_at=now_ts,
                last_seen=now_ts,
                detector_mode=self.detector.mode,
                is_simulated=is_simulated,
            )
            self._sessions[session_id] = sess
        else:
            sess.last_seen = now_ts
            if is_simulated:
                sess.is_simulated = True
        return sess

    def _record_traffic_bucket(self, now_ts: float, allowed: bool) -> None:
        sec = int(now_ts)
        if self._traffic_buckets and self._traffic_buckets[-1]["ts"] == sec:
            bucket = self._traffic_buckets[-1]
        else:
            bucket = {"ts": sec, "allowed": 0, "limited": 0}
            self._traffic_buckets.append(bucket)
        if allowed:
            bucket["allowed"] += 1
        else:
            bucket["limited"] += 1

    def _emit_decision(
        self,
        session: SessionState,
        now_ts: float,
        stage: str,
        event_type: str,
        action: str,
        reasons: list[str],
        evidence: dict[str, Any],
        http_status: int | None = None,
        outcome: str = "",
        restriction_duration_s: int | None = None,
        restriction_expires_at: float | None = None,
    ) -> dict[str, Any]:
        record = {
            "decision_id": _new_decision_id(),
            "session_id": session.session_id,
            "timestamp": now_ts,
            "stage": stage,
            "event_type": event_type,
            "risk_level": session.risk_level,
            "action": action,
            "anomaly_score": round(session.anomaly_score, 4),
            "detector_mode": session.detector_mode,
            "reasons": reasons,
            "evidence": evidence,
            "verified_integration": session.verified_integration,
            "restriction_duration_s": restriction_duration_s,
            "restriction_expires_at": restriction_expires_at,
            "http_status": http_status,
            "outcome": outcome,
        }
        self._decisions.appendleft(record)
        session.last_decision_id = record["decision_id"]
        self.storage.insert_decision(record)
        return record

    def _handle_expired_restriction(
        self, expired: ActiveRestriction, now_ts: float
    ) -> None:
        sess = self._sessions.get(expired.session_id)
        if sess is None:
            return
        sess.current_action = "monitor"
        sess.restriction_expires_at = None
        sess.recovery_status = "expired_reassessing"
        sess.post_expiry_ok_count = 0
        self._emit_decision(
            session=sess,
            now_ts=now_ts,
            stage="recover",
            event_type="restriction_expired",
            action="monitor",
            reasons=[
                "Temporary rate limit duration elapsed.",
                "Expiry alone does not confirm recovery; reassessing subsequent activity.",
            ],
            evidence={
                "expired_decision_id": expired.decision_id,
                "rejected_during_limit": expired.rejected_count,
                "recovery_required_ok_requests": self.settings.recovery_observations_required,
            },
            http_status=None,
            outcome="awaiting_reassessment",
        )
        self.storage.upsert_session(sess.to_summary_dict(now_ts))

    def sweep_expired_restrictions(self, now_ts: float | None = None) -> list[str]:
        now = self.now() if now_ts is None else now_ts
        expired_list = self.enforcement.expire_due_restrictions(now)
        with self._lock:
            for exp in expired_list:
                self._handle_expired_restriction(exp, now)
        return [e.session_id for e in expired_list]

    def evaluate_preflight(
        self,
        session_id: str,
        route_category: str,
        auth_status: str,
        is_simulated: bool = False,
        now_ts: float | None = None,
    ) -> EnforcementCheck:
        """Stage 5/6 gate: check whether an incoming request may proceed."""
        now = self.now() if now_ts is None else now_ts
        verified = auth_status == "verified_integration"
        check = self.enforcement.check_request(
            session_id=session_id,
            verified_integration=verified,
            route_category=route_category,
            now_ts=now,
        )
        with self._lock:
            if check.expired_restriction is not None:
                self._handle_expired_restriction(check.expired_restriction, now)
            if not check.allowed:
                sess = self._get_or_create_session(session_id, now, is_simulated=is_simulated)
                sess.verified_integration = verified
                sess.auth_status = auth_status
                sess.request_count += 1
                sess.limited_count += 1
                sess.error_count += 1
                sess.route_category_counts[route_category] = (
                    sess.route_category_counts.get(route_category, 0) + 1
                )
                self._total_requests += 1
                self._limited_requests += 1
                self._record_traffic_bucket(now, allowed=False)

                # Observe sanitized rejected event so evidence stays accurate.
                clean_event = sanitize_event(
                    {
                        "session_id": session_id,
                        "timestamp": now,
                        "route_category": route_category,
                        "status_category": "429",
                        "verified_integration": verified,
                        "auth_status": auth_status,
                    }
                )
                sess.events.append(clean_event)

                if check.reason_code == "authorized_integration_quota_exceeded":
                    sess.current_action = "temp_rate_limit"
                    sess.risk_level = "medium"
                    sess.restriction_expires_at = now + check.retry_after_s
                    self._emit_decision(
                        session=sess,
                        now_ts=now,
                        stage="act",
                        event_type="quota_exceeded",
                        action="temp_rate_limit",
                        reasons=[
                            "Verified integration exceeded its configured per-window quota.",
                            f"Returned HTTP 429 with Retry-After={check.retry_after_s}s.",
                        ],
                        evidence={
                            "quota_per_window": self.settings.authorized_integration_quota_per_window,
                            "window_seconds": self.settings.feature_window_seconds,
                            "retry_after_s": check.retry_after_s,
                        },
                        http_status=429,
                        outcome="rejected_429",
                        restriction_duration_s=check.retry_after_s,
                        restriction_expires_at=sess.restriction_expires_at,
                    )
                elif check.reason_code == "app_wide_safeguard_cap":
                    self._emit_decision(
                        session=sess,
                        now_ts=now,
                        stage="verify",
                        event_type="safeguard_triggered",
                        action="temp_rate_limit",
                        reasons=[
                            "Application-wide request cap reached (mitigates session-ID rotation floods)."
                        ],
                        evidence={"cap_rps": self.settings.app_wide_rps_cap if hasattr(self.settings, "app_wide_rps_cap") else self.settings.app_wide_requests_per_second_cap},
                        http_status=429,
                        outcome="rejected_429",
                    )
                else:
                    sess.current_action = "temp_rate_limit"
                    sess.recovery_status = "restricted"
                    # Emit rejection telemetry concisely (avoid flooding DB on massive bursts).
                    if sess.limited_count <= 5 or sess.limited_count % 5 == 0:
                        self._emit_decision(
                            session=sess,
                            now_ts=now,
                            stage="verify",
                            event_type="excess_request_rejected",
                            action="temp_rate_limit",
                            reasons=[
                                "Active temporary rate limit enforced in gateway.",
                                f"Returned HTTP 429 with Retry-After={check.retry_after_s}s.",
                            ],
                            evidence={
                                "limited_count": sess.limited_count,
                                "retry_after_s": check.retry_after_s,
                            },
                            http_status=429,
                            outcome="rejected_429",
                            restriction_expires_at=check.restriction_expires_at,
                        )
                self.storage.upsert_session(sess.to_summary_dict(now))
        return check

    def process_completed_request(
        self,
        raw_event: dict[str, Any],
        is_simulated: bool = False,
        duration_override_s: int | None = None,
        now_ts: float | None = None,
    ) -> dict[str, Any]:
        """Run Observe -> Analyze -> Investigate -> Decide -> Act -> Verify -> Recover."""
        clean_event = sanitize_event(raw_event)
        # Ensure timestamp is set cleanly.
        now = float(clean_event.get("timestamp", now_ts if now_ts is not None else self.now()))
        clean_event["timestamp"] = now

        # Defensive guarantee that no forbidden keys leaked.
        assert set(clean_event.keys()).issubset(ALLOWED_EVENT_FIELDS)

        session_id = str(clean_event["session_id"])
        route_cat = str(clean_event["route_category"])
        status_cat = str(clean_event["status_category"])
        verified = bool(clean_event["verified_integration"])
        auth_status = str(clean_event["auth_status"])
        http_status_approx = 200 if status_cat == "2xx" else (429 if status_cat == "429" else 401 if auth_status == "invalid_credential" else 404)

        with self._lock:
            sess = self._get_or_create_session(session_id, now, is_simulated=is_simulated)
            prev_action = sess.current_action
            prev_risk = sess.risk_level

            # 1. OBSERVE
            sess.events.append(clean_event)
            sess.request_count += 1
            sess.allowed_count += 1
            if status_cat in {"4xx", "429", "5xx"}:
                sess.error_count += 1
            sess.route_category_counts[route_cat] = (
                sess.route_category_counts.get(route_cat, 0) + 1
            )
            sess.verified_integration = verified
            sess.auth_status = auth_status
            self._total_requests += 1
            self._allowed_requests += 1
            self._record_traffic_bucket(now, allowed=True)

            # 2. ANALYZE (causal rolling-window features + detector scoring)
            # When reassessing after expiry, score post-expiry window if healthy requests arrived
            analysis_events = list(sess.events)
            features: BehaviorFeatures = extract_features(
                analysis_events,
                now_ts=now,
                window_seconds=self.settings.feature_window_seconds,
            )
            detection: DetectionResult = self.detector.score(features, auth_status=auth_status)
            sess.last_features = features.to_dict()
            sess.anomaly_score = detection.anomaly_score
            sess.score_explanation = detection.score_explanation
            sess.corroborating_signals = list(detection.corroborating_signals)
            sess.detector_mode = detection.detector_mode

            # 3. INVESTIGATE + 4. DECIDE (never restrict on anomaly score alone!)
            action = "allow"
            risk = "low"
            reasons: list[str] = []
            event_type = "activity_observed"
            stage = "observe"
            limit_duration_s: int | None = None

            if verified:
                action = "allow"
                risk = "low"
                stage = "investigate"
                reasons = [
                    "Server-side integration credential verified.",
                    f"Within configured quota ({self.settings.authorized_integration_quota_per_window} req/{self.settings.feature_window_seconds}s).",
                ]
            elif auth_status == "invalid_credential" and features.observation_count >= 3:
                action = "temp_rate_limit"
                risk = "high"
                stage = "decide"
                event_type = "rate_limit_applied"
                limit_duration_s = duration_override_s or self.settings.default_rate_limit_duration_seconds
                reasons = [
                    "Repeated unauthorized attempts to inventory endpoint with invalid credentials.",
                    "Corroborated by server-side credential verification failure and elevated error rate.",
                ]
            elif (
                (detection.detector_mode == "isolation_forest" and detection.is_anomalous and detection.signal_count >= 1)
                or (detection.detector_mode == "rules_only_fallback" and detection.signal_count >= 2)
                or detection.signal_count >= 3
            ):
                # Do NOT restrict if currently inside post-expiry reassessment and this single request is benign
                if sess.recovery_status == "expired_reassessing" and status_cat == "2xx" and features.observation_count > 1:
                    gap = features.events_gap if hasattr(features, "events_gap") else (now - float(analysis_events[-2]["timestamp"]))
                    if gap >= 0.8:
                        # Acceptable paced post-expiry behavior: evaluate for recovery below.
                        action = "monitor"
                        risk = "medium"
                        stage = "recover"
                        reasons = [
                            "Post-expiry request arrived at a calm pace; continuing reassessment."
                        ]
                    else:
                        action = "temp_rate_limit"
                        risk = "high"
                        stage = "decide"
                        event_type = "rate_limit_applied"
                        limit_duration_s = duration_override_s or self.settings.default_rate_limit_duration_seconds
                        reasons = [
                            "Suspicious automated behavior resumed immediately after restriction expiry.",
                            f"Anomaly indicator {detection.anomaly_score:.2f} corroborated by {detection.signal_count} signal(s): {', '.join(detection.corroborating_signals)}.",
                        ]
                else:
                    action = "temp_rate_limit"
                    risk = "high"
                    stage = "decide"
                    event_type = "rate_limit_applied"
                    limit_duration_s = duration_override_s or self.settings.default_rate_limit_duration_seconds
                    reasons = [
                        f"Suspicious pattern detected ({detection.detector_mode}): anomaly indicator {detection.anomaly_score:.2f}.",
                        f"Corroborating signals ({detection.signal_count}): {', '.join(detection.corroborating_signals)}.",
                        "Proportionate temporary rate limit selected (never permanent block).",
                    ]
            elif detection.is_monitor_worthy or detection.signal_count >= 1 or auth_status == "invalid_credential":
                action = "monitor"
                risk = "medium"
                stage = "investigate"
                event_type = "anomaly_evaluated"
                if detection.is_anomalous and detection.signal_count == 0:
                    reasons = [
                        f"Elevated anomaly indicator ({detection.anomaly_score:.2f}) without corroborating signals.",
                        "Policy forbids restricting on anomaly score alone; monitoring instead.",
                    ]
                else:
                    reasons = [
                        "Mild behavioral deviation observed without sufficient corroboration to restrict.",
                        f"Signals observed: {', '.join(detection.corroborating_signals) or 'elevated score'}.",
                    ]
            else:
                action = "allow"
                risk = "low"
                stage = "observe"
                reasons = ["Behavioral metrics remain consistent with legitimate browsing."]

            # 7. RECOVER reassessment logic
            if sess.recovery_status == "expired_reassessing" and action != "temp_rate_limit":
                if status_cat == "2xx":
                    sess.post_expiry_ok_count += 1
                    if sess.post_expiry_ok_count >= self.settings.recovery_observations_required:
                        sess.recovery_status = "recovered"
                        action = "allow"
                        risk = "low"
                        stage = "recover"
                        event_type = "recovery_confirmed"
                        reasons = [
                            f"Confirmed {sess.post_expiry_ok_count} subsequent acceptable requests after restriction expiry.",
                            "Session reassessed and transitioned from restricted/expired to recovered.",
                        ]
                    else:
                        stage = "recover"
                        event_type = "activity_reassessed"
                        action = "monitor"
                        risk = "medium"
                        reasons = [
                            f"Post-expiry reassessment in progress ({sess.post_expiry_ok_count}/{self.settings.recovery_observations_required} acceptable requests observed).",
                            "Session is not yet marked recovered until evidence threshold is met.",
                        ]

            sess.risk_level = risk
            sess.current_action = action

            evidence_payload = {
                **features.to_dict(),
                "corroborating_signals": list(detection.corroborating_signals),
                "detector_mode": detection.detector_mode,
                "auth_status": auth_status,
                "route_category": route_cat,
                "status_category": status_cat,
            }

            decision_record: dict[str, Any] | None = None
            # 5. ACT
            if action == "temp_rate_limit":
                sess.recovery_status = "restricted"
                decision_id_preview = _new_decision_id()
                restriction = self.enforcement.apply_temporary_limit(
                    session_id=session_id,
                    decision_id=decision_id_preview,
                    reason="; ".join(reasons),
                    duration_s=limit_duration_s,
                    now_ts=now,
                )
                sess.restriction_expires_at = restriction.expires_at
                # Record the actual decision using the exact decision_id stored in EnforcementEngine.
                decision_record = {
                    "decision_id": restriction.decision_id,
                    "session_id": sess.session_id,
                    "timestamp": now,
                    "stage": "act",
                    "event_type": event_type,
                    "risk_level": sess.risk_level,
                    "action": action,
                    "anomaly_score": round(sess.anomaly_score, 4),
                    "detector_mode": sess.detector_mode,
                    "reasons": reasons,
                    "evidence": evidence_payload,
                    "verified_integration": sess.verified_integration,
                    "restriction_duration_s": restriction.duration_s,
                    "restriction_expires_at": restriction.expires_at,
                    "http_status": http_status_approx,
                    "outcome": "temporary_limit_applied",
                }
                self._decisions.appendleft(decision_record)
                sess.last_decision_id = restriction.decision_id
                self.storage.insert_decision(decision_record)
            else:
                # Emit meaningful lifecycle transitions (or first observation).
                if (
                    sess.request_count == 1
                    or action != prev_action
                    or risk != prev_risk
                    or event_type in {"recovery_confirmed", "activity_reassessed"}
                    or (sess.request_count % 5 == 0)
                ):
                    decision_record = self._emit_decision(
                        session=sess,
                        now_ts=now,
                        stage=stage,
                        event_type=event_type,
                        action=action,
                        reasons=reasons,
                        evidence=evidence_payload,
                        http_status=http_status_approx,
                        outcome="allowed_2xx" if status_cat == "2xx" else f"observed_{status_cat}",
                    )

            summary = sess.to_summary_dict(now)
            self.storage.upsert_session(summary)
            return {
                "session": summary,
                "detection": detection.to_dict(),
                "decision": decision_record,
            }

    def revoke_restriction(self, identifier: str, now_ts: float | None = None) -> dict[str, Any] | None:
        now = self.now() if now_ts is None else now_ts
        revoked = self.enforcement.revoke(identifier, now_ts=now)
        if revoked is None:
            return None
        with self._lock:
            sess = self._sessions.get(revoked.session_id)
            if sess is not None:
                sess.current_action = "monitor"
                sess.restriction_expires_at = None
                sess.recovery_status = "expired_reassessing"
                sess.post_expiry_ok_count = 0
                decision = self._emit_decision(
                    session=sess,
                    now_ts=now,
                    stage="recover",
                    event_type="operator_revoked",
                    action="monitor",
                    reasons=[
                        "Temporary restriction manually revoked by authenticated operator.",
                        "Session moved to reassessment mode before returning to normal allow state.",
                    ],
                    evidence={"revoked_decision_id": revoked.decision_id},
                    http_status=None,
                    outcome="revoked_by_operator",
                )
                self.storage.upsert_session(sess.to_summary_dict(now))
                return {"revoked": True, "session_id": revoked.session_id, "decision": decision}
        return {"revoked": True, "session_id": revoked.session_id, "decision": None}

    def get_sessions(self, now_ts: float | None = None) -> list[dict[str, Any]]:
        self.sweep_expired_restrictions(now_ts)
        now = self.now() if now_ts is None else now_ts
        with self._lock:
            items = [s.to_summary_dict(now) for s in self._sessions.values()]
        items.sort(key=lambda s: float(s["last_seen"]), reverse=True)
        return items

    def get_session_detail(self, session_id: str, now_ts: float | None = None) -> dict[str, Any] | None:
        self.sweep_expired_restrictions(now_ts)
        now = self.now() if now_ts is None else now_ts
        with self._lock:
            sess = self._sessions.get(session_id)
            if sess is None:
                return None
            summary = sess.to_summary_dict(now)
            history = [d for d in self._decisions if d["session_id"] == session_id][:50]
            active_restriction = self.enforcement.get_restriction(session_id, now)
            return {
                **summary,
                "active_restriction": (
                    {
                        "decision_id": active_restriction.decision_id,
                        "applied_at": active_restriction.applied_at,
                        "expires_at": active_restriction.expires_at,
                        "duration_s": active_restriction.duration_s,
                        "rejected_count": active_restriction.rejected_count,
                        "reason": active_restriction.reason,
                    }
                    if active_restriction
                    else None
                ),
                "decisions": history,
            }

    def get_actions(self, limit: int = 120) -> list[dict[str, Any]]:
        self.sweep_expired_restrictions()
        with self._lock:
            return list(self._decisions)[:limit]

    def get_metrics(self, now_ts: float | None = None) -> dict[str, Any]:
        self.sweep_expired_restrictions(now_ts)
        now = self.now() if now_ts is None else now_ts
        active_list = self.enforcement.active_restrictions(now)
        with self._lock:
            sessions = list(self._sessions.values())
            suspicious = sum(1 for s in sessions if s.risk_level in {"medium", "high"})
            authorized = sum(1 for s in sessions if s.verified_integration)
            recovered = sum(1 for s in sessions if s.recovery_status == "recovered")
            buckets = list(self._traffic_buckets)
            return {
                "timestamp": now,
                "total_sessions": len(sessions),
                "suspicious_sessions": suspicious,
                "active_restrictions": len(active_list),
                "authorized_integrations": authorized,
                "recovered_sessions": recovered,
                "total_requests": self._total_requests,
                "allowed_requests": self._allowed_requests,
                "limited_requests": self._limited_requests,
                "app_wide_blocked_requests": self.enforcement.app_wide_blocked_count,
                "traffic_series": buckets[-60:],
                "recent_decisions": list(self._decisions)[:12],
                "detector": self.detector.get_status(),
            }

    def expire_old_sessions(self, inactivity_ttl_s: float, max_lifetime_s: float, now_ts: float | None = None) -> dict[str, int]:
        """Remove session-linked records exceeding inactivity TTL or max lifetime."""
        now = self.now() if now_ts is None else now_ts
        expired_ids: list[str] = []
        with self._lock:
            for sid, sess in list(self._sessions.items()):
                inactive_for = now - sess.last_seen
                age = now - sess.created_at
                if inactive_for >= inactivity_ttl_s or age >= max_lifetime_s:
                    expired_ids.append(sid)

            for sid in expired_ids:
                self._sessions.pop(sid, None)
                self.enforcement.remove_session(sid)

            if expired_ids:
                expired_set = set(expired_ids)
                kept = deque(
                    (d for d in self._decisions if d["session_id"] not in expired_set),
                    maxlen=self._decisions.maxlen,
                )
                self._decisions = kept

        db_deleted = self.storage.delete_sessions_by_ids(expired_ids)
        return {
            "expired_sessions": len(expired_ids),
            "deleted_db_sessions": db_deleted.get("sessions", 0),
            "deleted_db_summaries": db_deleted.get("summaries", 0),
            "deleted_db_decisions": db_deleted.get("decisions", 0),
        }

    def reset_demo_state(self) -> None:
        with self._lock:
            self._sessions.clear()
            self._decisions.clear()
            self._traffic_buckets.clear()
            self._total_requests = 0
            self._allowed_requests = 0
            self._limited_requests = 0
        self.enforcement.clear_all()
        self.storage.reset_all()
