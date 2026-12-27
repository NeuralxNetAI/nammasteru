"""Layer 2 Scripting & HITL Validation Gate endpoints."""

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field

from nammasteru.api.deps import AppContainer, get_container, get_current_user, require_teacher_or_admin
from nammasteru.domain.curriculum import GradeBand
from nammasteru.domain.scripting import HITLDecisionRequest, LessonScript, ScriptStatus, ScriptTier
from nammasteru.security.auth import Role, TokenPayload

router = APIRouter(prefix="/scripts", tags=["scripts"])


class GenerateScriptRequest(BaseModel):
    topic_id: str = Field(min_length=1, max_length=80)
    title: str = Field(min_length=1, max_length=160)
    grade_band: GradeBand = GradeBand.AGES_5_7
    tier: ScriptTier | None = None
    student_id: str | None = None


@router.post("/generate", response_model=LessonScript, status_code=status.HTTP_201_CREATED)
def generate_script(
    body: GenerateScriptRequest,
    _teacher: TokenPayload = Depends(require_teacher_or_admin),
    container: AppContainer = Depends(get_container),
) -> LessonScript:
    tier = body.tier
    if tier is None:
        if body.student_id:
            tier = container.pacing_controller.decide_tier(body.student_id, body.topic_id).recommended_tier
        else:
            tier = ScriptTier.TIER_B_STANDARD

    return container.orchestrator.run(
        topic_id=body.topic_id,
        title=body.title,
        grade_band=body.grade_band,
        tier=tier,
    )


@router.post("/{script_id}/hitl", response_model=LessonScript)
def hitl_review(
    script_id: str,
    decision: HITLDecisionRequest,
    teacher: TokenPayload = Depends(require_teacher_or_admin),
    container: AppContainer = Depends(get_container),
) -> LessonScript:
    try:
        return container.hitl_gate.apply_decision(script_id, decision, reviewer_sub=teacher.sub)
    except KeyError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc


@router.get("", response_model=list[LessonScript])
def list_scripts(
    topic_id: str | None = None,
    user: TokenPayload = Depends(get_current_user),
    container: AppContainer = Depends(get_container),
) -> list[LessonScript]:
    scripts = container.store.list_scripts(topic_id=topic_id)
    if user.role == Role.STUDENT:
        return [s for s in scripts if s.status == ScriptStatus.APPROVED]
    return scripts
