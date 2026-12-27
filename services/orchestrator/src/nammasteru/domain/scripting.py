"""Domain models for Layer 2 Pedagogical Scripting & HITL Validation Gate."""

from __future__ import annotations

from datetime import datetime, timezone
from enum import StrEnum

from pydantic import BaseModel, Field

from nammasteru.domain.curriculum import GradeBand


class ScriptTier(StrEnum):
    """Dynamic routing tiers from the Mastery Matrix & Pacing Controller."""

    TIER_A_ANALOGY = "tier_a_analogy"
    TIER_B_STANDARD = "tier_b_standard"
    TIER_C_QUICK_REVISION = "tier_c_quick_revision"


class ScriptStatus(StrEnum):
    """HITL lifecycle state for a generated lesson script."""

    DRAFT = "draft"
    PENDING_HITL = "pending_hitl"
    APPROVED = "approved"
    REJECTED = "rejected"


class EmotionTag(StrEnum):
    """Mascot emotion cues for Stage 2 Rive & Lip-Sync agents."""

    HAPPY = "happy"
    CURIOUS = "curious"
    EXCITED = "excited"
    ENCOURAGING = "encouraging"
    THOUGHTFUL = "thoughtful"
    CELEBRATING = "celebrating"


class DialogueLine(BaseModel):
    """Single mascot or narrator line."""

    speaker: str = Field(min_length=1, max_length=64)
    text: str = Field(min_length=1, max_length=500)
    emotion: EmotionTag = EmotionTag.HAPPY


class SceneBlock(BaseModel):
    """Modular animated scene unit."""

    scene_number: int = Field(ge=1)
    heading: str = Field(min_length=1, max_length=120)
    duration_sec: int = Field(ge=5, le=180)
    visual_cue: str = Field(min_length=1, max_length=500)
    latex_expressions: list[str] = Field(default_factory=list)
    dialogue: list[DialogueLine] = Field(min_length=1)


class LessonScript(BaseModel):
    """Canonical Stage 1 output contract consumed by HITL and Stage 2 renderers."""

    script_id: str
    topic_id: str
    title: str
    grade_band: GradeBand
    tier: ScriptTier
    status: ScriptStatus = ScriptStatus.DRAFT
    comedic_hook: str = Field(min_length=1, max_length=400)
    syllabus_analogy: str = Field(min_length=1, max_length=600)
    exam_summary_30s: str = Field(min_length=1, max_length=500)
    scenes: list[SceneBlock] = Field(min_length=1)
    safety_warnings: list[str] = Field(default_factory=list)
    reviewer_notes: str | None = None
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    updated_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


class HITLDecisionRequest(BaseModel):
    """Teacher/Admin approval or rejection payload at the HITL Validation Gate."""

    approved: bool
    reviewer_notes: str | None = Field(default=None, max_length=500)
    edited_exam_summary_30s: str | None = Field(default=None, max_length=500)
