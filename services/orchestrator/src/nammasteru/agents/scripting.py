"""Layer 2: Pedagogical Scripting Agent with self-correction & child-safety checks."""

from __future__ import annotations

import uuid

from nammasteru.domain.curriculum import GradeBand
from nammasteru.domain.scripting import LessonScript, ScriptStatus, ScriptTier
from nammasteru.infra.llm_client import LLMClient
from nammasteru.security.safety_guard import check_child_safety
from nammasteru.security.sanitizer import validate_latex_syntax


class PedagogicalScriptingAgent:
    """Generates Tier A/B/C mascot-driven scripts for Ages 5-10."""

    def __init__(self, llm_client: LLMClient) -> None:
        self.llm_client = llm_client

    def generate_script(
        self,
        *,
        topic_id: str,
        title: str,
        grade_band: GradeBand,
        tier: ScriptTier,
        context_chunks: list[str],
        latex_formulas: list[str],
        feedback: str | None = None,
    ) -> LessonScript:
        raw = self.llm_client.generate_script_json(
            topic_id=topic_id,
            title=title,
            grade_band=grade_band,
            tier=tier,
            context_chunks=context_chunks,
            latex_formulas=latex_formulas,
            feedback=feedback,
        )
        return LessonScript(
            script_id=f"scr-{uuid.uuid4().hex[:10]}",
            topic_id=topic_id,
            title=title,
            grade_band=grade_band,
            tier=tier,
            status=ScriptStatus.DRAFT,
            comedic_hook=raw["comedic_hook"],
            syllabus_analogy=raw["syllabus_analogy"],
            exam_summary_30s=raw["exam_summary_30s"],
            scenes=raw["scenes"],
        )

    def validate_script(self, script: LessonScript) -> tuple[bool, list[str], list[str]]:
        """Run child-safety and LaTeX syntax checks (Agentic Self-Correction gate)."""
        errors: list[str] = []
        texts = [script.comedic_hook, script.syllabus_analogy, script.exam_summary_30s]
        for scene in script.scenes:
            texts.append(scene.heading)
            texts.append(scene.visual_cue)
            texts.extend(line.text for line in scene.dialogue)
            for expr in scene.latex_expressions:
                if not validate_latex_syntax(expr):
                    errors.append(f"Invalid LaTeX syntax in scene {scene.scene_number}: {expr}")

        safety = check_child_safety(texts)
        if not safety.passed:
            errors.extend(safety.violations)

        return len(errors) == 0, errors, safety.warnings
