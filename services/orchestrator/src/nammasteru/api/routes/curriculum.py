"""Teacher/Admin curriculum upload and listing routes."""

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile, status

from nammasteru.api.deps import AppContainer, get_container, require_teacher_or_admin
from nammasteru.domain.curriculum import CurriculumDocument, GradeBand
from nammasteru.security.auth import TokenPayload
from nammasteru.security.sanitizer import SecurityValidationError, validate_upload_bytes

router = APIRouter(prefix="/curriculum", tags=["curriculum"])


@router.post("/ingest", response_model=CurriculumDocument, status_code=status.HTTP_201_CREATED)
async def ingest_curriculum(
    topic_id: str = Form(...),
    title: str = Form(...),
    subject: str = Form(...),
    grade_band: GradeBand = Form(GradeBand.AGES_5_7),
    file: UploadFile = File(...),
    _teacher: TokenPayload = Depends(require_teacher_or_admin),
    container: AppContainer = Depends(get_container),
) -> CurriculumDocument:
    raw = await file.read()
    max_bytes = container.settings.max_upload_mb * 1024 * 1024
    try:
        safe_name = validate_upload_bytes(raw, file.filename or "upload.txt", max_bytes=max_bytes)
    except SecurityValidationError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc

    return container.ingestion_agent.ingest_bytes(
        content=raw,
        filename=safe_name,
        topic_id=topic_id,
        title=title,
        subject=subject,
        grade_band=grade_band,
    )


@router.get("", response_model=list[CurriculumDocument])
def list_curriculum(
    _teacher: TokenPayload = Depends(require_teacher_or_admin),
    container: AppContainer = Depends(get_container),
) -> list[CurriculumDocument]:
    return container.store.list_documents()
