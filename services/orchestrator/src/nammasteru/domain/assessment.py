"""Stage 2 Domain Models: Adaptive Assessment Agent."""

from __future__ import annotations

from datetime import datetime, timezone

from pydantic import BaseModel, Field

from nammasteru.domain.scripting import ScriptTier


class QuizQuestion(BaseModel):
    """Single age-appropriate multiple-choice question."""

    question_id: str
    prompt: str
    options: list[str] = Field(min_length=2, max_length=4)
    correct_index: int = Field(ge=0)
    encouraging_hint: str


class AssessmentPack(BaseModel):
    """Quiz generated from an approved LessonScript."""

    assessment_id: str
    script_id: str
    topic_id: str
    questions: list[QuizQuestion] = Field(min_length=1)
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


class AssessmentSubmission(BaseModel):
    """Student answers for an AssessmentPack."""

    student_id: str = Field(min_length=1, max_length=40)
    answers: dict[str, int]


class AssessmentResult(BaseModel):
    """Graded result + updated Mastery Matrix routing decision."""

    student_id: str
    topic_id: str
    correct_count: int
    total_questions: int
    score: float = Field(ge=0.0, le=1.0)
    feedback: str
    next_recommended_tier: ScriptTier
