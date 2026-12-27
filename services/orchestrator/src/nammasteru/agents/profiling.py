"""Student Profile Engine & Mastery Matrix Pacing Controller."""

from __future__ import annotations

from datetime import datetime, timezone

from nammasteru.domain.curriculum import GradeBand
from nammasteru.domain.profiling import PacingDecision, StudentProfile, TopicMastery
from nammasteru.domain.scripting import ScriptTier
from nammasteru.infra.database import SQLiteStore


class MasteryPacingController:
    """Routes students to Tier A (Analogy), Tier B (Standard), or Tier C (Quick Revision)."""

    def __init__(self, store: SQLiteStore) -> None:
        self.store = store

    def get_or_create_profile(
        self,
        student_id: str,
        nickname: str = "Explorer",
        grade_band: GradeBand = GradeBand.AGES_5_7,
    ) -> StudentProfile:
        existing = self.store.get_profile(student_id)
        if existing:
            return existing
        profile = StudentProfile(student_id=student_id, nickname=nickname, grade_band=grade_band)
        self.store.save_profile(profile)
        return profile

    def decide_tier(self, student_id: str, topic_id: str) -> PacingDecision:
        """Select Tier A/B/C based on topic mastery score."""
        profile = self.get_or_create_profile(student_id)
        mastery = profile.mastery_by_topic.get(topic_id)
        if mastery is None:
            return PacingDecision(
                student_id=student_id,
                topic_id=topic_id,
                recommended_tier=ScriptTier.TIER_B_STANDARD,
                rationale="New topic for student; starting with Tier B (Standard).",
            )
        if mastery.mastery_score < 0.45:
            return PacingDecision(
                student_id=student_id,
                topic_id=topic_id,
                recommended_tier=ScriptTier.TIER_A_ANALOGY,
                rationale=f"Mastery {mastery.mastery_score:.2f} < 0.45; routing to Tier A (Analogy).",
            )
        if mastery.mastery_score >= 0.80:
            return PacingDecision(
                student_id=student_id,
                topic_id=topic_id,
                recommended_tier=ScriptTier.TIER_C_QUICK_REVISION,
                rationale=f"Mastery {mastery.mastery_score:.2f} >= 0.80; routing to Tier C (Quick Revision).",
            )
        return PacingDecision(
            student_id=student_id,
            topic_id=topic_id,
            recommended_tier=ScriptTier.TIER_B_STANDARD,
            rationale=f"Mastery {mastery.mastery_score:.2f} in standard band; routing to Tier B (Standard).",
        )

    def update_mastery(self, student_id: str, topic_id: str, score_delta: float) -> StudentProfile:
        """Update mastery score clamped to [0.0, 1.0] and persist."""
        profile = self.get_or_create_profile(student_id)
        current = profile.mastery_by_topic.get(topic_id, TopicMastery(topic_id=topic_id))
        new_score = max(0.0, min(1.0, current.mastery_score + score_delta))
        decision = self.decide_tier(student_id, topic_id)
        profile.mastery_by_topic[topic_id] = TopicMastery(
            topic_id=topic_id,
            mastery_score=new_score,
            attempts=current.attempts + 1,
            last_tier=decision.recommended_tier,
            updated_at=datetime.now(timezone.utc),
        )
        self.store.save_profile(profile)
        return profile
