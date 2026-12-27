"""End-to-end FastAPI tests verifying RBAC, curriculum upload, scripting, and HITL."""

from pathlib import Path

from fastapi.testclient import TestClient

from nammasteru.api.main import create_app
from nammasteru.config import Settings


def _make_client(tmp_path: Path) -> TestClient:
    settings = Settings(
        env="test",
        llm_provider="mock",
        data_dir=tmp_path,
        sqlite_path=tmp_path / "api_test.db",
        chroma_dir=tmp_path / "chroma",
        upload_dir=tmp_path / "uploads",
        teacher_pin="987654",
    )
    app = create_app(settings)
    return TestClient(app)


def test_end_to_end_rbac_and_hitl_workflow(tmp_path: Path) -> None:
    client = _make_client(tmp_path)

    # Health & security headers
    health = client.get("/health")
    assert health.status_code == 200
    assert health.json()["offline_only"] is True
    assert health.headers["X-Content-Type-Options"] == "nosniff"
    assert health.headers["X-Frame-Options"] == "DENY"

    # Student session cannot ingest curriculum or approve HITL
    stu_resp = client.post("/auth/student/session", json={"student_id": "kid-01"})
    assert stu_resp.status_code == 200
    stu_headers = {"Authorization": f"Bearer {stu_resp.json()['access_token']}"}

    forbidden = client.post(
        "/scripts/generate",
        json={"topic_id": "sci-1", "title": "Plant Friends"},
        headers=stu_headers,
    )
    assert forbidden.status_code == 403

    # Teacher login with PIN
    bad_login = client.post("/auth/teacher/login", json={"pin": "000000"})
    assert bad_login.status_code == 401

    login = client.post("/auth/teacher/login", json={"pin": "987654"})
    assert login.status_code == 200
    teacher_headers = {"Authorization": f"Bearer {login.json()['access_token']}"}

    # Ingest curriculum
    ingest = client.post(
        "/curriculum/ingest",
        data={"topic_id": "sci-plants", "title": "How Plants Grow", "subject": "Science", "grade_band": "ages_5_7"},
        files={"file": ("plants.md", b"Seeds need water and sunlight to grow!", "text/markdown")},
        headers=teacher_headers,
    )
    assert ingest.status_code == 201

    # Generate script -> pending_hitl (invisible to student until approved)
    gen = client.post(
        "/scripts/generate",
        json={"topic_id": "sci-plants", "title": "How Plants Grow", "student_id": "kid-01"},
        headers=teacher_headers,
    )
    assert gen.status_code == 201
    script_id = gen.json()["script_id"]
    assert gen.json()["status"] == "pending_hitl"

    stu_list_before = client.get("/scripts", headers=stu_headers)
    assert stu_list_before.status_code == 200
    assert stu_list_before.json() == []

    # Teacher approves at HITL gate -> now visible to student
    approve = client.post(
        f"/scripts/{script_id}/hitl",
        json={"approved": True, "reviewer_notes": "Approved for classroom"},
        headers=teacher_headers,
    )
    assert approve.status_code == 200
    assert approve.json()["status"] == "approved"

    stu_list_after = client.get("/scripts", headers=stu_headers)
    assert stu_list_after.status_code == 200
    assert len(stu_list_after.json()) == 1
