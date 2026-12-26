# -----------------------------------------------------------------------------
# Stage 1: Build React + TypeScript + Vite Frontend (zero backend secrets)
# -----------------------------------------------------------------------------
FROM node:22-alpine AS frontend-builder

WORKDIR /build/frontend
COPY frontend/package.json frontend/package-lock.json* ./
RUN npm ci --no-audit --no-fund

COPY frontend/ ./
RUN npm run build

# -----------------------------------------------------------------------------
# Stage 2: Same-Origin Production FastAPI + Built SPA Runtime
# -----------------------------------------------------------------------------
FROM python:3.12-slim AS runtime

ENV APP_ENV=production \
    PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PORT=8000

WORKDIR /app

COPY requirements.txt ./
RUN pip install --no-cache-dir --upgrade pip && \
    pip install --no-cache-dir -r requirements.txt

COPY backend/ ./backend/
COPY simulator/ ./simulator/
COPY ml/ ./ml/
COPY migrations/ ./migrations/

# Train in the runtime image so the serialized model matches its installed
# scikit-learn / NumPy versions. No credentials or network datasets are needed.
RUN python -m ml.train && python -m ml.evaluate
COPY --from=frontend-builder /build/frontend/dist ./frontend/dist

RUN useradd --create-home --uid 10001 privacyguard && \
    mkdir -p /app/data && \
    chown -R privacyguard:privacyguard /app

USER privacyguard

EXPOSE 8000

HEALTHCHECK --interval=30s --timeout=5s --start-period=10s --retries=3 \
    CMD python -c "import os, urllib.request; urllib.request.urlopen(f'http://127.0.0.1:{os.getenv(\"PORT\", \"8000\")}/health', timeout=3).read()" || exit 1

CMD ["sh", "-c", "exec uvicorn backend.main:app --host 0.0.0.0 --port ${PORT:-8000} --no-access-log --proxy-headers"]
