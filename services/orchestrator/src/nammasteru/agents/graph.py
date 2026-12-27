"""Layer 2: LangGraph DAG Coordinator for Stage 1 Content & Scripting."""

from __future__ import annotations

from langgraph.graph import END, START, StateGraph

from nammasteru.agents.hitl import HITLValidationGate
from nammasteru.agents.scripting import PedagogicalScriptingAgent
from nammasteru.agents.state import ScriptingGraphState
from nammasteru.domain.curriculum import GradeBand
from nammasteru.domain.scripting import LessonScript, ScriptTier
from nammasteru.infra.database import SQLiteStore
from nammasteru.infra.llm_client import LLMClient
from nammasteru.infra.vector_store import CurriculumVectorStore


class ScriptingOrchestrator:
    """LangGraph DAG: RAG Retrieval -> Scripting -> Self-Correction -> HITL Gate."""

    def __init__(
        self,
        store: SQLiteStore,
        vector_store: CurriculumVectorStore,
        llm_client: LLMClient,
    ) -> None:
        self.store = store
        self.vector_store = vector_store
        self.scripting_agent = PedagogicalScriptingAgent(llm_client)
        self.hitl_gate = HITLValidationGate(store)
        self._graph = self._build_graph()

    def _build_graph(self):
        builder = StateGraph(ScriptingGraphState)
        builder.add_node("retrieve_context", self._node_retrieve_context)
        builder.add_node("generate_script", self._node_generate_script)
        builder.add_node("validate_script", self._node_validate_script)
        builder.add_node("submit_hitl", self._node_submit_hitl)

        builder.add_edge(START, "retrieve_context")
        builder.add_edge("retrieve_context", "generate_script")
        builder.add_edge("generate_script", "validate_script")
        builder.add_conditional_edges(
            "validate_script",
            self._route_after_validation,
            {
                "retry": "generate_script",
                "hitl": "submit_hitl",
            },
        )
        builder.add_edge("submit_hitl", END)
        return builder.compile()

    def _node_retrieve_context(self, state: ScriptingGraphState) -> dict:
        topic_id = state["topic_id"]
        title = state["title"]
        chunks = state.get("context_chunks") or self.vector_store.query_topic(title, topic_id=topic_id)
        formulas = list(state.get("latex_formulas") or [])
        if not formulas:
            for doc in self.store.list_documents():
                if doc.topic_id == topic_id:
                    for chunk in doc.chunks:
                        formulas.extend(chunk.latex_formulas)
        return {"context_chunks": chunks, "latex_formulas": formulas, "retry_count": 0}

    def _node_generate_script(self, state: ScriptingGraphState) -> dict:
        errors = state.get("validation_errors") or []
        feedback = "; ".join(errors) if errors else None
        script = self.scripting_agent.generate_script(
            topic_id=state["topic_id"],
            title=state["title"],
            grade_band=state["grade_band"],
            tier=state["tier"],
            context_chunks=state.get("context_chunks") or [],
            latex_formulas=state.get("latex_formulas") or [],
            feedback=feedback,
        )
        return {"script": script, "retry_count": state.get("retry_count", 0) + 1}

    def _node_validate_script(self, state: ScriptingGraphState) -> dict:
        script = state["script"]
        assert script is not None
        passed, errors, warnings = self.scripting_agent.validate_script(script)
        script.safety_warnings = warnings
        return {"script": script, "safety_passed": passed, "validation_errors": errors}

    def _route_after_validation(self, state: ScriptingGraphState) -> str:
        if not state.get("safety_passed") and state.get("retry_count", 0) < 2:
            return "retry"
        return "hitl"

    def _node_submit_hitl(self, state: ScriptingGraphState) -> dict:
        script = state["script"]
        assert script is not None
        if not state.get("safety_passed"):
            errors = state.get("validation_errors") or []
            script.safety_warnings = [*script.safety_warnings, *errors]
        submitted = self.hitl_gate.submit_for_review(script)
        return {"script": submitted}

    def run(
        self,
        *,
        topic_id: str,
        title: str,
        grade_band: GradeBand = GradeBand.AGES_5_7,
        tier: ScriptTier = ScriptTier.TIER_B_STANDARD,
    ) -> LessonScript:
        """Execute the LangGraph DAG and return the HITL-queued LessonScript."""
        final_state = self._graph.invoke(
            {
                "topic_id": topic_id,
                "title": title,
                "grade_band": grade_band,
                "tier": tier,
            }
        )
        script = final_state["script"]
        assert script is not None
        return script
