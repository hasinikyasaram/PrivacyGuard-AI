"""Record isolated synthetic scenarios for the public, read-only Judge Demo.

Run from the project root with: python scripts/generate_judge_demo.py
The recording uses a temporary SQLite database and independent random secrets.
No deployed database, operator session, or external website is accessed.
"""
from __future__ import annotations

import asyncio
import json
import os
import secrets
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))


async def record(directory: str) -> None:
    # Set these before importing backend.main, which constructs its default app.
    os.environ.update({
        "APP_ENV": "test",
        "SQLITE_DB_PATH": str(Path(directory) / "default.db"),
        "SUPABASE_URL": "",
        "SUPABASE_SERVICE_ROLE_KEY": "",
        "PRIVACYGUARD_OPERATOR_TOKEN": secrets.token_urlsafe(32),
        "PRIVACYGUARD_SESSION_SECRET": secrets.token_urlsafe(32),
        "PRIVACYGUARD_INTEGRATION_KEY": secrets.token_urlsafe(32),
    })
    from backend.config import Settings
    from backend.main import create_app
    from backend.privacy import ALLOWED_EVENT_FIELDS, EXCLUDED_FIELDS, run_privacy_self_check

    scenarios = ["normal_shopper", "fast_shopper", "authorized_bot", "suspicious_scraper", "recovery_test"]
    snapshots = []
    for scenario in scenarios:
        settings = Settings(
            app_env="test",
            operator_token=secrets.token_urlsafe(32),
            session_secret=secrets.token_urlsafe(32),
            integration_key=secrets.token_urlsafe(32),
            sqlite_db_path=Path(directory) / (scenario + ".db"),
            supabase_url="",
            supabase_service_role_key="",
        )
        app = create_app(settings_override=settings)
        sim = app.state.simulator
        await sim.start_scenario(scenario)
        await sim._task
        result = sim.get_status()
        if result["status"] != "completed":
            raise RuntimeError("Recording failed for " + scenario)
        agent = app.state.agent
        metrics = agent.get_metrics()
        summaries = agent.get_sessions()
        session = agent.get_session_detail(result["session_id"]) or {}
        # Explicit field selection prevents credentials, paths and storage details
        # from entering the public artifact.
        session_fields = [
            "session_id", "request_count", "allowed_count", "limited_count",
            "risk_level", "current_action", "anomaly_score", "score_explanation",
            "corroborating_signals", "verified_integration", "recovery_status",
            "post_expiry_ok_count", "requests_per_window", "mean_interval_s",
            "std_interval_s", "repeated_route_ratio", "burst_count", "error_rate",
        ]
        decision_fields = ["stage", "event_type", "risk_level", "action", "anomaly_score", "reasons", "http_status", "outcome"]
        snapshots.append({
            "id": scenario,
            "title": result["scenario_title"],
            "message": result["message"],
            "events": [{k: e.get(k) for k in ["step", "label", "status_code", "retry_after"]} for e in result["events"]],
            "metrics": {k: metrics[k] for k in [
                "total_sessions", "suspicious_sessions", "active_restrictions", "authorized_integrations",
                "recovered_sessions", "total_requests", "allowed_requests", "limited_requests",
            ]},
            "detector_mode": metrics["detector"]["mode"],
            "session": {k: session.get(k) for k in session_fields},
            "decisions": [{k: d.get(k) for k in decision_fields} for d in agent.get_actions(40)],
            "session_count": len(summaries),
        })
    evaluation = json.loads((ROOT / "ml/artifacts/evaluation.json").read_text())
    approaches = [{
        "label": a["label"],
        "precision": a["metrics"]["precision"],
        "recall": a["metrics"]["recall"],
        "false_positive_rate": a["metrics"]["false_positive_rate"],
        "f1": a["metrics"]["f1"],
    } for a in evaluation["approaches"].values()]
    data = {
        "scenarios": snapshots,
        "privacy": {
            "allowed": sorted(ALLOWED_EVENT_FIELDS),
            "excluded": list(EXCLUDED_FIELDS),
            "passed": run_privacy_self_check()["passed"],
        },
        "evaluation": {"test_sessions": evaluation["dataset"]["total_test_sessions"], "approaches": approaches},
    }
    output = ROOT / "frontend/src/data/judge-snapshots.ts"
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text("// Generated from isolated synthetic scenarios. No live operator data.\nexport const judgeData = " +
                      json.dumps(data, indent=2) + " as const\n", encoding="utf-8")


if __name__ == "__main__":
    with tempfile.TemporaryDirectory(prefix="privacyguard-judge-") as temp:
        asyncio.run(record(temp))
    print("Generated frontend/src/data/judge-snapshots.ts")
