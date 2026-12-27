"""Child-safety & age-appropriateness guardrails for Ages 5-10."""

from __future__ import annotations

import re

from pydantic import BaseModel, Field

UNSAFE_CONTENT_PATTERNS = [
    re.compile(r"\b(kill|murder|suicide|self-harm|weapon|gun|knife|drug|alcohol|gambling)\b", re.IGNORECASE),
    re.compile(r"\b(stupid|idiot|dumb|loser|hate\s+you)\b", re.IGNORECASE),
]

PII_PATTERNS = [
    re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}"),
    re.compile(r"\b\d{3}[-.\s]?\d{3}[-.\s]?\d{4}\b"),
    re.compile(r"https?://\S+", re.IGNORECASE),
]


class SafetyReport(BaseModel):
    """Result of child-safety and age-appropriateness validation."""

    passed: bool
    violations: list[str] = Field(default_factory=list)
    warnings: list[str] = Field(default_factory=list)


def check_child_safety(texts: list[str], max_avg_words_per_sentence: int = 18) -> SafetyReport:
    """Verify generated lesson content is safe, PII-free, and readable for ages 5-10."""
    violations: list[str] = []
    warnings: list[str] = []

    combined = " ".join(t.strip() for t in texts if t.strip())
    if not combined:
        return SafetyReport(passed=False, violations=["Empty script content."])

    for pattern in UNSAFE_CONTENT_PATTERNS:
        match = pattern.search(combined)
        if match:
            violations.append(f"Unsafe or age-inappropriate term detected: '{match.group(0)}'")

    for pattern in PII_PATTERNS:
        if pattern.search(combined):
            violations.append("External URL or PII pattern detected in child-facing content.")

    sentences = [s.strip() for s in re.split(r"[.!?]+", combined) if s.strip()]
    if sentences:
        avg_words = sum(len(s.split()) for s in sentences) / len(sentences)
        if avg_words > max_avg_words_per_sentence:
            warnings.append(
                f"Average sentence length ({avg_words:.1f} words) exceeds recommended {max_avg_words_per_sentence} words for ages 5-10."
            )

    return SafetyReport(passed=len(violations) == 0, violations=violations, warnings=warnings)
