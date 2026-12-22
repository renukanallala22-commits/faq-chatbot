"""Privacy Guard for REC Buddy.

Limitation #4 Solution:
- Never ask for or store personal details like Aadhaar, phone numbers,
  emails, OTPs, passwords, PAN cards, or bank/card numbers.
- Beginner-friendly regex checks that redact sensitive data BEFORE anything
  is passed to analytics or written to disk.
"""

from __future__ import annotations

import re
from typing import Any

# Regex patterns for sensitive personal information
PATTERNS: list[tuple[str, re.Pattern[str]]] = [
    ("Aadhaar Number", re.compile(r"\b\d{4}[\s-]?\d{4}[\s-]?\d{4}\b")),
    ("PAN Card", re.compile(r"\b[A-Z]{5}\d{4}[A-Z]\b", re.IGNORECASE)),
    ("Email Address", re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b")),
    ("Phone Number", re.compile(r"(?:\+91[\s-]?)?\b[6-9]\d{9}\b")),
    ("Password / OTP", re.compile(r"\b(password|passwd|pwd|otp|pin)\s*(is|=|:)\s*\S+", re.IGNORECASE)),
    ("Roll Number", re.compile(r"\b(roll\s*(no|number)|hall\s*ticket)\s*(is|=|:)?\s*[A-Za-z0-9]{6,12}\b", re.IGNORECASE)),
]

SENSITIVE_KEYWORDS = ("my aadhaar", "my aadhar", "my password", "my otp", "my pin", "bank account", "cvv", "debit card", "credit card")


def check_and_sanitize(text: str) -> dict[str, Any]:
    """Check if a student's message contains private/personal information.

    Returns:
        {
            "has_pii": bool,
            "detected_types": list[str],
            "sanitized_text": str   # Safe version with PII replaced
        }
    """
    detected: list[str] = []
    sanitized = text

    for label, pattern in PATTERNS:
        if pattern.search(sanitized):
            detected.append(label)
            sanitized = pattern.sub(f"[REDACTED {label.upper()}]", sanitized)

    lower = text.lower()
    if any(kw in lower for kw in SENSITIVE_KEYWORDS) and not detected:
        detected.append("Personal / Sensitive Detail")
        sanitized = "[REDACTED - PERSONAL DETAIL]"

    return {
        "has_pii": len(detected) > 0,
        "detected_types": detected,
        "sanitized_text": sanitized,
    }
