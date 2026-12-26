"""Cross-platform one-command development launcher for PrivacyGuard AI.

Starts the FastAPI backend (with sanitized access logging disabled) and the
Vite React frontend together. Press Ctrl+C to stop both cleanly.

Usage:
    python scripts/dev.py
"""

from __future__ import annotations

import os
import signal
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def _find_python() -> str:
    candidates = [
        ROOT / ".venv" / "bin" / "python",
        ROOT / ".venv" / "Scripts" / "python.exe",
    ]
    for c in candidates:
        if c.exists():
            return str(c)
    return sys.executable


def main() -> None:
    py = _find_python()
    frontend_dir = ROOT / "frontend"
    npm_cmd = "npm.cmd" if os.name == "nt" else "npm"

    backend_cmd = [
        py,
        "-m",
        "uvicorn",
        "backend.main:app",
        "--host",
        "127.0.0.1",
        "--port",
        "8000",
        "--no-access-log",
    ]
    frontend_cmd = [npm_cmd, "run", "dev"]

    print("Starting PrivacyGuard AI...")
    print("  Backend API : http://127.0.0.1:8000")
    print("  Dashboard   : http://localhost:5173")
    print("  Press Ctrl+C to stop both services.\n")

    procs: list[subprocess.Popen[bytes]] = []
    try:
        procs.append(subprocess.Popen(backend_cmd, cwd=ROOT))
        time.sleep(1.0)
        procs.append(subprocess.Popen(frontend_cmd, cwd=frontend_dir))
        while True:
            for p in procs:
                if p.poll() is not None:
                    raise KeyboardInterrupt
            time.sleep(0.5)
    except KeyboardInterrupt:
        print("\nStopping PrivacyGuard AI services...")
        for p in procs:
            if p.poll() is None:
                if os.name == "nt":
                    p.terminate()
                else:
                    p.send_signal(signal.SIGTERM)
        for p in procs:
            try:
                p.wait(timeout=5)
            except subprocess.TimeoutExpired:
                p.kill()


if __name__ == "__main__":
    main()
