"""Grounded, Privacy-First, Multilingual FAQ Engine for Raghu Engineering College.

Addresses all 4 Hackathon Limitations:
1. No Hallucinations -> Answers ONLY from official college documents (`faqs.json`).
   When unsure, responds: "Please contact the office."
2. Fresh Information -> Staff can add, edit, delete, or import Q&A documents live,
   with `source` and `last_updated` timestamps on every answer.
3. Multilingual & Paraphrasing -> Uses sentence embeddings (`embeddings.py`) to match
   MEANING across English, Tenglish, Telugu script, and Hindi hints.
4. Privacy -> Runs `privacy_guard.py` first so Aadhaar, passwords, OTPs, emails,
   and phone numbers are NEVER stored or logged.

Plus: Feedback score learning from "Was this useful?" votes so rankings improve over time!
"""

from __future__ import annotations

import json
import re
from datetime import date
from difflib import SequenceMatcher
from pathlib import Path
from typing import Any

from embeddings import SemanticEmbedder, cosine_similarity, preprocess_for_embedding
from privacy_guard import check_and_sanitize

GREETING_WORDS = {"hi", "helo", "hello", "hey", "namaste", "yo", "hola", "hlo", "good", "morning", "afternoon", "evening", "there", "buddy", "bot"}
THANKS_WORDS = {"thanks", "thank", "thx", "ty", "dhanyavadalu", "dhanyavaad", "super", "awesome", "great", "helpful"}
BYE_WORDS = {"bye", "goodbye", "cya", "exit", "quit"}

# Strict threshold: below this, the bot refuses to guess and says "Please contact the office."
MIN_SIMILARITY_THRESHOLD = 0.34


class FAQChatbotEngine:
    def __init__(self, faqs_path: Path) -> None:
        self.faqs_path = Path(faqs_path)
        self.embedder = SemanticEmbedder()
        self.faqs: list[dict[str, Any]] = []
        self.embeddings: list[list[list[float]]] = []  # Per FAQ: list of phrase embeddings
        self.faq_feedback: dict[str, dict[str, int]] = {}  # faq_id -> {"up": int, "down": int}
        self.reload()

    def set_feedback_map(self, feedback_map: dict[str, dict[str, int]]) -> None:
        self.faq_feedback = feedback_map

    def reload(self) -> None:
        with self.faqs_path.open("r", encoding="utf-8") as f:
            self.faqs = json.load(f)
        self._build_embeddings()

    def _save_faqs(self) -> None:
        with self.faqs_path.open("w", encoding="utf-8") as f:
            json.dump(self.faqs, f, indent=2, ensure_ascii=False)
        self._build_embeddings()

    def _build_embeddings(self) -> None:
        """Build sentence embeddings for every official FAQ (question + alt phrases + keywords)."""
        all_texts: list[str] = []
        slices: list[tuple[int, int]] = []

        for faq in self.faqs:
            start = len(all_texts)
            phrases = [faq["question"]]
            phrases.extend(faq.get("alt_questions", []))
            if faq.get("keywords"):
                phrases.append(" ".join(faq["keywords"]))
            # Also include category + question combined for context
            phrases.append(f"{faq.get('category', '')} {faq['question']}")
            all_texts.extend(phrases)
            slices.append((start, len(all_texts)))

        vectors = self.embedder.encode_many(all_texts) if all_texts else []
        self.embeddings = [vectors[s:e] for s, e in slices]

    def add_faq(self, data: dict[str, Any]) -> dict[str, Any]:
        next_num = len(self.faqs) + 1
        existing_ids = {f["id"] for f in self.faqs}
        faq_id = f"rec-{next_num:02d}"
        while faq_id in existing_ids:
            next_num += 1
            faq_id = f"rec-{next_num:02d}"

        record = {
            "id": faq_id,
            "category": data["category"].strip(),
            "question": data["question"].strip(),
            "alt_questions": [a.strip() for a in data.get("alt_questions", []) if a.strip()],
            "keywords": [k.strip().lower() for k in data.get("keywords", []) if k.strip()],
            "answer": data["answer"].strip(),
            "source": (data.get("source") or "Staff Updated Official Document").strip(),
            "last_updated": date.today().isoformat(),
        }
        self.faqs.append(record)
        self._save_faqs()
        return record

    def update_faq(self, faq_id: str, data: dict[str, Any]) -> dict[str, Any] | None:
        for faq in self.faqs:
            if faq["id"] == faq_id:
                for key in ("category", "question", "answer", "source"):
                    if key in data and str(data[key]).strip():
                        faq[key] = str(data[key]).strip()
                if "keywords" in data:
                    kws = data["keywords"]
                    if isinstance(kws, str):
                        kws = [k.strip() for k in kws.split(",") if k.strip()]
                    faq["keywords"] = [k.lower() for k in kws]
                if "alt_questions" in data:
                    alts = data["alt_questions"]
                    if isinstance(alts, str):
                        alts = [a.strip() for a in alts.split("\n") if a.strip()]
                    faq["alt_questions"] = alts
                faq["last_updated"] = date.today().isoformat()
                self._save_faqs()
                return faq
        return None

    def delete_faq(self, faq_id: str) -> bool:
        before = len(self.faqs)
        self.faqs = [f for f in self.faqs if f["id"] != faq_id]
        if len(self.faqs) < before:
            self._save_faqs()
            return True
        return False

    def import_document_text(self, text: str, category: str = "Official Notice", source: str = "Uploaded Official Document") -> list[dict[str, Any]]:
        """Parse simple 'Q: ... / A: ...' blocks from a staff-uploaded circular or document."""
        pattern = re.compile(r"Q\s*:\s*(.+?)\s*\n\s*A\s*:\s*(.+?)(?=\n\s*Q\s*:|\Z)", re.DOTALL | re.IGNORECASE)
        matches = pattern.findall(text.strip())
        added: list[dict[str, Any]] = []
        for q, a in matches:
            q_clean = " ".join(q.strip().split())
            a_clean = a.strip()
            if q_clean and a_clean:
                added.append(
                    self.add_faq({
                        "category": category,
                        "question": q_clean,
                        "answer": a_clean,
                        "keywords": re.findall(r"[a-zA-Z0-9]{3,}", q_clean.lower())[:8],
                        "source": source,
                    })
                )
        return added

    def _check_intent(self, query_lower: str) -> dict[str, Any] | None:
        stripped = re.sub(r"[^a-z\s]", "", query_lower).strip()
        if not stripped:
            return None
        words = stripped.split()
        norm_words = [re.sub(r"(.)\1+", r"\1", w) for w in words]

        core_greetings = {"hi", "helo", "hello", "hey", "namaste", "yo", "hola", "hlo"}
        if len(words) <= 4 and all(w in GREETING_WORDS for w in norm_words) and any(w in core_greetings for w in norm_words):
            return {
                "answer": (
                    "Hello! 👋 I'm **REC Buddy**, the official student FAQ assistant for **Raghu Engineering College**.\n\n"
                    "- Answers come **only from official college documents**\n"
                    "- Ask in **English, Tenglish** (*\"fee entha\"*), or **Telugu** (*\"ఫీజు ఎంత\"*)\n"
                    "- **Privacy Protected:** Please never share Aadhaar, passwords, or OTPs"
                ),
                "category": "Greeting",
                "confidence": 100,
                "matched_question": None,
                "faq_id": None,
                "source": "REC Buddy System",
                "last_updated": date.today().isoformat(),
                "suggestions": [
                    "What B.Tech courses are offered at Raghu Engineering College?",
                    "What is the B.Tech tuition fee structure?",
                    "Tell me about placements and top recruiters",
                ],
                "unanswered": False,
                "privacy_warning": False,
            }

        if len(words) <= 4 and any(w in THANKS_WORDS for w in norm_words):
            return {
                "answer": "You're welcome! 😊 Let me know if you have any other questions about Raghu Engineering College.",
                "category": "Friendly",
                "confidence": 100,
                "matched_question": None,
                "faq_id": None,
                "source": "REC Buddy System",
                "last_updated": date.today().isoformat(),
                "suggestions": [],
                "unanswered": False,
                "privacy_warning": False,
            }

        if stripped in BYE_WORDS:
            return {
                "answer": "Goodbye! 👋 Best of luck with your studies at **Raghu Engineering College**.",
                "category": "Friendly",
                "confidence": 100,
                "matched_question": None,
                "faq_id": None,
                "source": "REC Buddy System",
                "last_updated": date.today().isoformat(),
                "suggestions": [],
                "unanswered": False,
                "privacy_warning": False,
            }
        return None

    def answer(self, raw_query: str) -> dict[str, Any]:
        query = (raw_query or "").strip()
        if not query:
            return {
                "answer": "Please type a question about Raghu Engineering College!",
                "category": "Help",
                "confidence": 0,
                "matched_question": None,
                "faq_id": None,
                "source": None,
                "last_updated": None,
                "suggestions": [f["question"] for f in self.faqs[:3]],
                "unanswered": False,
                "privacy_warning": False,
            }

        # Step 1: PRIVACY GUARD — never store personal details!
        privacy = check_and_sanitize(query)
        if privacy["has_pii"]:
            detected_list = ", ".join(privacy["detected_types"])
            return {
                "answer": (
                    f"🛡️ **Privacy Alert:** Your message appears to contain personal information (**{detected_list}**).\n\n"
                    "For your safety, REC Buddy **never asks for, uses, or stores** Aadhaar numbers, passwords, OTPs, roll numbers, phone numbers, or email addresses. "
                    "Your message was **NOT saved**. Please rephrase your question without personal details, or **please contact the office** directly at **08922-248001**."
                ),
                "category": "Privacy Guard",
                "confidence": 100,
                "matched_question": None,
                "faq_id": None,
                "source": "REC Buddy Privacy Shield",
                "last_updated": date.today().isoformat(),
                "suggestions": [
                    "Does this chatbot collect or store my personal details?",
                    "What are the official contact numbers and email?",
                ],
                "unanswered": False,
                "privacy_warning": True,
                "sanitized_query": privacy["sanitized_text"],
            }

        # Step 2: Greetings / thanks / bye
        intent = self._check_intent(query.lower())
        if intent:
            return intent

        # Step 3: Semantic Embedding Matching
        q_vec = self.embedder.encode_one(query)
        q_concepts = set(preprocess_for_embedding(query).split())
        q_lower = query.lower()

        scored: list[tuple[float, float, int]] = []  # (total_score, raw_sim, idx)
        for idx, (faq, vec_list) in enumerate(zip(self.faqs, self.embeddings)):
            # Best cosine similarity across question, alt_questions (Tenglish/Telugu!), and keywords
            best_sim = max((cosine_similarity(q_vec, v) for v in vec_list), default=0.0)

            # Small keyword / concept overlap bonus (helps short queries like "fees?" or "bus?")
            faq_concepts = set(preprocess_for_embedding(
                f"{faq['question']} {' '.join(faq.get('alt_questions', []))} {' '.join(faq.get('keywords', []))}"
            ).split())
            overlap = len(q_concepts & faq_concepts) / max(len(q_concepts), 1) if q_concepts else 0.0
            kw_bonus = min(0.18, sum(0.06 for kw in faq.get("keywords", []) if kw and kw in q_lower))

            # Mild title sequence boost
            title_sim = max(
                [SequenceMatcher(None, q_lower, faq["question"].lower()).ratio()]
                + [SequenceMatcher(None, q_lower, a.lower()).ratio() for a in faq.get("alt_questions", [])]
            ) * 0.12

            # Feedback learning boost/penalty from "Was this useful?" votes
            fb = self.faq_feedback.get(faq["id"], {"up": 0, "down": 0})
            net_votes = fb.get("up", 0) - fb.get("down", 0)
            fb_adj = max(-0.08, min(0.08, net_votes * 0.015))

            total = (best_sim * 0.72) + (overlap * 0.18) + kw_bonus + title_sim + fb_adj
            scored.append((total, best_sim, idx))

        scored.sort(key=lambda x: x[0], reverse=True)
        top_total, top_sim, top_idx = scored[0]
        best_faq = self.faqs[top_idx]

        # Step 4: STRICT OFFICIAL-DOCUMENT GROUNDING (Never hallucinate!)
        if top_total < MIN_SIMILARITY_THRESHOLD or top_sim < 0.22:
            suggestions = [self.faqs[i]["question"] for _, _, i in scored[:3]]
            return {
                "answer": (
                    "I could not find this answer in the official college documents.\n\n"
                    "**Please contact the office.**\n"
                    "- Landline: **08922-248001 / 08922-248002**\n"
                    "- Email: **info@raghuenggcollege.in**\n"
                    "- Official Website: https://www.raghuenggcollege.com"
                ),
                "category": "Official Fallback",
                "confidence": 0,
                "matched_question": None,
                "faq_id": None,
                "source": "Strict Grounding Policy",
                "last_updated": date.today().isoformat(),
                "suggestions": suggestions,
                "unanswered": True,
                "privacy_warning": False,
                "sanitized_query": privacy["sanitized_text"],
            }

        confidence = min(98, max(55, int(round(45 + top_total * 62))))

        # Follow-up questions from the same category or next best semantic matches
        followups: list[str] = []
        for faq in self.faqs:
            if faq["id"] != best_faq["id"] and faq["category"] == best_faq["category"]:
                followups.append(faq["question"])
            if len(followups) >= 2:
                break
        for _, _, i in scored[1:]:
            q_text = self.faqs[i]["question"]
            if q_text != best_faq["question"] and q_text not in followups:
                followups.append(q_text)
            if len(followups) >= 3:
                break

        return {
            "answer": best_faq["answer"],
            "category": best_faq["category"],
            "confidence": confidence,
            "matched_question": best_faq["question"],
            "faq_id": best_faq["id"],
            "source": best_faq.get("source", "Official REC Document"),
            "last_updated": best_faq.get("last_updated", date.today().isoformat()),
            "suggestions": followups,
            "unanswered": False,
            "privacy_warning": False,
            "sanitized_query": privacy["sanitized_text"],
            "embedding_mode": self.embedder.mode,
        }
