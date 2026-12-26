"""PrivacyGuard AI FastAPI application, security middleware, and same-origin SPA host."""

from __future__ import annotations

import asyncio
import json
import secrets
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Any, Callable

from fastapi import APIRouter, Depends, FastAPI, HTTPException, Query, Request, Response, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from backend.agent import PrivacyGuardAgent
from backend.auth import (
    LoginRateLimiter,
    OperatorSessionStore,
    authenticate_operator_request,
    create_csrf_token,
    get_trusted_client_fingerprint,
    parse_valid_csrf_token,
    require_operator,
    validate_csrf_and_origin,
    verify_integration_key,
    verify_operator_token,
)
from backend.cleanup import RetentionCleanupService
from backend.config import PROJECT_ROOT, Settings, load_settings
from backend.database import HybridStorage
from backend.detector import AnomalyDetector
from backend.enforcement import EnforcementEngine
from backend.privacy import (
    ALLOWED_DECISION_FIELDS,
    ALLOWED_EVENT_FIELDS,
    ALLOWED_SESSION_SUMMARY_FIELDS,
    EXCLUDED_FIELDS,
    classify_route,
    classify_status,
    get_privacy_logger,
    normalize_session_id,
    run_privacy_self_check,
)
from backend.store import get_inventory_snapshot, get_product, list_products
from simulator.generator import SimulationManager
from simulator.scenarios import ScenarioId

logger = get_privacy_logger("privacyguard.api")

_API_PREFIX_RESERVATIONS = (
    "/api",
    "/health",
    "/auth",
    "/store",
    "/metrics",
    "/sessions",
    "/actions",
    "/evaluation",
    "/privacy",
    "/simulate",
    "/cleanup",
    "/demo",
    "/docs",
    "/redoc",
    "/openapi.json",
)


class LoginRequest(BaseModel):
    token: str = Field(..., min_length=1, max_length=256)


class SimulateRequest(BaseModel):
    scenario_id: ScenarioId


def _build_csp(settings: Settings) -> str:
    connect_sources = ["'self'"] + [
        o for o in settings.cors_origins if o.startswith(("http://", "https://"))
    ]
    directives = [
        "default-src 'self'",
        "script-src 'self'",
        "style-src 'self' 'unsafe-inline'",
        "img-src 'self' data:",
        "font-src 'self'",
        f"connect-src {' '.join(dict.fromkeys(connect_sources))}",
        "object-src 'none'",
        "base-uri 'self'",
        "form-action 'self'",
        "frame-ancestors 'none'",
    ]
    return "; ".join(directives)


def create_app(
    settings_override: Settings | None = None,
    clock: Callable[[], float] | None = None,
    force_fallback_detector: bool = False,
    frontend_dist_dir: Path | None = None,
) -> FastAPI:
    settings = settings_override or load_settings()

    detector = AnomalyDetector(
        model_path=settings.model_path,
        meta_path=settings.model_meta_path,
        force_fallback=force_fallback_detector,
    )
    enforcement = EnforcementEngine(
        max_duration_s=settings.max_rate_limit_duration_seconds,
        default_duration_s=settings.default_rate_limit_duration_seconds,
        authorized_quota_per_window=settings.authorized_integration_quota_per_window,
        window_seconds=settings.feature_window_seconds,
        limited_allowance_per_window=settings.limited_session_allowance_per_window,
        app_wide_rps_cap=settings.app_wide_requests_per_second_cap,
        clock=clock,
    )
    storage = HybridStorage(settings)
    agent = PrivacyGuardAgent(
        settings=settings,
        detector=detector,
        enforcement=enforcement,
        storage=storage,
        clock=clock,
    )
    cleanup_service = RetentionCleanupService(settings=settings, agent=agent, clock=clock)
    login_limiter = LoginRateLimiter(
        max_attempts=settings.login_max_attempts,
        window_seconds=settings.login_window_seconds,
        lockout_seconds=settings.login_lockout_seconds,
        clock=clock,
    )
    operator_sessions = OperatorSessionStore(clock=clock)

    @asynccontextmanager
    async def lifespan(app: FastAPI):
        logger.info(
            "PrivacyGuard AI backend started | env=%s | detector=%s | storage=%s",
            settings.app_env,
            detector.mode,
            storage.name,
        )
        # Never log credentials or dev tokens in production or test modes.
        if settings.app_env == "development":
            token_hint = (
                "auto-generated (stored in .operator_token)"
                if settings.operator_token_generated
                else "loaded from environment/.operator_token"
            )
            logger.info(
                "Operator auth ready (%s). Use the token to sign in to the dashboard.",
                token_hint,
            )
            if settings.operator_token_generated:
                logger.info("DEV OPERATOR TOKEN: %s", settings.operator_token)

        async def _periodic_cleanup() -> None:
            while True:
                await asyncio.sleep(max(15, settings.cleanup_interval_seconds))
                try:
                    cleanup_service.run_cleanup()
                    agent.sweep_expired_restrictions()
                except Exception as exc:  # pragma: no cover
                    logger.error("Periodic cleanup error: %s", type(exc).__name__)

        task = asyncio.create_task(_periodic_cleanup())
        try:
            yield
        finally:
            task.cancel()
            try:
                await task
            except asyncio.CancelledError:
                pass

    app = FastAPI(
        title="PrivacyGuard AI",
        version="1.0.0",
        description="Privacy-first bot detection and explainable response agent for small e-commerce stores.",
        lifespan=lifespan,
        docs_url=None if settings.is_production else "/docs",
        redoc_url=None if settings.is_production else "/redoc",
        openapi_url=None if settings.is_production else "/openapi.json",
    )

    # Store singletons on app.state
    app.state.settings = settings
    app.state.clock = clock
    app.state.detector = detector
    app.state.enforcement = enforcement
    app.state.storage = storage
    app.state.agent = agent
    app.state.cleanup = cleanup_service
    app.state.login_limiter = login_limiter
    app.state.operator_sessions = operator_sessions
    # Internal ephemeral token so only server-side simulator marks is_simulated=True
    app.state.sim_internal_token = secrets.token_urlsafe(24)
    app.state.simulator = SimulationManager(app=app, settings=settings)

    csp_header_value = _build_csp(settings)

    @app.middleware("http")
    async def security_headers_middleware(request: Request, call_next: Any) -> Response:
        response: Response = await call_next(request)
        path = request.url.path
        is_dev_docs = (not settings.is_production) and path in {"/docs", "/redoc"}
        if not is_dev_docs:
            response.headers["Content-Security-Policy"] = csp_header_value
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["Permissions-Policy"] = (
            "camera=(), microphone=(), geolocation=(), payment=(), usb=()"
        )

        # HSTS on HTTPS in production
        proto = (
            request.headers.get("x-forwarded-proto") if settings.trust_proxy_headers else None
        ) or request.url.scheme
        if settings.is_production and proto.split(",")[0].strip().lower() == "https":
            response.headers["Strict-Transport-Security"] = (
                "max-age=31536000; includeSubDomains"
            )

        # Prevent caching of API / operator telemetry / auth responses
        if path.startswith(("/api/", "/auth", "/metrics", "/sessions", "/actions", "/evaluation", "/privacy", "/simulate")):
            response.headers.setdefault("Cache-Control", "no-store")
        return response

    # Restrict CORS strictly to explicitly configured trusted origins (never wildcards).
    if settings.cors_origins:
        app.add_middleware(
            CORSMiddleware,
            allow_origins=settings.cors_origins,
            allow_credentials=True,
            allow_methods=["GET", "POST", "OPTIONS"],
            allow_headers=[
                "Content-Type",
                "Authorization",
                "X-CSRF-Token",
                "X-Session-ID",
                "X-Integration-Key",
            ],
            expose_headers=["Retry-After", "X-PG-Session-ID", "X-PG-Action", "X-PG-Risk"],
        )

    def _current_now() -> float | None:
        return float(clock()) if clock is not None else None

    def _set_operator_cookies(
        response: Response,
        session_token: str,
        csrf_token: str,
    ) -> None:
        response.set_cookie(
            key=settings.operator_cookie_name,
            value=session_token,
            httponly=True,
            samesite=settings.operator_cookie_samesite,
            secure=settings.is_production,
            max_age=settings.operator_session_ttl_seconds,
            path="/",
        )
        response.set_cookie(
            key=settings.csrf_cookie_name,
            value=csrf_token,
            httponly=True,
            samesite=settings.operator_cookie_samesite,
            secure=settings.is_production,
            max_age=settings.operator_session_ttl_seconds,
            path="/",
        )

    def _set_csrf_cookie(response: Response, csrf_token: str) -> None:
        response.set_cookie(
            key=settings.csrf_cookie_name,
            value=csrf_token,
            httponly=True,
            samesite=settings.operator_cookie_samesite,
            secure=settings.is_production,
            max_age=max(settings.operator_session_ttl_seconds, 3600),
            path="/",
        )

    def _guard_and_score_store_request(
        request: Request,
        route_path: str,
        execute_handler: Callable[[], tuple[int, dict[str, Any]]],
        require_integration_auth: bool = False,
    ) -> JSONResponse:
        """Route every store request through privacy filtering, auth, enforcement, and agent."""
        raw_sid = request.headers.get("x-session-id") or request.cookies.get("pg_visitor_sid")
        session_id = normalize_session_id(raw_sid)
        route_category = classify_route(route_path)

        # NEVER trust any client-provided "authorized bot" header/flag!
        integration_key = request.headers.get("x-integration-key")
        auth_status = verify_integration_key(integration_key, settings)

        # Only server-side simulator can mark simulated traffic or use short demo limit
        sim_hdr = request.headers.get("x-pg-sim-token", "")
        is_internal_sim = bool(sim_hdr) and secrets.compare_digest(
            sim_hdr, app.state.sim_internal_token
        )
        duration_override = (
            4 if (is_internal_sim and request.headers.get("x-pg-demo-short-limit") == "1") else None
        )

        # Stage 5/6 preflight enforcement check
        check = agent.evaluate_preflight(
            session_id=session_id,
            route_category=route_category,
            auth_status=auth_status,
            is_simulated=is_internal_sim,
        )
        if not check.allowed:
            headers = {
                "Retry-After": str(check.retry_after_s),
                "X-PG-Session-ID": session_id,
                "X-PG-Action": "temp_rate_limit",
                "X-PG-Risk": "high" if check.reason_code == "temporary_rate_limit_active" else "medium",
            }
            return JSONResponse(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                content={
                    "error": "rate_limited",
                    "reason_code": check.reason_code,
                    "message": "Temporary rate limit active. Please retry after the indicated delay.",
                    "retry_after_seconds": check.retry_after_s,
                    "session_id": session_id,
                },
                headers=headers,
            )

        # Execute actual protected endpoint handler
        if require_integration_auth and auth_status != "verified_integration":
            http_status = status.HTTP_401_UNAUTHORIZED
            payload: dict[str, Any] = {
                "error": "unauthorized",
                "message": "Valid server-verified integration credential required for inventory access.",
                "auth_status": auth_status,
            }
        else:
            http_status, payload = execute_handler()

        # Pass strictly allowlisted metadata through the privacy filter & decision agent.
        agent_result = agent.process_completed_request(
            raw_event={
                "session_id": session_id,
                "timestamp": agent.now(),
                "route_category": route_category,
                "status_category": classify_status(http_status),
                "verified_integration": auth_status == "verified_integration",
                "auth_status": auth_status,
            },
            is_simulated=is_internal_sim,
            duration_override_s=duration_override,
        )
        sess_summary = agent_result["session"]
        resp = JSONResponse(
            status_code=http_status,
            content=payload,
            headers={
                "X-PG-Session-ID": session_id,
                "X-PG-Action": str(sess_summary["current_action"]),
                "X-PG-Risk": str(sess_summary["risk_level"]),
            },
        )
        if not raw_sid:
            resp.set_cookie(
                key="pg_visitor_sid",
                value=session_id,
                httponly=True,
                samesite="lax",
                secure=settings.is_production,
                max_age=settings.session_inactivity_ttl_minutes * 60,
                path="/",
            )
        return resp

    router = APIRouter()

    # -------------------------------------------------------------------------
    # Public Health & Auth Lifecycle Endpoints
    # -------------------------------------------------------------------------

    @router.get("/health")
    def health() -> dict[str, Any]:
        det = detector.get_status()
        st = storage.status()
        return {
            "status": "ok",
            "service": "PrivacyGuard AI",
            "detector_ready": not bool(det["degraded"]),
            "detector_mode": det["mode"],
            "storage_ready": bool(st["connected"]),
        }

    @router.get("/auth/status")
    def auth_status(request: Request, response: Response) -> dict[str, Any]:
        authed, _, sess = authenticate_operator_request(
            request, settings, operator_sessions, touch_session=False
        )
        binding = sess.csrf_binding if sess is not None else "anon"
        now_ts = _current_now()
        existing_csrf = request.cookies.get(settings.csrf_cookie_name)
        if existing_csrf and parse_valid_csrf_token(
            existing_csrf, settings, expected_binding=binding, now_ts=now_ts
        ):
            csrf_token = existing_csrf
        else:
            csrf_token = create_csrf_token(settings, binding=binding, now_ts=now_ts)
            _set_csrf_cookie(response, csrf_token)

        return {
            "authenticated": authed,
            "auth_mode": "operator_token_session",
            "csrf_token": csrf_token,
            "expires_at": sess.expires_at if sess is not None else None,
        }

    @router.post("/auth/login")
    def login(body: LoginRequest, request: Request, response: Response) -> dict[str, Any]:
        now_ts = _current_now()
        # Require valid CSRF + trusted origin on login to prevent Login CSRF.
        _, _, existing_sess = authenticate_operator_request(
            request, settings, operator_sessions, touch_session=False
        )
        cookie_csrf = request.cookies.get(settings.csrf_cookie_name)
        if existing_sess is not None and cookie_csrf and parse_valid_csrf_token(
            cookie_csrf, settings, expected_binding=existing_sess.csrf_binding, now_ts=now_ts
        ):
            expected_binding = existing_sess.csrf_binding
        else:
            expected_binding = "anon"
        validate_csrf_and_origin(request, settings, expected_binding=expected_binding, now_ts=now_ts)

        client_fp = get_trusted_client_fingerprint(request, settings)
        throttle = login_limiter.check(client_fp)
        if not throttle.allowed:
            raise HTTPException(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                detail=f"Too many failed authentication attempts. Retry after {throttle.retry_after_s}s.",
                headers={"Retry-After": str(throttle.retry_after_s)},
            )

        if not verify_operator_token(body.token.strip(), settings):
            after_fail = login_limiter.record_failure(client_fp)
            if not after_fail.allowed:
                raise HTTPException(
                    status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                    detail=f"Too many failed authentication attempts. Retry after {after_fail.retry_after_s}s.",
                    headers={"Retry-After": str(after_fail.retry_after_s)},
                )
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid operator token.",
            )

        login_limiter.record_success(client_fp)
        if existing_sess is not None:
            operator_sessions.revoke_jti(existing_sess.jti)

        signed_session, _, csrf_binding = operator_sessions.create_session(settings)
        csrf_token = create_csrf_token(settings, binding=csrf_binding, now_ts=now_ts)
        _set_operator_cookies(response, signed_session, csrf_token)
        return {
            "authenticated": True,
            "expires_in_seconds": settings.operator_session_ttl_seconds,
            "idle_timeout_seconds": settings.operator_session_idle_seconds,
            "csrf_token": csrf_token,
        }

    @router.post("/auth/logout")
    def logout(request: Request, response: Response) -> dict[str, Any]:
        now_ts = _current_now()
        _, _, sess = authenticate_operator_request(
            request, settings, operator_sessions, touch_session=False
        )
        expected_binding = sess.csrf_binding if sess is not None else "anon"
        validate_csrf_and_origin(request, settings, expected_binding=expected_binding, now_ts=now_ts)

        if sess is not None:
            operator_sessions.revoke_jti(sess.jti)

        response.delete_cookie(
            key=settings.operator_cookie_name,
            path="/",
            httponly=True,
            secure=settings.is_production,
            samesite=settings.operator_cookie_samesite,
        )
        fresh_csrf = create_csrf_token(settings, binding="anon", now_ts=now_ts)
        _set_csrf_cookie(response, fresh_csrf)
        return {"authenticated": False, "csrf_token": fresh_csrf}

    # -------------------------------------------------------------------------
    # Protected Demo Online Store Endpoints (Public storefront + bot protection)
    # -------------------------------------------------------------------------

    @router.get("/store/products")
    def store_list_products(
        request: Request, category: str | None = Query(default=None, max_length=64)
    ) -> JSONResponse:
        def _run() -> tuple[int, dict[str, Any]]:
            items = list_products(category=category)
            return 200, {"products": items, "count": len(items)}

        return _guard_and_score_store_request(request, "/store/products", _run)

    @router.get("/store/products/{product_id}")
    def store_get_product(request: Request, product_id: str) -> JSONResponse:
        def _run() -> tuple[int, dict[str, Any]]:
            item = get_product(product_id)
            if item is None:
                return 404, {"error": "not_found", "message": "Product not found."}
            return 200, {"product": item}

        return _guard_and_score_store_request(request, f"/store/products/{product_id}", _run)

    @router.get("/store/inventory")
    def store_get_inventory(request: Request) -> JSONResponse:
        def _run() -> tuple[int, dict[str, Any]]:
            items = get_inventory_snapshot()
            return 200, {
                "inventory": items,
                "count": len(items),
                "quota_per_window": settings.authorized_integration_quota_per_window,
            }

        return _guard_and_score_store_request(
            request,
            "/store/inventory",
            _run,
            require_integration_auth=True,
        )

    # -------------------------------------------------------------------------
    # Operator-Protected Dashboard Telemetry Endpoints
    # -------------------------------------------------------------------------

    @router.get("/metrics", dependencies=[Depends(require_operator)])
    def get_metrics() -> dict[str, Any]:
        data = agent.get_metrics()
        data["storage"] = storage.status()
        data["simulation"] = app.state.simulator.get_status()
        return data

    @router.get("/sessions", dependencies=[Depends(require_operator)])
    def list_sessions(
        risk: str | None = Query(default=None),
        action: str | None = Query(default=None),
        search: str | None = Query(default=None, max_length=64),
    ) -> dict[str, Any]:
        items = agent.get_sessions()
        if risk and risk != "all":
            items = [s for s in items if s["risk_level"] == risk]
        if action and action != "all":
            items = [s for s in items if s["current_action"] == action]
        if search:
            q = search.strip().lower()
            items = [s for s in items if q in s["session_id"].lower()]
        return {"sessions": items, "count": len(items)}

    @router.get("/sessions/{session_id}", dependencies=[Depends(require_operator)])
    def get_session(session_id: str) -> dict[str, Any]:
        detail = agent.get_session_detail(session_id)
        if detail is None:
            raise HTTPException(status_code=404, detail="Session not found or expired.")
        return detail

    @router.get("/actions", dependencies=[Depends(require_operator)])
    def get_actions(limit: int = Query(default=120, ge=1, le=500)) -> dict[str, Any]:
        items = agent.get_actions(limit=limit)
        return {"actions": items, "count": len(items)}

    @router.get("/evaluation", dependencies=[Depends(require_operator)])
    def get_evaluation() -> dict[str, Any]:
        if not settings.evaluation_path.exists():
            raise HTTPException(
                status_code=404,
                detail="Evaluation artifact not generated yet. Run `python -m ml.evaluate`.",
            )
        return json.loads(settings.evaluation_path.read_text(encoding="utf-8"))

    @router.get("/privacy/status", dependencies=[Depends(require_operator)])
    def get_privacy_status() -> dict[str, Any]:
        self_check = run_privacy_self_check()
        return {
            "collected_event_fields": sorted(ALLOWED_EVENT_FIELDS),
            "collected_summary_fields": sorted(ALLOWED_SESSION_SUMMARY_FIELDS),
            "collected_decision_fields": sorted(ALLOWED_DECISION_FIELDS),
            "excluded_fields": list(EXCLUDED_FIELDS),
            "retention": cleanup_service.get_status(),
            "verification": self_check,
            "storage": storage.status(),
            "notes": [
                "Pseudonymous session IDs are random and short-lived, but can still be sensitive if correlated with external systems.",
                "Application access logging is disabled/sanitized to avoid writing IPs, query parameters, bodies, or credentials.",
                "Cloud database logs and automated backups may retain snapshots under separate provider retention policies.",
                "Local single-instance enforcement is used for this MVP; distributed deployments require shared gateway state.",
            ],
        }

    @router.get("/simulate/status", dependencies=[Depends(require_operator)])
    def get_simulation_status() -> dict[str, Any]:
        return app.state.simulator.get_status()

    # -------------------------------------------------------------------------
    # Operator-Protected State-Changing Endpoints (Auth + CSRF)
    # -------------------------------------------------------------------------

    @router.post("/simulate", dependencies=[Depends(require_operator)])
    async def run_simulation(body: SimulateRequest) -> dict[str, Any]:
        try:
            return await app.state.simulator.start_scenario(body.scenario_id)
        except RuntimeError as exc:
            raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc))

    @router.post("/cleanup", dependencies=[Depends(require_operator)])
    def trigger_cleanup() -> dict[str, Any]:
        return cleanup_service.run_cleanup()

    @router.post("/actions/{action_id}/revoke", dependencies=[Depends(require_operator)])
    def revoke_action(action_id: str) -> dict[str, Any]:
        result = agent.revoke_restriction(action_id)
        if result is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="No active restriction found for that decision or session ID.",
            )
        return result

    @router.post("/demo/reset", dependencies=[Depends(require_operator)])
    def demo_reset() -> dict[str, Any]:
        if app.state.simulator.is_running():
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Cannot reset while a simulation scenario is actively running.",
            )
        agent.reset_demo_state()
        return {"reset": True, "message": "Demo telemetry and local enforcement state cleared."}

    # Expose routes at root (direct/tests) and under /api (Vite dev proxy & same-origin SPA).
    app.include_router(router)
    app.include_router(router, prefix="/api", include_in_schema=False)

    # -------------------------------------------------------------------------
    # Same-origin built React SPA serving (when frontend/dist exists)
    # -------------------------------------------------------------------------
    dist_dir = (
        frontend_dist_dir
        if frontend_dist_dir is not None
        else (PROJECT_ROOT / "frontend" / "dist")
    )
    index_html = dist_dir / "index.html"
    assets_dir = dist_dir / "assets"

    if index_html.exists():
        if assets_dir.exists():
            app.mount("/assets", StaticFiles(directory=str(assets_dir)), name="frontend-assets")

        @app.get("/", include_in_schema=False)
        def serve_spa_root() -> FileResponse:
            return FileResponse(index_html, headers={"Cache-Control": "no-cache"})

        @app.get("/{full_path:path}", include_in_schema=False)
        def serve_spa_fallback(full_path: str) -> FileResponse:
            normalized = "/" + full_path.lstrip("/")
            if any(
                normalized == p or normalized.startswith(p + "/")
                for p in _API_PREFIX_RESERVATIONS
            ):
                raise HTTPException(status_code=404, detail="Not found.")

            candidate = (dist_dir / full_path.lstrip("/")).resolve()
            try:
                candidate.relative_to(dist_dir.resolve())
            except ValueError:
                raise HTTPException(status_code=404, detail="Not found.")

            if candidate.is_file():
                return FileResponse(candidate)
            return FileResponse(index_html, headers={"Cache-Control": "no-cache"})

    return app


app = create_app()
