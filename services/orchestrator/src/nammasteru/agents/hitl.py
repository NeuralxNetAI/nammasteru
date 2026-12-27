"""Layer 2: Human-In-The-Loop (HITL) Validation Gate before rendering."""

from __future__ import annotations

from datetime import datetime, timezone

from nammasteru.domain.scripting import HITLDecisionRequest, LessonScript, ScriptStatus
from nammasteru.infra.database import SQLiteStore


class HITLValidationGate:
    """Manages teacher/parent review, edits, and approval before Stage 2 rendering."""

    def __init__(self, store: SQLiteStore) -> None:
        self.store = store

    def submit_for_review(self, script: LessonScript) -> LessonScript:
        script.status = ScriptStatus.PENDING_HITL
        script.updated_at = datetime.now(timezone.utc)
        self.store.save_script(script)
        self.store.record_hitl_audit(script.script_id, "system", "submitted_for_hitl", None)
        return script

    def apply_decision(
        self,
        script_id: str,
        decision: HITLDecisionRequest,
        reviewer_sub: str,
    ) -> LessonScript:
        script = self.store.get_script(script_id)
        if script is None:
            raise KeyError(f"Script '{script_id}' not found.")

        if decision.edited_exam_summary_30s:
            script.exam_summary_30s = decision.edited_exam_summary_30s

        script.status = ScriptStatus.APPROVED if decision.approved else ScriptStatus.REJECTED
        script.reviewer_notes = decision.reviewer_notes
        script.updated_at = datetime.now(timezone.utc)
        self.store.save_script(script)

        action = "approved" if decision.approved else "rejected"
        self.store.record_hitl_audit(script_id, reviewer_sub, action, decision.reviewer_notes)
        return script
