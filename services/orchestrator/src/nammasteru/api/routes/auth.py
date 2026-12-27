"""Local PIN authentication for Teacher/Admin & pseudonymous Student sessions."""

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field

from nammasteru.api.deps import AppContainer, get_container
from nammasteru.security.auth import Role, create_session_token, verify_pin

router = APIRouter(prefix="/auth", tags=["auth"])


class TeacherLoginRequest(BaseModel):
    pin: str = Field(min_length=4, max_length=12)
    teacher_id: str = Field(default="teacher-local", min_length=1, max_length=40)


class StudentSessionRequest(BaseModel):
    student_id: str = Field(min_length=1, max_length=40)


@router.post("/teacher/login")
def teacher_login(body: TeacherLoginRequest, container: AppContainer = Depends(get_container)) -> dict:
    if not verify_pin(body.pin, container.teacher_pin_hash):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid teacher PIN.")
    token = create_session_token(
        sub=body.teacher_id,
        role=Role.TEACHER,
        secret_key=container.settings.secret_key,
        ttl_seconds=container.settings.session_ttl_seconds,
    )
    return {"access_token": token, "token_type": "bearer", "role": Role.TEACHER.value}


@router.post("/student/session")
def student_session(body: StudentSessionRequest, container: AppContainer = Depends(get_container)) -> dict:
    token = create_session_token(
        sub=body.student_id,
        role=Role.STUDENT,
        secret_key=container.settings.secret_key,
        ttl_seconds=container.settings.session_ttl_seconds,
    )
    return {"access_token": token, "token_type": "bearer", "role": Role.STUDENT.value}
