"""Centralized configuration for PrivacyGuard AI.

All secrets are loaded from environment variables.
In local development mode, missing secrets are generated and stored only in
gitignored local files.
In production mode (APP_ENV=production), strong, distinct, explicitly
configured server-side secrets are strictly required and local secret files
are never read or written.
"""

from __future__ import annotations

import os
import secrets
from dataclasses import dataclass, field
from pathlib import Path
from typing import Literal

from dotenv import load_dotenv

PROJECT_ROOT = Path(__file__).resolve().parent.parent
load_dotenv(PROJECT_ROOT / ".env")

_MIN_PRODUCTION_SECRET_LENGTH = 24
_WEAK_SECRET_PREFIXES = (
    "changeme",
    "replace",
    "example",
    "placeholder",
    "secret",
    "password",
    "test-",
    "dev-",
    "your-",
    "dummy",
    "12345",
)


def _load_or_generate_dev_secret(env_var: str, filename: str, app_env: str) -> tuple[str, bool]:
    """Return (secret, was_generated). Requires explicit env var in production."""
    value = os.getenv(env_var, "").strip()
    if value:
        return value, False
    if app_env.lower() == "production":
        raise RuntimeError(
            f"Missing required environment variable {env_var} in production mode."
        )
    secret_path = PROJECT_ROOT / filename
    if secret_path.exists():
        stored = secret_path.read_text(encoding="utf-8").strip()
        if stored:
            return stored, False
    generated = secrets.token_urlsafe(32)
    secret_path.write_text(generated, encoding="utf-8")
    try:
        os.chmod(secret_path, 0o600)
    except OSError:
        # Windows may not support POSIX chmod bits identically.
        pass
    return generated, True


def _parse_csv(raw: str, default: list[str]) -> list[str]:
    if not raw.strip():
        return list(default)
    return [item.strip() for item in raw.split(",") if item.strip()]


def _parse_bool(raw: str, default: bool = False) -> bool:
    val = raw.strip().lower()
    if not val:
        return default
    return val in {"1", "true", "yes", "on"}


def _validate_production_secret(name: str, value: str) -> None:
    lowered = value.lower()
    if len(value) < _MIN_PRODUCTION_SECRET_LENGTH:
        raise RuntimeError(
            f"Production secret {name} is too short (minimum {_MIN_PRODUCTION_SECRET_LENGTH} characters)."
        )
    if any(lowered.startswith(prefix) for prefix in _WEAK_SECRET_PREFIXES):
        raise RuntimeError(
            f"Production secret {name} uses a weak or placeholder value. Generate a high-entropy secret."
        )
    if len(set(value)) < 10:
        raise RuntimeError(
            f"Production secret {name} has insufficient character diversity."
        )


def _default_cors_origins() -> list[str]:
    env = os.getenv("APP_ENV", "development").strip().lower()
    if env == "production":
        return []
    return ["http://localhost:5173", "http://127.0.0.1:5173"]


@dataclass
class Settings:
    app_env: str = field(default_factory=lambda: os.getenv("APP_ENV", "development").strip())
    backend_host: str = field(default_factory=lambda: os.getenv("BACKEND_HOST", "127.0.0.1"))
    backend_port: int = field(
        default_factory=lambda: int(os.getenv("PORT") or os.getenv("BACKEND_PORT", "8000"))
    )
    cors_origins: list[str] = field(
        default_factory=lambda: _parse_csv(
            os.getenv("CORS_ORIGINS", ""),
            _default_cors_origins(),
        )
    )
    public_origin: str = field(default_factory=lambda: os.getenv("PUBLIC_ORIGIN", "").strip().rstrip("/"))
    allowed_hosts: list[str] = field(
        default_factory=lambda: _parse_csv(os.getenv("ALLOWED_HOSTS", ""), [])
    )
    trust_proxy_headers: bool = field(
        default_factory=lambda: _parse_bool(os.getenv("TRUST_PROXY_HEADERS", ""), False)
    )
    trusted_proxy_count: int = field(
        default_factory=lambda: max(1, int(os.getenv("TRUSTED_PROXY_COUNT", "1")))
    )

    operator_token: str = ""
    operator_token_generated: bool = False
    session_secret: str = ""
    integration_key: str = ""

    # Storage
    sqlite_db_path: Path = field(
        default_factory=lambda: PROJECT_ROOT / os.getenv("SQLITE_DB_PATH", "data/privacyguard.db")
    )
    supabase_url: str = field(default_factory=lambda: os.getenv("SUPABASE_URL", "").strip())
    supabase_service_role_key: str = field(
        default_factory=lambda: os.getenv("SUPABASE_SERVICE_ROLE_KEY", "").strip()
    )

    # Privacy & retention
    session_inactivity_ttl_minutes: int = field(
        default_factory=lambda: int(os.getenv("SESSION_INACTIVITY_TTL_MINUTES", "15"))
    )
    session_max_lifetime_minutes: int = field(
        default_factory=lambda: int(os.getenv("SESSION_MAX_LIFETIME_MINUTES", "60"))
    )
    cleanup_interval_seconds: int = field(
        default_factory=lambda: int(os.getenv("CLEANUP_INTERVAL_SECONDS", "60"))
    )

    # Feature window
    feature_window_seconds: int = field(
        default_factory=lambda: int(os.getenv("FEATURE_WINDOW_SECONDS", "60"))
    )

    # Enforcement policy
    default_rate_limit_duration_seconds: int = field(
        default_factory=lambda: int(os.getenv("DEFAULT_RATE_LIMIT_DURATION_SECONDS", "20"))
    )
    max_rate_limit_duration_seconds: int = field(
        default_factory=lambda: int(os.getenv("MAX_RATE_LIMIT_DURATION_SECONDS", "120"))
    )
    recovery_observations_required: int = field(
        default_factory=lambda: int(os.getenv("RECOVERY_OBSERVATIONS_REQUIRED", "3"))
    )
    authorized_integration_quota_per_window: int = field(
        default_factory=lambda: int(os.getenv("AUTHORIZED_INTEGRATION_QUOTA_PER_WINDOW", "20"))
    )
    app_wide_requests_per_second_cap: int = field(
        default_factory=lambda: int(os.getenv("APP_WIDE_REQUESTS_PER_SECOND_CAP", "40"))
    )
    limited_session_allowance_per_window: int = 2
    max_events_per_session_in_memory: int = 120

    # Artifacts
    model_path: Path = field(
        default_factory=lambda: PROJECT_ROOT / os.getenv("MODEL_PATH", "ml/artifacts/model.joblib")
    )
    model_meta_path: Path = field(
        default_factory=lambda: PROJECT_ROOT / os.getenv("MODEL_META_PATH", "ml/artifacts/model_meta.json")
    )
    evaluation_path: Path = field(
        default_factory=lambda: PROJECT_ROOT / os.getenv("EVALUATION_PATH", "ml/artifacts/evaluation.json")
    )

    # Operator cookie, session & login throttling
    operator_cookie_name: str = "pg_operator_session"
    csrf_cookie_name: str = "pg_csrf"
    operator_session_ttl_seconds: int = field(
        default_factory=lambda: int(os.getenv("OPERATOR_SESSION_TTL_SECONDS", "3600"))
    )
    operator_session_idle_seconds: int = field(
        default_factory=lambda: int(os.getenv("OPERATOR_SESSION_IDLE_SECONDS", "1800"))
    )
    operator_cookie_samesite: Literal["lax", "strict", "none"] = field(
        default_factory=lambda: (
            os.getenv("OPERATOR_COOKIE_SAMESITE", "strict").strip().lower()  # type: ignore[return-value]
        )
    )
    login_max_attempts: int = field(
        default_factory=lambda: int(os.getenv("LOGIN_MAX_ATTEMPTS", "5"))
    )
    login_window_seconds: int = field(
        default_factory=lambda: int(os.getenv("LOGIN_WINDOW_SECONDS", "300"))
    )
    login_lockout_seconds: int = field(
        default_factory=lambda: int(os.getenv("LOGIN_LOCKOUT_SECONDS", "60"))
    )

    def __post_init__(self) -> None:
        normalized_env = self.app_env.lower()
        if normalized_env not in {"development", "test", "production"}:
            raise RuntimeError(
                f"Invalid APP_ENV '{self.app_env}'. Must be development, test, or production."
            )
        self.app_env = normalized_env

        if self.operator_cookie_samesite not in {"lax", "strict", "none"}:
            raise RuntimeError(
                f"Invalid OPERATOR_COOKIE_SAMESITE '{self.operator_cookie_samesite}'."
            )
        if self.operator_cookie_samesite == "none" and not self.is_production:
            raise RuntimeError("SameSite=None requires Secure cookies in production mode.")

        # Validate CORS origins: never allow wildcards (especially with credentials).
        cleaned_origins: list[str] = []
        for origin in self.cors_origins:
            normalized = origin.strip().rstrip("/")
            if not normalized:
                continue
            if "*" in normalized or normalized.lower() == "null":
                raise RuntimeError(
                    "Wildcard or null origins are forbidden in CORS_ORIGINS."
                )
            if not (normalized.startswith("http://") or normalized.startswith("https://")):
                raise RuntimeError(
                    f"CORS origin '{origin}' must start with http:// or https://."
                )
            if self.is_production and normalized.startswith("http://") and not (
                normalized.startswith("http://localhost")
                or normalized.startswith("http://127.0.0.1")
            ):
                raise RuntimeError(
                    f"Production CORS origin '{origin}' must use https://."
                )
            cleaned_origins.append(normalized)
        self.cors_origins = cleaned_origins

        if not self.operator_token:
            self.operator_token, self.operator_token_generated = _load_or_generate_dev_secret(
                "PRIVACYGUARD_OPERATOR_TOKEN", ".operator_token", self.app_env
            )
        if not self.session_secret:
            self.session_secret, _ = _load_or_generate_dev_secret(
                "PRIVACYGUARD_SESSION_SECRET", ".session_secret", self.app_env
            )
        if not self.integration_key:
            self.integration_key, _ = _load_or_generate_dev_secret(
                "PRIVACYGUARD_INTEGRATION_KEY", ".integration_key", self.app_env
            )

        if self.is_production:
            _validate_production_secret("PRIVACYGUARD_OPERATOR_TOKEN", self.operator_token)
            _validate_production_secret("PRIVACYGUARD_SESSION_SECRET", self.session_secret)
            _validate_production_secret("PRIVACYGUARD_INTEGRATION_KEY", self.integration_key)
            if len({self.operator_token, self.session_secret, self.integration_key}) != 3:
                raise RuntimeError(
                    "Production secrets PRIVACYGUARD_OPERATOR_TOKEN, PRIVACYGUARD_SESSION_SECRET, "
                    "and PRIVACYGUARD_INTEGRATION_KEY must all be independently generated and distinct."
                )

    @property
    def supabase_enabled(self) -> bool:
        return bool(self.supabase_url and self.supabase_service_role_key)

    @property
    def is_production(self) -> bool:
        return self.app_env == "production"

    @property
    def trusted_origins(self) -> set[str]:
        origins = set(self.cors_origins)
        if self.public_origin:
            origins.add(self.public_origin.rstrip("/"))
        return origins


def load_settings() -> Settings:
    return Settings()
