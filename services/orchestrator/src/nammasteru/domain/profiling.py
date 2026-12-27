"""Domain models for Student Profile Engine & Mastery Matrix Pacing Controller."""

from __future__ import annotations

from datetime import datetime, timezone

from pydantic import BaseModel, Field

from nammasteru.domain.curriculum import GradeBand
from nammasteru.domain.scripting import ScriptTier


class TopicMastery(BaseModel):
    """Anonymized mastery score for a single syllabus topic."""

    topic_id: str
    mastery_score: float = Field(ge=0.0, le=1.0, default=0.5)
    attempts: int = Field(ge=0, default=0)
    last_tier: ScriptTier = ScriptTier.TIER_B_STANDARD
    updated_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


class StudentProfile(BaseModel):
    """Privacy-preserving local student profile (no PII: uses pseudonymous student_id)."""

    student_id: str
    nickname: str = Field(min_length=1, max_length=40)
    grade_band: GradeBand = GradeBand.AGES_5_7
    preferred_mascot: str = "owl_pip"
    mastery_by_topic: dict[str, TopicMastery] = Field(default_factory=dict)


class PacingDecision(BaseModel):
    """Output of the Mastery Matrix & Pacing Controller."""

    student_id: str
    topic_id: str
    recommended_tier: ScriptTier
    rationale: str
