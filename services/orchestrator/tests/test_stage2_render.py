"""Stage 2 tests: Manim AST safety, FFmpeg MP4 rendering, video streaming, and adaptive assessment."""

from pathlib import Path

from fastapi.testclient import TestClient

from nammasteru.agents.visuals import verify_manim_code_safety
from nammasteru.api.main import create_app
from nammasteru.config import Settings


def test_manim_ast_safety_blocks_unsafe_imports() -> None:
    assert verify_manim_code_safety("from manim import Scene, Text\nclass S(Scene):\n    pass\n")
    assert not verify_manim_code_safety("import os\nos.system('whoami')\n")
    assert not verify_manim_code_safety("from manim import Scene\neval('1+1')\n")


def test_stage2_render_mp4_streaming_and_adaptive_assessment(tmp_path: Path) -> None:
    settings = Settings(
        env="test",
        llm_provider="mock",
        data_dir=tmp_path,
        sqlite_path=tmp_path / "stage2.db",
        chroma_dir=tmp_path / "chroma",
        upload_dir=tmp_path / "uploads",
        assets_dir=tmp_path / "assets",
        renders_dir=tmp_path / "renders",
        teacher_pin="123456",
    )
    client = TestClient(create_app(settings))

    t_login = client.post("/auth/teacher/login", json={"pin": "123456"})
    t_headers = {"Authorization": f"Bearer {t_login.json()['access_token']}"}

    s_login = client.post("/auth/student/session", json={"student_id": "kid-stage2"})
    s_headers = {"Authorization": f"Bearer {s_login.json()['access_token']}"}

    gen = client.post(
        "/scripts/generate",
        json={"topic_id": "math-shapes", "title": "Happy Triangles", "tier": "tier_a_analogy"},
        headers=t_headers,
    )
    assert gen.status_code == 201
    script_id = gen.json()["script_id"]

    # HITL gate must block rendering before approval
    blocked_render = client.post(f"/renders/{script_id}", headers=t_headers)
    assert blocked_render.status_code == 403

    # Approve script
    approve = client.post(f"/scripts/{script_id}/hitl", json={"approved": True}, headers=t_headers)
    assert approve.status_code == 200

    # Render MP4 via Visuals + Voice + LipSync + FFmpeg
    render_resp = client.post(f"/renders/{script_id}", headers=t_headers)
    assert render_resp.status_code == 201
    manifest = render_resp.json()
    assert manifest["total_duration_sec"] > 0
    assert len(manifest["scenes"]) >= 1
    assert len(manifest["scenes"][0]["phoneme_cues"]) >= 1

    # Stream MP4 & HTML5 watch page
    video_resp = client.get(f"/renders/{script_id}/video")
    assert video_resp.status_code == 200
    assert video_resp.headers["content-type"] == "video/mp4"
    assert len(video_resp.content) > 1024

    watch_resp = client.get(f"/renders/{script_id}/watch")
    assert watch_resp.status_code == 200
    assert "<video" in watch_resp.text

    # Adaptive Assessment & Mastery Matrix loop
    quiz = client.get(f"/assessments/{script_id}", headers=s_headers)
    assert quiz.status_code == 200
    questions = quiz.json()["questions"]
    answers = {q["question_id"]: q["correct_index"] for q in questions}

    graded = client.post(
        f"/assessments/{script_id}/submit",
        json={"student_id": "kid-stage2", "answers": answers},
        headers=s_headers,
    )
    assert graded.status_code == 200
    assert graded.json()["score"] == 1.0
