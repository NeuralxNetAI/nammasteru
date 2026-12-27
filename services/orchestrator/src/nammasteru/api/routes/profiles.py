"""Student Profile Engine & Mastery Matrix Pacing Controller routes."""

from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field

from nammasteru.api.deps import AppContainer, get_container, get_current_user
from nammasteru.domain.profiling import PacingDecision, StudentProfile
from nammasteru.security.auth import TokenPayload

router = APIRouter(prefix="/profiles", tags=["profiles"])


class MasteryUpdateRequest(BaseModel):
    topic_id: str = Field(min_length=1, max_length=80)
    score_delta: float = Field(ge=-1.0, le=1.0)


@router.get("/{student_id}/pacing/{topic_id}", response_model=PacingDecision)
def get_pacing_decision(
    student_id: str,
    topic_id: str,
    _user: TokenPayload = Depends(get_current_user),
    container: AppContainer = Depends(get_container),
) -> PacingDecision:
    return container.pacing_controller.decide_tier(student_id, topic_id)


@router.post("/{student_id}/mastery", response_model=StudentProfile)
def update_student_mastery(
    student_id: str,
    body: MasteryUpdateRequest,
    _user: TokenPayload = Depends(get_current_user),
    container: AppContainer = Depends(get_container),
) -> StudentProfile:
    return container.pacing_controller.update_mastery(student_id, body.topic_id, body.score_delta)
