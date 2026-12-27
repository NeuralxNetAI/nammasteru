"""Tests for LangGraph Scripting DAG, Self-Correction, Tier A/B/C, and HITL Gate."""

from pathlib import Path

from nammasteru.agents.graph import ScriptingOrchestrator
from nammasteru.agents.hitl import HITLValidationGate
from nammasteru.agents.ingestion import CurriculumIngestionAgent
from nammasteru.agents.profiling import MasteryPacingController
from nammasteru.domain.curriculum import GradeBand
from nammasteru.domain.scripting import HITLDecisionRequest, ScriptStatus, ScriptTier
from nammasteru.infra.database import SQLiteStore
from nammasteru.infra.llm_client import MockLocalLLMClient
from nammasteru.infra.vector_store import CurriculumVectorStore


def test_langgraph_dag_tier_routing_and_hitl_lifecycle(tmp_path: Path) -> None:
    store = SQLiteStore(tmp_path / "test.db")
    vector_store = CurriculumVectorStore(tmp_path / "chroma")
    ingestion = CurriculumIngestionAgent(store=store, vector_store=vector_store)
    ingestion.ingest_bytes(
        content=b"Addition means putting groups together: $2 + 3 = 5$.",
        filename="addition.txt",
        topic_id="math-add-01",
        title="Counting Together",
        subject="Mathematics",
        grade_band=GradeBand.AGES_5_7,
    )

    pacing = MasteryPacingController(store=store)
    pacing.update_mastery("student-1", "math-add-01", score_delta=-0.2)
    decision = pacing.decide_tier("student-1", "math-add-01")
    assert decision.recommended_tier == ScriptTier.TIER_A_ANALOGY

    orchestrator = ScriptingOrchestrator(
        store=store,
        vector_store=vector_store,
        llm_client=MockLocalLLMClient(),
    )
    script = orchestrator.run(
        topic_id="math-add-01",
        title="Counting Together",
        grade_band=GradeBand.AGES_5_7,
        tier=decision.recommended_tier,
    )

    assert script.status == ScriptStatus.PENDING_HITL
    assert script.tier == ScriptTier.TIER_A_ANALOGY
    assert len(script.scenes) >= 1

    hitl = HITLValidationGate(store=store)
    approved = hitl.apply_decision(
        script.script_id,
        HITLDecisionRequest(approved=True, reviewer_notes="Looks great for Grade 1!"),
        reviewer_sub="teacher-local",
    )
    assert approved.status == ScriptStatus.APPROVED
    audit = store.list_hitl_audit(script.script_id)
    assert [a["action"] for a in audit] == ["submitted_for_hitl", "approved"]
