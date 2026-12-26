"""Runs bounded simulated traffic through the actual protected FastAPI store endpoints.

All simulated traffic targets the local in-process app via ASGI transport — never
any external website. Overlapping runs are prevented by an asyncio lock.
"""

from __future__ import annotations

import asyncio
import threading
import time
from typing import Any

import httpx

from backend.config import Settings
from backend.privacy import generate_session_id
from backend.store import PRODUCTS
from simulator.scenarios import SCENARIO_SPECS, ScenarioId


class SimulationManager:
    """Executes one bounded scenario at a time and tracks live progress."""

    def __init__(self, app: Any, settings: Settings) -> None:
        self.app = app
        self.settings = settings
        self._lock = threading.RLock()
        self._running = False
        self._task: asyncio.Task[None] | None = None
        self._state: dict[str, Any] = {
            "status": "idle",  # idle | running | completed | error
            "scenario_id": None,
            "scenario_title": None,
            "session_id": None,
            "completed_steps": 0,
            "total_steps": 0,
            "allowed_responses": 0,
            "limited_responses": 0,
            "error_responses": 0,
            "last_http_status": None,
            "last_retry_after": None,
            "phase": "idle",
            "message": "Ready to run a simulation scenario.",
            "started_at": None,
            "finished_at": None,
            "events": [],
        }

    def get_status(self) -> dict[str, Any]:
        with self._lock:
            return {
                **self._state,
                "events": list(self._state["events"]),
                "scenarios": [
                    {
                        "scenario_id": s.scenario_id,
                        "title": s.title,
                        "description": s.description,
                        "expected_outcome": s.expected_outcome,
                        "total_steps": s.total_steps,
                    }
                    for s in SCENARIO_SPECS.values()
                ],
            }

    def is_running(self) -> bool:
        with self._lock:
            return self._running

    async def start_scenario(self, scenario_id: ScenarioId) -> dict[str, Any]:
        spec = SCENARIO_SPECS[scenario_id]
        with self._lock:
            if self._running:
                raise RuntimeError(
                    f"Scenario '{self._state['scenario_title']}' is already running. Please wait for it to finish."
                )
            session_id = generate_session_id()
            self._running = True
            self._state = {
                "status": "running",
                "scenario_id": scenario_id,
                "scenario_title": spec.title,
                "session_id": session_id,
                "completed_steps": 0,
                "total_steps": spec.total_steps,
                "allowed_responses": 0,
                "limited_responses": 0,
                "error_responses": 0,
                "last_http_status": None,
                "last_retry_after": None,
                "phase": "sending_traffic",
                "message": f"Running {spec.title} (simulated traffic)...",
                "started_at": time.time(),
                "finished_at": None,
                "events": [],
            }

        self._task = asyncio.create_task(self._execute(scenario_id, session_id))
        return self.get_status()

    def _record_step(
        self,
        step_label: str,
        status_code: int,
        retry_after: str | None = None,
        phase: str | None = None,
        message: str | None = None,
    ) -> None:
        with self._lock:
            self._state["completed_steps"] += 1
            self._state["last_http_status"] = status_code
            self._state["last_retry_after"] = int(retry_after) if retry_after and retry_after.isdigit() else None
            if status_code == 429:
                self._state["limited_responses"] += 1
            elif 200 <= status_code < 300:
                self._state["allowed_responses"] += 1
            else:
                self._state["error_responses"] += 1
            if phase:
                self._state["phase"] = phase
            if message:
                self._state["message"] = message
            self._state["events"].append(
                {
                    "ts": time.time(),
                    "step": self._state["completed_steps"],
                    "label": step_label,
                    "status_code": status_code,
                    "retry_after": self._state["last_retry_after"],
                }
            )
            self._state["events"] = self._state["events"][-30:]

    def _set_phase(self, phase: str, message: str) -> None:
        with self._lock:
            self._state["phase"] = phase
            self._state["message"] = message

    async def _send_req(
        self,
        client: httpx.AsyncClient,
        path: str,
        session_id: str,
        integration_key: str | None = None,
        short_limit_demo: bool = False,
        label: str = "",
        phase: str | None = None,
        message: str | None = None,
    ) -> httpx.Response:
        headers = {
            "X-Session-ID": session_id,
            "X-PG-Sim-Token": self.app.state.sim_internal_token,
        }
        if integration_key:
            headers["X-Integration-Key"] = integration_key
        if short_limit_demo:
            headers["X-PG-Demo-Short-Limit"] = "1"
        resp = await client.get(path, headers=headers)
        self._record_step(
            step_label=label or path,
            status_code=resp.status_code,
            retry_after=resp.headers.get("retry-after"),
            phase=phase,
            message=message,
        )
        return resp

    async def _execute(self, scenario_id: ScenarioId, session_id: str) -> None:
        product_ids = [p["id"] for p in PRODUCTS]
        transport = httpx.ASGITransport(app=self.app)
        try:
            async with httpx.AsyncClient(transport=transport, base_url="http://local.store") as client:
                if scenario_id == "normal_shopper":
                    routes = [
                        "/store/products",
                        f"/store/products/{product_ids[0]}",
                        f"/store/products/{product_ids[2]}",
                        "/store/products",
                        f"/store/products/{product_ids[4]}",
                        f"/store/products/{product_ids[6]}",
                    ]
                    pauses = [0.95, 1.45, 0.80, 1.60, 1.10]
                    for idx, path in enumerate(routes):
                        await self._send_req(
                            client,
                            path,
                            session_id,
                            label=f"Browse {path}",
                            message=f"Simulated normal shopper request {idx + 1}/{len(routes)}",
                        )
                        if idx < len(routes) - 1:
                            await asyncio.sleep(pauses[idx])

                elif scenario_id == "fast_shopper":
                    routes = [
                        "/store/products",
                        f"/store/products/{product_ids[0]}",
                        "/store/products",
                        f"/store/products/{product_ids[1]}",
                        f"/store/products/{product_ids[2]}",
                        "/store/products",
                        f"/store/products/{product_ids[3]}",
                        f"/store/products/{product_ids[4]}",
                        "/store/products",
                    ]
                    pauses = [0.55, 0.85, 0.60, 0.95, 0.50, 0.78, 0.65, 0.90]
                    for idx, path in enumerate(routes):
                        await self._send_req(
                            client,
                            path,
                            session_id,
                            label=f"Quick view {path}",
                            message=f"Simulated fast shopper request {idx + 1}/{len(routes)}",
                        )
                        if idx < len(routes) - 1:
                            await asyncio.sleep(pauses[idx])

                elif scenario_id == "authorized_bot":
                    for idx in range(7):
                        await self._send_req(
                            client,
                            "/store/inventory",
                            session_id,
                            integration_key=self.settings.integration_key,
                            label=f"Verified inventory sync #{idx + 1}",
                            message=f"Authorized bot polling within quota ({idx + 1}/7)",
                        )
                        if idx < 6:
                            await asyncio.sleep(0.42)

                elif scenario_id == "suspicious_scraper":
                    target = f"/store/products/{product_ids[0]}"
                    for idx in range(26):
                        resp = await self._send_req(
                            client,
                            target,
                            session_id,
                            label=f"Repetitive scrape #{idx + 1}",
                            phase="enforcing" if idx >= 10 else "sending_traffic",
                            message=f"Scraper burst request {idx + 1}/26",
                        )
                        if resp.status_code == 429:
                            self._set_phase(
                                "enforcing",
                                f"Gateway returned HTTP 429 (Retry-After: {resp.headers.get('retry-after', '?')}s)",
                            )
                        await asyncio.sleep(0.05)

                elif scenario_id == "recovery_test":
                    target = f"/store/products/{product_ids[1]}"
                    limited_seen = False
                    # Phase 1: Trigger short 4s temporary restriction
                    for idx in range(18):
                        resp = await self._send_req(
                            client,
                            target,
                            session_id,
                            short_limit_demo=True,
                            label=f"Burst #{idx + 1}",
                            phase="triggering_limit",
                            message=f"Phase 1: Triggering temporary 4s limit ({idx + 1}/18)",
                        )
                        if resp.status_code == 429:
                            limited_seen = True
                            self._set_phase(
                                "limited_429",
                                f"Phase 2: Active restriction enforced (HTTP 429, Retry-After {resp.headers.get('retry-after', '?')}s)",
                            )
                            break
                        await asyncio.sleep(0.05)

                    # Pad a couple explicit 429 verification checks
                    if limited_seen:
                        for j in range(2):
                            await self._send_req(
                                client,
                                target,
                                session_id,
                                short_limit_demo=True,
                                label=f"Verify 429 enforcement #{j + 1}",
                                phase="limited_429",
                                message="Phase 2: Verifying gateway blocks excess requests during restriction",
                            )
                            await asyncio.sleep(0.15)

                    # Phase 3: Wait for temporary restriction expiry
                    self._set_phase(
                        "waiting_expiry",
                        "Phase 3: Waiting 4.5s for temporary restriction to expire...",
                    )
                    await asyncio.sleep(4.5)
                    # Trigger sweep so expiry event is emitted immediately
                    self.app.state.agent.sweep_expired_restrictions()

                    # Phase 4: Reassess with 3 calm acceptable requests
                    calm_routes = [
                        "/store/products",
                        f"/store/products/{product_ids[3]}",
                        f"/store/products/{product_ids[5]}",
                    ]
                    for k, path in enumerate(calm_routes):
                        await self._send_req(
                            client,
                            path,
                            session_id,
                            label=f"Reassess calm request #{k + 1}",
                            phase="reassessing",
                            message=f"Phase 4: Reassessing acceptable post-expiry activity ({k + 1}/3)",
                        )
                        if k < len(calm_routes) - 1:
                            await asyncio.sleep(0.95)

            with self._lock:
                self._state["status"] = "completed"
                self._state["phase"] = "completed"
                self._state["total_steps"] = self._state["completed_steps"]
                self._state["finished_at"] = time.time()
                self._state["message"] = (
                    f"{SCENARIO_SPECS[scenario_id].title} finished — "
                    f"{self._state['allowed_responses']} allowed, {self._state['limited_responses']} limited (HTTP 429)."
                )
        except Exception as exc:
            with self._lock:
                self._state["status"] = "error"
                self._state["phase"] = "error"
                self._state["finished_at"] = time.time()
                self._state["message"] = f"Simulation failed: {type(exc).__name__}"
        finally:
            with self._lock:
                self._running = False
