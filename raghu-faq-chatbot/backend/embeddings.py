"""Sentence-Embedding Semantic Matcher for REC Buddy (Beginner-Friendly & Multilingual).

Limitation #3 Solution:
- Matches MEANING instead of only exact words.
- Supports English, Telugu script, mixed Telugu-English (Tenglish), and Hindi hints.

How it works (Dual Mode):
1. NEURAL MODE (optional, best accuracy):
   If you install `sentence-transformers` (`pip install -r requirements.txt`),
   this automatically uses `paraphrase-multilingual-MiniLM-L12-v2` which creates
   real neural sentence embeddings for Telugu, Hindi, English, and Tenglish!
2. BUILT-IN MODE (zero installs, works right away!):
   Uses a pure-Python Multilingual Concept + Word/Character-Ngram Dense Embedding
   vector with cosine similarity. No pip packages or internet needed!
"""

from __future__ import annotations

import hashlib
import math
import re
from collections import Counter
from typing import Any

# Try optional neural sentence-transformers model first
try:
    from sentence_transformers import SentenceTransformer  # type: ignore

    _HAS_ST = True
except Exception:
    SentenceTransformer = None
    _HAS_ST = False

# Telugu / Tenglish / Hindi -> English concept mapping for built-in embeddings
MULTILINGUAL_MAP: dict[str, str] = {
    # Telugu script
    "ఫీజు": "fee tuition",
    "ఫీజులు": "fees tuition",
    "ఎంత": "how much amount cost",
    "బస్సు": "bus transport",
    "బస్": "bus transport",
    "ఎప్పుడు": "when timing schedule",
    "ఎక్కడ": "where location address",
    "హాస్టల్": "hostel room stay",
    "ప్లేస్మెంట్": "placement job salary",
    "ఉద్యోగం": "placement job",
    "అడ్మిషన్": "admission join apply",
    "ప్రవేశం": "admission join apply",
    "స్కాలర్షిప్": "scholarship waiver",
    "లైబ్రరీ": "library books",
    "కోర్సులు": "courses branches",
    "కోర్స్": "course branch",
    "నంబర్": "phone contact number",
    "పరీక్ష": "exam results",
    "క్యాంటీన్": "canteen cafeteria food",
    "ఫుడ్": "food mess canteen",
    "భోజనం": "food mess hostel",
    "వివరములు": "details info",
    "తెలుగు": "telugu language",
    # Tenglish (Romanized Telugu)
    "entha": "how much amount fee",
    "enta": "how much amount fee",
    "eppudu": "when timing schedule",
    "epudu": "when timing schedule",
    "ekkada": "where location address",
    "ekada": "where location address",
    "ela": "how process",
    "enti": "what",
    "unda": "available yes",
    "unnaya": "available list",
    "unnai": "available list",
    "undi": "available location",
    "kavali": "need required documents",
    "karchu": "fee cost tuition",
    "kattali": "pay payment fee",
    "vasthundi": "comes timing package",
    "vastundi": "comes timing package",
    "cheppandi": "tell contact",
    "chudali": "check portal results",
    "teskovali": "apply get admission",
    "avvadam": "join admission",
    "avvocha": "can join eligible",
    "adugocha": "can ask",
    "artham": "understand",
    "btech": "btech course",
    "feelu": "fee tuition",
    "fess": "fee tuition",
    "placemnt": "placement job",
    "hostl": "hostel room",
    "udhyogam": "placement job",
    "bhavanam": "hostel",
    "pustakalu": "library books",
    # Common Hindi hints
    "kitna": "how much amount fee",
    "kitni": "how much amount fee",
    "kaha": "where location address",
    "kahan": "where location address",
    "kab": "when timing",
    "kaise": "how process",
    "hai": "is available",
    "chahiye": "need required",
    "paisa": "fee cost",
    "naukri": "placement job",
    "kamra": "hostel room",
    # English synonyms -> shared meaning concepts
    "tuition": "fee cost amount",
    "cost": "fee amount",
    "price": "fee amount",
    "salary": "placement package ctc lpa",
    "ctc": "placement package salary lpa",
    "lpa": "placement package salary",
    "package": "placement salary ctc lpa",
    "jobs": "placement recruiter company",
    "job": "placement recruiter company",
    "companies": "placement recruiter",
    "recruiters": "placement company",
    "dorm": "hostel room stay",
    "accommodation": "hostel room stay",
    "stay": "hostel room",
    "mess": "food meals hostel",
    "shuttle": "bus transport route",
    "route": "bus transport",
    "routes": "bus transport",
    "branches": "courses departments",
    "branch": "course department",
    "dept": "department course",
    "programs": "courses branches",
    "degrees": "courses programs",
    "apply": "admission join",
    "enroll": "admission join",
    "joining": "admission join",
    "eamcet": "admission eapcet rank",
    "eapcet": "admission eamcet rank",
    "waiver": "scholarship merit",
    "reimbursement": "scholarship government fee",
    "jvd": "scholarship reimbursement government",
    "wifi": "internet wifi campus",
    "internet": "wifi campus",
    "cafeteria": "canteen food",
    "phone": "contact number call",
    "mobile": "contact number call",
    "mail": "email contact",
    "url": "website link",
    "portal": "website link",
    "address": "location where pincode",
    "directions": "location address map",
    "aadhar": "aadhaar privacy personal",
    "aadhaar": "aadhaar privacy personal",
    "password": "password privacy personal",
    "otp": "otp privacy personal",
    "safe": "privacy security",
    "curfew": "hostel timing rules",
    "outing": "hostel timing rules",
    "syllabus": "exam syllabus academic",
    "timetable": "exam timetable schedule",
    "marks": "exam results",
    "tc": "transfer certificate bonafide",
    "bonafide": "certificate office bonafide",
    "freshers": "first year",
}

STOPWORDS = {
    "a", "an", "the", "is", "are", "was", "were", "am", "be", "to", "of", "in",
    "on", "at", "for", "from", "with", "and", "or", "can", "i", "me", "my", "do",
    "does", "did", "we", "you", "your", "it", "this", "that", "please", "pls",
    "lo", "ki", "ni", "na", "aa", "raghu", "engineering", "college", "rec",
}

EMBED_DIM = 256


def preprocess_for_embedding(text: str) -> str:
    """Translate known Telugu/Tenglish/Hindi words & synonyms to shared concepts."""
    text_clean = text.lower()
    # Replace Telugu script words directly
    for key, mapped in MULTILINGUAL_MAP.items():
        if not key.isascii() and key in text_clean:
            text_clean += f" {mapped}"

    # Split ASCII + non-ASCII tokens
    words = re.findall(r"[a-z0-9+]+|[^\s\w]+|[\u0c00-\u0c7f]+", text_clean)
    expanded: list[str] = []
    for w in words:
        if w in STOPWORDS:
            continue
        expanded.append(w)
        if w in MULTILINGUAL_MAP:
            expanded.extend(MULTILINGUAL_MAP[w].split())
    return " ".join(expanded)


def _hash_bucket(feature: str) -> tuple[int, float]:
    """Deterministic signed hashing trick for dense vector embeddings."""
    h = int(hashlib.blake2b(feature.encode("utf-8"), digest_size=4).hexdigest(), 16)
    idx = h % EMBED_DIM
    sign = 1.0 if ((h >> 16) & 1) == 0 else -1.0
    return idx, sign


def _builtin_embed(text: str) -> list[float]:
    """Create a 256-dim L2-normalized semantic vector using concepts + char n-grams."""
    processed = preprocess_for_embedding(text)
    words = processed.split()
    vec = [0.0] * EMBED_DIM

    counts = Counter(words)
    for w, c in counts.items():
        weight = 1.0 + math.log(c)
        # Word feature (higher weight)
        idx, sign = _hash_bucket(f"w:{w}")
        vec[idx] += sign * weight * 2.2
        # Character 3-grams and 4-grams (handles spelling mistakes & Tenglish!)
        if len(w) >= 3 and w.isascii():
            padded = f"<{w}>"
            for n in (3, 4):
                for i in range(len(padded) - n + 1):
                    ng = padded[i : i + n]
                    idx2, sign2 = _hash_bucket(f"c:{ng}")
                    vec[idx2] += sign2 * weight * 0.45

    norm = math.sqrt(sum(v * v for v in vec)) or 1.0
    return [v / norm for v in vec]


def cosine_similarity(v1: list[float], v2: list[float]) -> float:
    return sum(a * b for a, b in zip(v1, v2))


class SemanticEmbedder:
    """Wrapper that uses Sentence-Transformers when installed, else built-in embeddings."""

    def __init__(self, model_name: str = "paraphrase-multilingual-MiniLM-L12-v2") -> None:
        self.model = None
        self.mode = "Built-in Multilingual Hash Embeddings (256d)"
        if _HAS_ST and SentenceTransformer is not None:
            try:
                self.model = SentenceTransformer(model_name)
                self.mode = f"SentenceTransformer ({model_name})"
            except Exception:
                self.model = None

    def encode_many(self, texts: list[str]) -> list[list[float]]:
        if self.model is not None:
            arr = self.model.encode(texts, normalize_embeddings=True)
            return [row.tolist() for row in arr]
        return [_builtin_embed(t) for t in texts]

    def encode_one(self, text: str) -> list[float]:
        return self.encode_many([text])[0]
