"""FastAPI application dependencies, container state, and RBAC guards."""

from __future__ import annotations

from dataclasses import dataclass

from fastapi import Depends, Header, HTTPException, Request, status

from nammasteru.agents.assessment import AdaptiveAssessmentAgent
from nammasteru.agents.compositor import CompositingRenderAgent
from nammasteru.agents.graph import ScriptingOrchestrator
from nammasteru.agents.hitl import HITLValidationGate
from nammasteru.agents.ingestion import CurriculumIngestionAgent
from nammasteru.agents.profiling import MasteryPacingController
from nammasteru.config import Settings
from nammasteru.infra.database import SQLiteStore
from nammasteru.infra.llm_client import LLMClient, MockLocalLLMClient, OllamaLLMClient
from nammasteru.infra.vector_store import CurriculumVectorStore
from nammasteru.security.auth import Role, TokenPayload, hash_pin, verify_session_token


@dataclass
class AppContainer:
    """Dependency container bound to FastAPI app.state."""

    settings: Settings
    teacher_pin_hash: str
    store: SQLiteStore
    vector_store: CurriculumVectorStore
    llm_client: LLMClient
    ingestion_agent: CurriculumIngestionAgent
    orchestrator: ScriptingOrchestrator
    hitl_gate: HITLValidationGate
    pacing_controller: MasteryPacingController
    compositor: CompositingRenderAgent
    assessment_agent: AdaptiveAssessmentAgent


def build_container(settings: Settings | None = None) -> AppContainer:
    """Construct all Stage 1 services with local-only configuration."""
    cfg = settings or Settings()
    cfg.ensure_directories()
    store = SQLiteStore(cfg.sqlite_path)
    vector_store = CurriculumVectorStore(cfg.chroma_dir)
    llm_client: LLMClient = (
        OllamaLLMClient(base_url=cfg.ollama_base_url, model=cfg.ollama_model)
        if cfg.llm_provider == "ollama"
        else MockLocalLLMClient()
    )
    pacing = MasteryPacingController(store=store)
    return AppContainer(
        settings=cfg,
        teacher_pin_hash=hash_pin(cfg.teacher_pin),
        store=store,
        vector_store=vector_store,
        llm_client=llm_client,
        ingestion_agent=CurriculumIngestionAgent(store=store, vector_store=vector_store),
        orchestrator=ScriptingOrchestrator(store=store, vector_store=vector_store, llm_client=llm_client),
        hitl_gate=HITLValidationGate(store=store),
        pacing_controller=pacing,
        compositor=CompositingRenderAgent(
            assets_dir=cfg.assets_dir,
            renders_dir=cfg.renders_dir,
            models_dir=cfg.models_dir,
            kokoro_voice=cfg.kokoro_voice,
        ),
        assessment_agent=AdaptiveAssessmentAgent(pacing_controller=pacing),
    )


def get_container(request: Request) -> AppContainer:
    return request.app.state.container


def get_current_user(
    container: AppContainer = Depends(get_container),
    authorization: str | None = Header(default=None),
) -> TokenPayload:
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Missing or invalid Bearer token.",
        )
    token = authorization.removeprefix("Bearer ").strip()
    payload = verify_session_token(token, container.settings.secret_key)
    if payload is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired session token.",
        )
    return payload


def require_teacher_or_admin(user: TokenPayload = Depends(get_current_user)) -> TokenPayload:
    if user.role not in {Role.TEACHER, Role.ADMIN}:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Teacher or Admin role required for this action.",
        )
    return user
