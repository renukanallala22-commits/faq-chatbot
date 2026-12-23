"""Vercel Python Serverless Function entrypoint for REC Buddy API.

Reuses the existing zero-dependency `RECHandler` from `backend/app.py`.
All `/api/*` requests are rewritten to `/api/index?__path=/api/...` via `vercel.json`.
"""

from __future__ import annotations

import sys
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
BACKEND_DIR = ROOT_DIR / "backend"
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app import RECHandler  # noqa: E402


class handler(RECHandler):
    """Vercel expects a subclass of BaseHTTPRequestHandler named `handler`."""

    pass
