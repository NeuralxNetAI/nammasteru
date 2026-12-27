"""Stage 2 Adaptive Assessment Routes."""

from fastapi import APIRouter, Depends, HTTPException, status

from nammasteru.api.deps import AppContainer, get_container, get_current_user
from nammasteru.domain.assessment import AssessmentPack, AssessmentResult, AssessmentSubmission
from nammasteru.domain.scripting import ScriptStatus
from nammasteru.security.auth import TokenPayload

router = APIRouter(prefix="/assessments", tags=["assessments"])


@router.get("/{script_id}", response_model=AssessmentPack)
def get_or_create_assessment(
    script_id: str,
    _user: TokenPayload = Depends(get_current_user),
    container: AppContainer = Depends(get_container),
) -> AssessmentPack:
    existing = container.store.get_assessment_pack(script_id)
    if existing is not None:
        return existing
    script = container.store.get_script(script_id)
    if script is None or script.status != ScriptStatus.APPROVED:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Approved script not found.")
    pack = container.assessment_agent.generate_quiz(script)
    container.store.save_assessment_pack(pack)
    return pack


@router.post("/{script_id}/submit", response_model=AssessmentResult)
def submit_assessment(
    script_id: str,
    submission: AssessmentSubmission,
    _user: TokenPayload = Depends(get_current_user),
    container: AppContainer = Depends(get_container),
) -> AssessmentResult:
    pack = container.store.get_assessment_pack(script_id)
    if pack is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Assessment not found.")
    return container.assessment_agent.grade_submission(pack, submission)
