"""REC Buddy HTTP Server & REST API (Beginner-Friendly, Zero Required Installs).

Run:
    python backend/app.py

Routes:
    GET    /                      -> College Portal Website (website/index.html)
    GET    /chat/                 -> Full-screen Chatbot Frontend (frontend/index.html)
    GET    /api/health            -> Status, FAQ count, and embedding engine mode
    GET    /api/faqs              -> List all 50+ official FAQs (optional ?category=)
    POST   /api/faqs              -> Staff: add a new official FAQ
    PUT    /api/faqs/<id>         -> Staff: update an existing FAQ (refreshes last_updated)
    DELETE /api/faqs/<id>         -> Staff: remove an outdated FAQ
    POST   /api/documents/import  -> Staff: bulk-import Q:/A: official notice text
    POST   /api/chat              -> Ask REC Buddy (privacy-checked + embedding-matched)
    POST   /api/feedback          -> "Was this useful?" button (improves rankings over time)
    GET    /api/analytics         -> Live metrics, privacy count & staff review queue
"""

from __future__ import annotations

import json
import mimetypes
import os
import threading
import time
from datetime import datetime, timezone
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, unquote, urlencode, urlparse

from chatbot_engine import FAQChatbotEngine
from privacy_guard import check_and_sanitize

ROOT_DIR = Path(__file__).resolve().parent.parent
BACKEND_DIR = Path(__file__).resolve().parent
FRONTEND_DIR = ROOT_DIR / "frontend"
WEBSITE_DIR = ROOT_DIR / "website"
SEED_FAQS_PATH = BACKEND_DIR / "faqs.json"
SEED_STATS_PATH = BACKEND_DIR / "analytics.json"

IS_VERCEL = bool(os.environ.get("VERCEL") or os.environ.get("VERCEL_ENV"))
if IS_VERCEL:
    import shutil
    import tempfile

    DATA_DIR = Path(tempfile.gettempdir()) / "rec-buddy"
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    FAQS_PATH = DATA_DIR / "faqs.json"
    STATS_PATH = DATA_DIR / "analytics.json"
    if not FAQS_PATH.exists() and SEED_FAQS_PATH.exists():
        shutil.copyfile(SEED_FAQS_PATH, FAQS_PATH)
    if not STATS_PATH.exists() and SEED_STATS_PATH.exists():
        shutil.copyfile(SEED_STATS_PATH, STATS_PATH)
else:
    FAQS_PATH = SEED_FAQS_PATH
    STATS_PATH = SEED_STATS_PATH

state_lock = threading.Lock()
start_time = time.time()


def load_stats() -> dict:
    if STATS_PATH.exists():
        try:
            data = json.loads(STATS_PATH.read_text(encoding="utf-8"))
            data.setdefault("faq_feedback", {})
            data.setdefault("privacy_blocked", 0)
            data.setdefault("recent_unanswered", [])
            data.setdefault("category_hits", {})
            return data
        except Exception:
            pass
    return {
        "total_queries": 0,
        "helpful_count": 0,
        "unhelpful_count": 0,
        "privacy_blocked": 0,
        "category_hits": {},
        "faq_feedback": {},
        "recent_unanswered": [],
    }


def save_stats(stats: dict) -> None:
    try:
        STATS_PATH.write_text(json.dumps(stats, indent=2, ensure_ascii=False), encoding="utf-8")
    except OSError as exc:
        print(f"[REC Buddy] Warning: could not persist analytics ({exc})")


engine = FAQChatbotEngine(FAQS_PATH)
engine.set_feedback_map(load_stats().get("faq_feedback", {}))


class RECHandler(BaseHTTPRequestHandler):
    server_version = "RECBuddy/2.0"

    def _set_cors(self) -> None:
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, PUT, DELETE, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")

    def _send_json(self, payload: dict, status: int = HTTPStatus.OK) -> None:
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self._set_cors()
        self.end_headers()
        self.wfile.write(body)

    def _send_file(self, base_dir: Path, rel_path: str) -> None:
        candidate = (base_dir / rel_path.lstrip("/")).resolve()
        if not str(candidate).startswith(str(base_dir.resolve())) or not candidate.is_file():
            self._send_json({"error": "File not found"}, HTTPStatus.NOT_FOUND)
            return
        content_type, _ = mimetypes.guess_type(str(candidate))
        content = candidate.read_bytes()
        self.send_response(HTTPStatus.OK)
        self.send_header("Content-Type", content_type or "application/octet-stream")
        self.send_header("Content-Length", str(len(content)))
        self._set_cors()
        self.end_headers()
        self.wfile.write(content)

    def _read_json_body(self) -> dict:
        length = int(self.headers.get("Content-Length", "0"))
        if length <= 0 or length > 2_000_000:
            raise ValueError("Invalid request body size")
        return json.loads(self.rfile.read(length).decode("utf-8"))

    def _parsed_request(self):
        parsed = urlparse(self.path)
        qs = parse_qs(parsed.query, keep_blank_values=True)
        override = qs.pop("__path", [None])[0]
        if override:
            path = unquote(override)
            query = urlencode(qs, doseq=True)
            parsed = parsed._replace(path=path, query=query)
        else:
            path = unquote(parsed.path)
        return parsed, path

    def do_OPTIONS(self) -> None:
        self.send_response(HTTPStatus.NO_CONTENT)
        self._set_cors()
        self.end_headers()

    def do_GET(self) -> None:
        parsed, path = self._parsed_request()

        if path == "/api/health":
            self._send_json({
                "status": "ok",
                "engine": engine.embedder.mode,
                "faq_count": len(engine.faqs),
                "privacy_guard": "enabled",
                "grounding": "official-documents-only",
                "uptime_seconds": round(time.time() - start_time, 1),
            })
            return

        if path == "/api/faqs":
            qs = parse_qs(parsed.query)
            category = qs.get("category", [None])[0]
            with state_lock:
                stats = load_stats()
            fb_map = stats.get("faq_feedback", {})
            faqs = []
            for f in engine.faqs:
                if category and f["category"].lower() != category.lower():
                    continue
                item = dict(f)
                item["votes"] = fb_map.get(f["id"], {"up": 0, "down": 0})
                faqs.append(item)
            self._send_json({"count": len(faqs), "faqs": faqs})
            return

        if path == "/api/analytics":
            with state_lock:
                stats = load_stats()
            fb_map = stats.get("faq_feedback", {})
            # Identify FAQs that students marked "Not useful" for staff review
            needs_review = []
            for f in engine.faqs:
                v = fb_map.get(f["id"], {"up": 0, "down": 0})
                if v.get("down", 0) > 0:
                    needs_review.append({
                        "id": f["id"],
                        "question": f["question"],
                        "up": v.get("up", 0),
                        "down": v.get("down", 0),
                    })
            needs_review.sort(key=lambda x: x["down"], reverse=True)

            self._send_json({
                "total_faqs": len(engine.faqs),
                "embedding_mode": engine.embedder.mode,
                "total_queries": stats["total_queries"],
                "helpful_count": stats["helpful_count"],
                "unhelpful_count": stats["unhelpful_count"],
                "privacy_blocked": stats.get("privacy_blocked", 0),
                "category_hits": stats["category_hits"],
                "needs_review": needs_review[:5],
                "recent_unanswered": stats["recent_unanswered"][-10:],
            })
            return

        if path == "/chat":
            self.send_response(HTTPStatus.FOUND)
            self.send_header("Location", "/chat/")
            self.end_headers()
            return
        if path == "/chat/":
            self._send_file(FRONTEND_DIR, "index.html")
            return
        if path.startswith("/chat/"):
            self._send_file(FRONTEND_DIR, path[len("/chat/"):])
            return

        if path in ("/", ""):
            if (WEBSITE_DIR / "index.html").is_file():
                self._send_file(WEBSITE_DIR, "index.html")
            else:
                self._send_file(FRONTEND_DIR, "index.html")
            return

        if (WEBSITE_DIR / path.lstrip("/")).is_file():
            self._send_file(WEBSITE_DIR, path)
            return
        self._send_file(FRONTEND_DIR, path)

    def do_POST(self) -> None:
        parsed, path = self._parsed_request()

        try:
            data = self._read_json_body()
        except Exception as exc:
            self._send_json({"error": f"Invalid JSON payload: {exc}"}, HTTPStatus.BAD_REQUEST)
            return

        if path == "/api/chat":
            message = str(data.get("message", "")).strip()
            if not message:
                self._send_json({"error": "Message cannot be empty"}, HTTPStatus.BAD_REQUEST)
                return

            with state_lock:
                stats = load_stats()
                engine.set_feedback_map(stats.get("faq_feedback", {}))
                reply = engine.answer(message)
                stats["total_queries"] += 1
                if reply.get("privacy_warning"):
                    stats["privacy_blocked"] = stats.get("privacy_blocked", 0) + 1
                cat = reply.get("category", "Other")
                stats["category_hits"][cat] = stats["category_hits"].get(cat, 0) + 1
                if reply.get("unanswered"):
                    # Only log privacy-sanitized query text!
                    safe_q = reply.get("sanitized_query") or check_and_sanitize(message)["sanitized_text"]
                    if safe_q and safe_q not in stats["recent_unanswered"]:
                        stats["recent_unanswered"].append(safe_q)
                        stats["recent_unanswered"] = stats["recent_unanswered"][-25:]
                save_stats(stats)

            # Never echo raw PII back
            reply.pop("sanitized_query", None)
            self._send_json(reply)
            return

        if path == "/api/faqs":
            required = ["category", "question", "answer"]
            if any(not str(data.get(k, "")).strip() for k in required):
                self._send_json({"error": "category, question, and answer are required."}, HTTPStatus.BAD_REQUEST)
                return
            keywords = data.get("keywords", [])
            if isinstance(keywords, str):
                keywords = [k.strip() for k in keywords.split(",") if k.strip()]
            alts = data.get("alt_questions", [])
            if isinstance(alts, str):
                alts = [a.strip() for a in alts.split("\n") if a.strip()]
            with state_lock:
                saved = engine.add_faq({
                    "category": str(data["category"]),
                    "question": str(data["question"]),
                    "answer": str(data["answer"]),
                    "keywords": keywords,
                    "alt_questions": alts,
                    "source": str(data.get("source") or "Staff Updated Official Document"),
                })
            self._send_json({"status": "created", "faq": saved}, HTTPStatus.CREATED)
            return

        if path == "/api/documents/import":
            doc_text = str(data.get("text", "")).strip()
            if not doc_text:
                self._send_json({"error": "Document text cannot be empty."}, HTTPStatus.BAD_REQUEST)
                return
            category = str(data.get("category") or "Official Notice")
            source = str(data.get("source") or "Uploaded Official Document")
            with state_lock:
                added = engine.import_document_text(doc_text, category=category, source=source)
            if not added:
                self._send_json(
                    {"error": "No Q:/A: pairs found. Use format:\nQ: Your question?\nA: Official answer."},
                    HTTPStatus.BAD_REQUEST,
                )
                return
            self._send_json({"status": "imported", "count": len(added), "faqs": added}, HTTPStatus.CREATED)
            return

        if path == "/api/feedback":
            helpful = bool(data.get("helpful", True))
            faq_id = data.get("faq_id")
            with state_lock:
                stats = load_stats()
                if helpful:
                    stats["helpful_count"] += 1
                else:
                    stats["unhelpful_count"] += 1
                if faq_id:
                    fb_entry = stats["faq_feedback"].setdefault(str(faq_id), {"up": 0, "down": 0})
                    fb_entry["up" if helpful else "down"] += 1
                engine.set_feedback_map(stats["faq_feedback"])
                save_stats(stats)
            self._send_json({"status": "recorded", "updated_at": datetime.now(timezone.utc).isoformat()})
            return

        self._send_json({"error": "Endpoint not found"}, HTTPStatus.NOT_FOUND)

    def do_PUT(self) -> None:
        parsed, path = self._parsed_request()
        if not path.startswith("/api/faqs/"):
            self._send_json({"error": "Endpoint not found"}, HTTPStatus.NOT_FOUND)
            return
        faq_id = path[len("/api/faqs/"):].strip("/")
        try:
            data = self._read_json_body()
        except Exception as exc:
            self._send_json({"error": f"Invalid JSON: {exc}"}, HTTPStatus.BAD_REQUEST)
            return
        with state_lock:
            updated = engine.update_faq(faq_id, data)
        if not updated:
            self._send_json({"error": "FAQ not found"}, HTTPStatus.NOT_FOUND)
            return
        self._send_json({"status": "updated", "faq": updated})

    def do_DELETE(self) -> None:
        parsed, path = self._parsed_request()
        if not path.startswith("/api/faqs/"):
            self._send_json({"error": "Endpoint not found"}, HTTPStatus.NOT_FOUND)
            return
        faq_id = path[len("/api/faqs/"):].strip("/")
        with state_lock:
            deleted = engine.delete_faq(faq_id)
        if not deleted:
            self._send_json({"error": "FAQ not found"}, HTTPStatus.NOT_FOUND)
            return
        self._send_json({"status": "deleted", "id": faq_id})

    def log_message(self, format: str, *args) -> None:
        print(f"[REC Buddy] {self.address_string()} - {format % args}")


def main() -> None:
    host = os.environ.get("HOST", "127.0.0.1")
    port = int(os.environ.get("PORT", "8000"))
    server = ThreadingHTTPServer((host, port), RECHandler)
    print("=" * 62)
    print("  REC Buddy v2 — Raghu Engineering College Student FAQ Server")
    print(f"  Portal Website   : http://{host}:{port}/")
    print(f"  Full Chatbot     : http://{host}:{port}/chat/")
    print(f"  API Health       : http://{host}:{port}/api/health")
    print(f"  Embedding Engine : {engine.embedder.mode}")
    print(f"  Official FAQs    : {len(engine.faqs)} (strict grounding ON)")
    print("  Privacy Guard    : ENABLED (no Aadhaar/passwords/OTP stored)")
    print("=" * 62)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nShutting down server...")
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
