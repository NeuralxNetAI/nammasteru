"""Layer 2: Shared LangGraph state for State-Preserved Multi-Agent Coordination."""

from __future__ import annotations

from typing import TypedDict

from nammasteru.domain.curriculum import GradeBand
from nammasteru.domain.scripting import LessonScript, ScriptTier


class ScriptingGraphState(TypedDict, total=False):
    """State passed across LangGraph nodes in the Stage 1 scripting DAG."""

    topic_id: str
    title: str
    grade_band: GradeBand
    tier: ScriptTier
    context_chunks: list[str]
    latex_formulas: list[str]
    script: LessonScript | None
    safety_passed: bool
    validation_errors: list[str]
    retry_count: int
