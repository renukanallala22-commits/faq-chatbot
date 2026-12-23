"""REC Buddy Telegram Bot — Zero-Dependency Beginner-Friendly Script!

Uses the exact SAME official FAQs (`faqs.json`), sentence embeddings (`embeddings.py`),
strict grounding ("Please contact the office."), privacy guard (`privacy_guard.py`),
and "Was this useful?" 👍/👎 inline buttons as the website & web chatbot!

Setup (takes 3 minutes):
1. Open Telegram and search for @BotFather
2. Send `/newbot`, give it a name like "REC Student Buddy", and copy your TOKEN
3. In PowerShell, run:
       $env:TELEGRAM_BOT_TOKEN="YOUR_TOKEN_HERE"
       python backend/telegram_bot.py
4. Open your bot in Telegram and send /start or "fee entha"!
"""

from __future__ import annotations

import json
import os
import time
import urllib.error
import urllib.request
from pathlib import Path

from chatbot_engine import FAQChatbotEngine

BACKEND_DIR = Path(__file__).resolve().parent
FAQS_PATH = BACKEND_DIR / "faqs.json"
STATS_PATH = BACKEND_DIR / "analytics.json"

TOKEN = os.environ.get("TELEGRAM_BOT_TOKEN", "").strip()
API_URL = f"https://api.telegram.org/bot{TOKEN}"


def load_stats() -> dict:
    if STATS_PATH.exists():
        try:
            return json.loads(STATS_PATH.read_text(encoding="utf-8"))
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
    STATS_PATH.write_text(json.dumps(stats, indent=2, ensure_ascii=False), encoding="utf-8")


def tg_call(method: str, payload: dict) -> dict:
    req = urllib.request.Request(
        f"{API_URL}/{method}",
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=35) as resp:
        return json.loads(resp.read().decode("utf-8"))


def strip_markdown_stars(text: str) -> str:
    return text.replace("**", "")


def main() -> None:
    if not TOKEN:
        print("=" * 60)
        print("  ERROR: TELEGRAM_BOT_TOKEN is not set!")
        print("  1. Message @BotFather on Telegram -> /newbot")
        print("  2. Run in PowerShell:")
        print('     $env:TELEGRAM_BOT_TOKEN="123456:ABC-your-token"')
        print("     python backend/telegram_bot.py")
        print("=" * 60)
        return

    engine = FAQChatbotEngine(FAQS_PATH)
    print(f"🤖 REC Buddy Telegram Bot started! ({len(engine.faqs)} FAQs, {engine.embedder.mode})")
    offset = 0

    while True:
        try:
            updates = tg_call("getUpdates", {"offset": offset, "timeout": 25})
            for item in updates.get("result", []):
                offset = item["update_id"] + 1

                # Handle "Was this useful?" button clicks
                if "callback_query" in item:
                    cb = item["callback_query"]
                    data = cb.get("data", "")
                    if data.startswith("fb:"):
                        _, vote, faq_id = data.split(":", 2)
                        helpful = vote == "yes"
                        stats = load_stats()
                        if helpful:
                            stats["helpful_count"] += 1
                        else:
                            stats["unhelpful_count"] += 1
                        if faq_id and faq_id != "none":
                            entry = stats.setdefault("faq_feedback", {}).setdefault(faq_id, {"up": 0, "down": 0})
                            entry["up" if helpful else "down"] += 1
                        save_stats(stats)
                        engine.set_feedback_map(stats.get("faq_feedback", {}))
                        tg_call("answerCallbackQuery", {
                            "callback_query_id": cb["id"],
                            "text": "Thanks! Your feedback helps REC Buddy improve 👍" if helpful else "Noted! Staff will review this answer 🙏",
                        })
                    continue

                # Handle regular text messages
                msg = item.get("message")
                if not msg or "text" not in msg:
                    continue

                chat_id = msg["chat"]["id"]
                text = msg["text"].strip()

                if text == "/start":
                    tg_call("sendMessage", {
                        "chat_id": chat_id,
                        "text": (
                            "👋 Welcome to REC Buddy (Raghu Engineering College FAQ Bot)!\n\n"
                            "• Answers ONLY from official college documents\n"
                            "• Understands English, Tenglish ('fee entha') & Telugu ('ఫీజు ఎంత')\n"
                            "• Privacy-safe: Never share Aadhaar, passwords, or OTPs\n\n"
                            "Commands: /topics  /privacy  /help\n"
                            "Try asking: What B.Tech courses are offered?"
                        ),
                    })
                    continue

                if text == "/privacy":
                    tg_call("sendMessage", {
                        "chat_id": chat_id,
                        "text": (
                            "🛡️ Privacy Guarantee:\n"
                            "REC Buddy NEVER asks for or stores Aadhaar numbers, passwords, OTPs, "
                            "phone numbers, emails, or roll numbers. Any personal detail sent is redacted automatically."
                        ),
                    })
                    continue

                if text in ("/topics", "/help"):
                    cats = sorted({f["category"] for f in engine.faqs})
                    tg_call("sendMessage", {
                        "chat_id": chat_id,
                        "text": "📚 Ask about any of these topics:\n- " + "\n- ".join(cats),
                    })
                    continue

                # Reload feedback weights so Telegram shares learning with the web app
                stats = load_stats()
                engine.set_feedback_map(stats.get("faq_feedback", {}))
                reply = engine.answer(text)

                stats["total_queries"] += 1
                if reply.get("privacy_warning"):
                    stats["privacy_blocked"] = stats.get("privacy_blocked", 0) + 1
                cat = reply.get("category", "Other")
                stats.setdefault("category_hits", {})[cat] = stats.get("category_hits", {}).get(cat, 0) + 1
                if reply.get("unanswered"):
                    safe_q = reply.get("sanitized_query", "")
                    if safe_q and safe_q not in stats["recent_unanswered"]:
                        stats["recent_unanswered"].append(safe_q)
                        stats["recent_unanswered"] = stats["recent_unanswered"][-25:]
                save_stats(stats)

                out = strip_markdown_stars(reply["answer"])
                if reply.get("source") and not reply.get("privacy_warning"):
                    out += f"\n\n📄 Source: {reply['source']}\n🗓 Updated: {reply['last_updated']}"

                payload: dict = {"chat_id": chat_id, "text": out}
                if reply.get("faq_id"):
                    payload["reply_markup"] = {
                        "inline_keyboard": [[
                            {"text": "👍 Was useful", "callback_data": f"fb:yes:{reply['faq_id']}"},
                            {"text": "👎 Not useful", "callback_data": f"fb:no:{reply['faq_id']}"},
                        ]]
                    }
                tg_call("sendMessage", payload)

        except urllib.error.URLError as exc:
            print(f"Network error (retrying in 3s): {exc}")
            time.sleep(3)
        except KeyboardInterrupt:
            print("\nTelegram bot stopped.")
            break
        except Exception as exc:
            print(f"Error: {exc}")
            time.sleep(2)


if __name__ == "__main__":
    main()
