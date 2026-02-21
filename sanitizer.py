"""
Doom AI Assistant - Input Sanitizer
Removes sensitive PII from text before sending to external APIs.
This is a core security feature making Doom the safest AI assistant.
"""

import re
import logging

logger = logging.getLogger("doom.sanitizer")


class InputSanitizer:
    """Sanitizes user input by removing personally identifiable information."""

    # Regex patterns for common PII
    PATTERNS = {
        "email": r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b",
        "phone": r"\b(?:\+?\d{1,3}[-.\s]?)?\(?\d{2,4}\)?[-.\s]?\d{3,4}[-.\s]?\d{3,4}\b",
        "credit_card": r"\b(?:\d{4}[-\s]?){3}\d{4}\b",
        "ip_address": r"\b(?:\d{1,3}\.){3}\d{1,3}\b",
        "aadhaar": r"\b\d{4}[\s-]?\d{4}[\s-]?\d{4}\b",
        "pan_card": r"\b[A-Z]{5}\d{4}[A-Z]\b",
        "ssn": r"\b\d{3}-\d{2}-\d{4}\b",
        "password_mention": r"(?i)\b(?:password|passwd|pwd)\s*(?:is|=|:)\s*\S+",
        "api_key_mention": r"(?i)\b(?:api[_\s]?key|secret[_\s]?key|token)\s*(?:is|=|:)\s*\S+",
    }

    # Sensitive keywords that should trigger a warning
    SENSITIVE_KEYWORDS = [
        "password", "passwd", "secret", "private key", "bank account",
        "credit card", "social security", "aadhaar", "passport number",
    ]

    def __init__(self):
        self.compiled_patterns = {
            name: re.compile(pattern)
            for name, pattern in self.PATTERNS.items()
        }

    def sanitize(self, text: str) -> dict:
        """
        Sanitize text by removing PII patterns.

        Returns dict with:
            - cleaned_text: sanitized text
            - redacted_count: number of items redacted
            - warnings: list of warning messages
        """
        cleaned = text
        redacted_count = 0
        warnings = []

        # Check for sensitive keywords first
        text_lower = text.lower()
        for keyword in self.SENSITIVE_KEYWORDS:
            if keyword in text_lower:
                warnings.append(
                    f"Sensitive keyword detected: '{keyword}'. "
                    "Content has been sanitized for your protection."
                )

        # Apply regex redactions
        for name, pattern in self.compiled_patterns.items():
            matches = pattern.findall(cleaned)
            if matches:
                redacted_count += len(matches)
                replacement = f"[{name.upper()}_REDACTED]"
                cleaned = pattern.sub(replacement, cleaned)
                logger.info(
                    "Redacted %d instance(s) of %s", len(matches), name
                )

        return {
            "cleaned_text": cleaned,
            "redacted_count": redacted_count,
            "warnings": warnings,
        }

    def has_sensitive_content(self, text: str) -> bool:
        """Quick check if text contains any sensitive patterns."""
        for pattern in self.compiled_patterns.values():
            if pattern.search(text):
                return True
        return False
