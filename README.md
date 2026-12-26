# PrivacyGuard AI

**Privacy-first detection. Explainable decisions. Adaptive protection.**

PrivacyGuard AI is a privacy-conscious bot detection and response agent built for small e-commerce websites and web applications. It protects storefront endpoints using minimal, allowlisted behavioral signals, an Isolation Forest anomaly detector with corroborating policy rules, temporary rate limits (`HTTP 429` + `Retry-After`), and evidence-based recovery reassessment — with **no paid AI APIs** and **SQLite default local storage** (optional Supabase PostgreSQL adapter).

---

## Live demo

Public URL: **Pending first deployment on Render.** After deployment, replace this line with your service URL, for example the HTTPS URL shown in the Render dashboard.

[Open Render](https://dashboard.render.com/) · [Render deployment guide](https://render.com/docs/your-first-deploy)

## Deploy a public demo

This repository includes a Dockerfile and a Render Blueprint (`render.yaml`). The Docker image builds the React UI and serves it with the FastAPI backend on one HTTPS origin.

1. Upload the source files to a GitHub repository. Keep secrets and local data out of the repository. The repository can be private if you grant Render access.
2. Sign in to [Render](https://dashboard.render.com/), select **New → Blueprint**, and connect the repository. Review the free plan and create the Blueprint.
3. Render generates three separate server-side secrets from `render.yaml`. Wait for the build and open the service's HTTPS URL.
4. In the Render service's **Environment** settings, reveal `PRIVACYGUARD_OPERATOR_TOKEN` for your own operator sign-in. Keep it private. Regular visitors can browse the Demo Store without it.
5. Test the public URL, sign in, run a scenario, open Investigations and export findings. Check `/health` if the service fails to start.
6. Copy the actual HTTPS service URL into the **Live demo** section above and commit the README update.

The free service can sleep after inactivity and its local SQLite data can reset on restart or redeploy. Free hosting is suitable for a hackathon preview. Keep the local demo available as a backup. The application uses a single shared operator credential and single-instance enforcement; a multi-tenant production deployment requires further access and state management.

If deploying manually, create a **Docker Web Service** using the root Dockerfile. Set `APP_ENV=production`, `TRUST_PROXY_HEADERS=true` when behind Render's trusted HTTPS proxy, and set independent strong values for `PRIVACYGUARD_OPERATOR_TOKEN`, `PRIVACYGUARD_SESSION_SECRET`, and `PRIVACYGUARD_INTEGRATION_KEY` in the service environment. Optionally set `PUBLIC_ORIGIN` to the exact HTTPS service URL and `ALLOWED_HOSTS` to its hostname. Never put secrets in source files or `VITE_*` variables.

## Repository upload checklist

**Include** the `backend/`, `frontend/src/`, `ml/`, `simulator/`, `migrations/`, `scripts/`, and `tests/` source files, plus `README.md`, `DEMO_GUIDE.md`, `Dockerfile`, `render.yaml`, `requirements.txt`, `pyproject.toml`, `.gitignore`, `.dockerignore`, and `.env.example`. Include the frontend package and lock files, TypeScript/Vite configuration, and `index.html`. The project-generated `ml/artifacts/` model and JSON files support local startup; Docker retrains the model for its runtime.

**Keep private or regenerate** `.env`, `.operator_token`, `.session_secret`, `.integration_key`, credentials and private keys, `data/`, database files and journals, `.venv/`, `node_modules/`, `frontend/dist/`, `*.tsbuildinfo`, Python caches, and logs. The ignore files exclude these from normal Git and Docker uploads. Check the staged file list before pushing.

## Problem Statement

Small online stores face automated scraping and credential probing that degrades availability and exposes pricing/catalog data. Traditional defenses often rely on invasive tracking, browser fingerprinting, raw IP logging, or permanent bans that frustrate fast legitimate shoppers and break authorized partner integrations.

## Target Users

- Independent e-commerce storefronts and small gear/retail shops
- Lightweight web applications needing transparent protection without heavy WAF lock-in
- Engineering teams prioritizing data minimization and explainable automated actions

## Core Features

1. **Protected Demo Online Store (`Northwind Goods`)**: Realistic catalog (`/store/products`), product detail (`/store/products/{id}`), and server-authenticated inventory endpoint (`/store/inventory`). Every request traverses the PrivacyGuard AI gateway.
2. **Interactive Traffic Simulator (5 bounded scenarios)**: Normal shopper, Fast shopper, Authorized inventory bot (uses real server-verified demo credential), Suspicious scraper, and Recovery test (4s limit → HTTP 429 → expiry → calm reassessment). Never generates external traffic.
3. **Strict Privacy Allowlist Filter**: Drops raw IPs, names, emails, passwords, request bodies, authorization tokens, cookies, device fingerprints, full URLs with query strings, and arbitrary headers before analysis or storage. Access logging is disabled/sanitized.
4. **Causal Rolling-Window Feature Extraction**: Extracts 6 features (`requests_per_window`, `mean_interval_s`, `std_interval_s`, `repeated_route_ratio`, `burst_count`, `error_rate`) safely for cold-start sessions with zero future leakage. Shared identically between training and inference.
5. **Isolation Forest Detector + Rules-Only Fallback**: Trained deterministically on legitimate synthetic traffic with validation-selected thresholds. Scores are explicitly **not** labeled as bot probabilities. If the model artifact is unavailable, the backend transparently enters degraded `rules_only_fallback` mode.
6. **Bounded 7-Stage Decision Agent**: Observe → Analyze → Investigate → Decide → Act → Verify → Recover. Never permanently blocks; never restricts on anomaly score alone; enforces quotas on verified integrations too; requires subsequent acceptable traffic before confirming recovery.
7. **Cybersecurity Dashboard (6 screens + Demo Store)**: Responsive light/dark React/TypeScript/Tailwind UI with real backend polling, Recharts visualizations, filterable session table, signature **Investigations** side panel with operator **Revoke Restriction**, chronological **Agent Activity**, **Privacy Center**, and **Evaluation**.

---

## Architecture

```mermaid
flowchart LR
    U["Shopper / Simulator / Partner Bot"] --> GW["PrivacyGuard Gateway (FastAPI)"]
    GW --> AUTH["Server-Side Auth (Integration Key / Operator Token)"]
    GW --> ENF["Local Enforcement Engine (429 + Retry-After + Quotas)"]
    GW --> PF["Strict Privacy Allowlist Filter"]
    PF --> FE["Causal Rolling-Window Feature Extractor"]
    FE --> DET["Isolation Forest Detector (or Rules Fallback)"]
    DET --> AG["7-Stage Decision Agent"]
    AG --> ENF
    AG --> DB[("Storage Abstraction: SQLite / Optional Supabase")]
    AG --> UI["React + TypeScript Dashboard (Vite + Recharts)"]
```

## Agent Workflow

```mermaid
flowchart LR
    O["1. Observe"] --> A["2. Analyze"]
    A --> I["3. Investigate"]
    I --> D["4. Decide"]
    D --> AC["5. Act"]
    AC --> V["6. Verify"]
    V --> R["7. Recover"]
    R -. "Reassess after expiry" .-> O
```

- **Allowed Actions**: `allow`, `monitor`, `temp_rate_limit` (never permanent block)
- **Recovery Rule**: Restriction expiry alone transitions a session to `expired_reassessing`. It transitions to `recovered` only after 3 subsequent acceptable (`2xx`) requests.

---

## Technology Stack

| Layer | Technologies |
| --- | --- |
| Frontend | React 19, TypeScript, Vite, Tailwind CSS v4, Lucide React, Recharts |
| Backend | Python, FastAPI, Pydantic, Uvicorn |
| ML | Scikit-learn (`IsolationForest`, `StandardScaler`), NumPy, Joblib |
| Database | SQLite (default local), optional Supabase PostgreSQL REST adapter with RLS |
| Testing | Pytest, FastAPI TestClient, FakeClock deterministic tests, TypeScript + Vite build |

---

## Quick Start (macOS, Linux, Windows)

No Supabase account or paid API key is required.

### 1. Create Python virtual environment & install dependencies

**macOS / Linux:**
```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

**Windows (PowerShell):**
```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

### 2. Install frontend dependencies
```bash
npm --prefix frontend install
```

### 3. Optional: Configure environment variables
Copy `.env.example` to `.env` if you want custom tokens, CORS origins, retention settings, or Supabase credentials:

**macOS / Linux:**
```bash
cp .env.example .env
```

**Windows (PowerShell):**
```powershell
Copy-Item .env.example .env
```

If `PRIVACYGUARD_OPERATOR_TOKEN` is left blank in local development mode, the backend securely generates one on startup, saves it to the gitignored `.operator_token` file, and logs it in the terminal (`DEV OPERATOR TOKEN`).

### 4. Train the model & run evaluation (artifacts are already pre-generated)
```bash
python -m ml.train
python -m ml.evaluate
```

### 5. Start the application

**One-command launcher (recommended, cross-platform):**
```bash
python scripts/dev.py
```

**Or run separately in two terminals:**
```bash
# Terminal 1 — Backend (sanitized logging: --no-access-log)
uvicorn backend.main:app --host 127.0.0.1 --port 8000 --no-access-log

# Terminal 2 — Frontend
npm --prefix frontend run dev
```

Open **http://localhost:5173** in your browser. Click **Operator Sign In** and paste the token from the backend startup log (or `.operator_token`).

---

## Testing & Production Build

```bash
# Run all automated backend & integration tests
python -m pytest -v

# Typecheck and build the React production bundle
npm --prefix frontend run build
```

---

## API Endpoints

| Method | Path | Auth | Purpose |
| --- | --- | --- | --- |
| `GET` | `/health` | Public (minimal) | Liveness check (`status`, `detector_ready`, `detector_mode`, `storage_ready`) |
| `GET` | `/store/products` | Public (guarded) | Demo store catalog |
| `GET` | `/store/products/{id}` | Public (guarded) | Demo store product detail |
| `GET` | `/store/inventory` | Server-verified `X-Integration-Key` | Authenticated inventory API (quota-enforced) |
| `GET` | `/auth/status` | Public | Current operator session boolean & CSRF token issuance |
| `POST` | `/auth/login` | Operator token + CSRF + rate limit | Sets `HttpOnly`, `SameSite`, `Secure` (prod) session & CSRF cookies |
| `POST` | `/auth/logout` | CSRF | Immediately revokes server-side session & rotates CSRF token |
| `GET` | `/metrics` | Operator auth | KPIs, traffic time series, recent decisions, simulator status |
| `GET` | `/sessions` | Operator auth | Filterable pseudonymous sessions |
| `GET` | `/sessions/{id}` | Operator auth | Full evidence & decision trace for one session |
| `GET` | `/actions` | Operator auth | Chronological agent activity timeline |
| `GET` | `/evaluation` | Operator auth | Saved held-out evaluation report |
| `GET` | `/privacy/status` | Operator auth | Allowlist, excluded fields, retention & self-check result |
| `GET` | `/simulate/status` | Operator auth | Current traffic simulator progress |
| `POST` | `/simulate` | Operator auth + CSRF | Starts one bounded simulator scenario |
| `POST` | `/cleanup` | Operator auth + CSRF | Runs retention expiry cleanup immediately |
| `POST` | `/actions/{id}/revoke` | Operator auth + CSRF | Revokes an active temporary restriction |
| `POST` | `/demo/reset` | Operator auth + CSRF | Clears local demo telemetry & enforcement state |

*(All API endpoints are also mirrored under `/api/*` for Vite dev proxy and same-origin Docker SPA hosting. Public OpenAPI `/docs`, `/redoc`, and `/openapi.json` are automatically disabled when `APP_ENV=production`.)*

---

## Privacy Controls

- **Allowlisted event fields**: `session_id`, `timestamp`, `route_category`, `status_category`, `verified_integration`, `auth_status`.
- **Excluded fields**: `ip_address`, `x-forwarded-for`, `x-real-ip`, `name`, `full_name`, `email`, `password`, `request_body`, `authorization`, `x-integration-key`, `cookie`, `user-agent`, `device_fingerprint`, `full_url`, `query_string`, `headers`.
- **Short-lived identifiers**: Random pseudonymous IDs (`pgs_<16 hex>`). Note that pseudonymous session IDs can still be sensitive if correlated with external systems.
- **Retention**: Inactive sessions expire after **15 minutes**; maximum lifetime is **60 minutes**. Automated periodic cleanup and manual `POST /cleanup` purge expired sessions, summaries, and decisions from memory and the database.
- **Access logs**: Uvicorn is launched with `--no-access-log` to prevent logging raw client IPs, query strings, or headers.
- **Cloud backups limitation**: Cloud database logs, WAL archives, and automated provider backups may retain deleted snapshots under separate retention policies.

---

## Evaluation Methodology & Measured Results

A deterministic, session-level synthetic dataset with **strictly disjoint** splits is generated in `ml/data_gen.py`:
- **Training set** (450 legitimate-only sessions): 240 normal shoppers, 120 fast shoppers, 90 authorized bots.
- **Validation set** (240 sessions): used exclusively to choose `monitor_threshold` (`0.49`) and `anomaly_threshold` (`0.63`).
- **Held-out test set** (300 sessions): 100 normal shoppers, 50 fast shoppers (including 15 unseen bursty comparison shoppers), 50 authorized bots, and 100 abusive sessions (60 scrapers, 20 slow enumeration scrapers, 20 invalid-credential probes). Labels are never passed to detector inputs.

Actual measured output from `ml/artifacts/evaluation.json` (run `python -m ml.evaluate` to reproduce):

| Approach | TP | FP | TN | FN | Precision | Recall | FPR | Accuracy | F1 | Avg Latency |
| --- | --: | --: | --: | --: | --: | --: | --: | --: | --: | --: |
| Rate Threshold Baseline (`>=20 req/win`) | 70 | 6 | 194 | 30 | 92.1% | 70.0% | 3.0% | 88.0% | 0.796 | 0.0001 ms |
| Behavioral Rules (`>=2 signals`) | 98 | 15 | 185 | 2 | 86.7% | 98.0% | 7.5% | 94.3% | 0.920 | 0.0002 ms |
| **Isolation Forest + Policy** | **100** | **14** | **186** | **0** | **87.7%** | **100.0%** | **7.0%** | **95.3%** | **0.935** | **2.4831 ms** |

> **Important Disclaimer:** These results are measured strictly on synthetic simulated sessions and **do not establish real-world production accuracy**. Real deployments require site-specific baselines and ongoing false-positive monitoring.

---

## Optional Supabase Setup

The application works fully with SQLite out of the box. To additionally mirror sanitized summaries and decisions to Supabase PostgreSQL:

1. Create a free Supabase project.
2. Open the **SQL Editor** in Supabase and execute [`migrations/supabase.sql`](migrations/supabase.sql). This creates `sessions`, `behavior_summaries`, `decisions`, and `aggregate_metrics` with **Row Level Security (RLS) enabled**, blocking direct `anon`/`authenticated` access.
3. Add **server-side only** credentials to your backend `.env`:
   ```env
   SUPABASE_URL=https://your-project-ref.supabase.co
   SUPABASE_SERVICE_ROLE_KEY=your-service-role-key
   ```
   **Never** put `SUPABASE_SERVICE_ROLE_KEY` into any frontend `VITE_*` variable.
4. Restart the backend. Live rate limiting remains in-memory inside the backend so requests never block on cloud writes; Supabase sync failures are surfaced visibly in `/health` and the **Privacy Center**.

---

## Security & Deployment Hardening

- **Operator authentication on all telemetry & controls**: `/metrics`, `/sessions`, `/sessions/{id}`, `/actions`, `/evaluation`, `/privacy/status`, `/simulate/status`, and all mutating actions require operator authentication. Only `/health`, `/auth/*`, and the public protected storefront (`/store/products*`) are accessible anonymously.
- **Login brute-force throttling**: Repeated failed login attempts against `/auth/login` are throttled with `HTTP 429` + `Retry-After`. Client identification uses only trusted TCP peer info (or the right-most trusted proxy hop when `TRUST_PROXY_HEADERS=true`) and hashes it via HMAC so raw IP addresses are never stored in telemetry.
- **CSRF & Origin validation**: All state-changing browser requests (`login`, `logout`, `simulate`, `cleanup`, `revoke`, `reset`) enforce trusted `Origin`/`Referer` + `Sec-Fetch-Site` checks alongside a signed `HttpOnly` double-submit CSRF token (`pg_csrf` + `X-CSRF-Token`).
- **Server-side session lifecycle**: Operator cookies (`pg_operator_session`) use `HttpOnly`, `SameSite=Strict`, and `Secure` in production, backed by an active server-side session registry enforcing both idle timeout (`1800s`), absolute max expiry (`3600s`), and immediate logout invalidation.
- **Strict production secrets & CORS**: `APP_ENV=production` rejects missing, weak, or duplicated `PRIVACYGUARD_OPERATOR_TOKEN`, `PRIVACYGUARD_SESSION_SECRET`, and `PRIVACYGUARD_INTEGRATION_KEY` values, never logs secrets, disables `/docs`/`/redoc`/`/openapi.json`, and forbids wildcard CORS origins.
- **Security headers & CSP**: Every response includes `Content-Security-Policy` (`default-src 'self'; script-src 'self'; style-src 'self' 'unsafe-inline'; object-src 'none'; frame-ancestors 'none'`), `X-Content-Type-Options: nosniff`, `Referrer-Policy: strict-origin-when-cross-origin`, `X-Frame-Options: DENY`, `Permissions-Policy`, `Cache-Control: no-store` on API/auth routes, and `Strict-Transport-Security` on production HTTPS.

## Limitations

- **Single-instance enforcement & session store**: Live rate limits, login throttling, and the operator session registry use in-memory state; horizontal multi-instance deployments require shared state (e.g., Redis).
- **Session ID rotation**: Attackers can rotate pseudonymous cookies/headers; mitigated by the bounded `APP_WIDE_REQUESTS_PER_SECOND_CAP` safeguard in the demo.
- **Synthetic evaluation**: Held-out benchmark results reflect synthetic behavioral distributions, not production internet traffic.
- **Cloud backups**: Provider backups and platform logs have independent retention windows.

---

## Same-Origin Docker Deployment

The root `Dockerfile` builds the React production bundle (`frontend/dist`) and serves both the UI and FastAPI API from a single same-origin container respecting `$PORT`:

```bash
# 1. Build the same-origin container image (never pass secrets at build time)
docker build -t privacyguard-ai .

# 2. Generate three independent strong secrets
python3 -c "import secrets; print('OPERATOR:', secrets.token_urlsafe(32)); print('SESSION:', secrets.token_urlsafe(32)); print('INTEGRATION:', secrets.token_urlsafe(32))"

# 3. Run in production mode (supports hosting $PORT, default 8000)
docker run --rm -p 8000:8000 \
  -e APP_ENV=production \
  -e PORT=8000 \
  -e TRUST_PROXY_HEADERS=true \
  -e PRIVACYGUARD_OPERATOR_TOKEN="<generated-operator-token>" \
  -e PRIVACYGUARD_SESSION_SECRET="<generated-session-secret>" \
  -e PRIVACYGUARD_INTEGRATION_KEY="<generated-integration-key>" \
  privacyguard-ai
```

- **Hosting options**: Render, Fly.io, Railway, or Google Cloud Run (all detect `Dockerfile` and inject `$PORT`). Set `TRUST_PROXY_HEADERS=true` when behind the host's HTTPS edge proxy, and optionally set `PUBLIC_ORIGIN=https://your-app.example.com` and `ALLOWED_HOSTS=your-app.example.com`.
- **Free-tier caveat**: Free container hosts may sleep when idle and use ephemeral filesystems (SQLite data resets on restart unless connected to Supabase). Keep secrets strictly in platform environment settings — never in `VITE_*` variables or source control. Always keep a local fallback ready for live presentations.

---

## Three-Minute Demo Script

See [`DEMO_GUIDE.md`](DEMO_GUIDE.md) for the timed presenter walkthrough.

---

## Future Improvements

- Shared Redis-backed enforcement state for horizontal scaling
- Privacy-preserving coarse rate limiting for rotated session IDs
- Streaming updates via Server-Sent Events (SSE) / WebSockets
- Human-in-the-loop feedback labels to retrain and recalibrate thresholds on real approved traffic
- Per-tenant API keys and RBAC audit logs for multi-store SaaS support
