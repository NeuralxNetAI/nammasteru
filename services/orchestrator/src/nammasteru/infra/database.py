"""Layer 3: Local SQLite repository for curriculum, scripts, profiles, and HITL audit log."""

from __future__ import annotations

import sqlite3
from datetime import datetime, timezone
from pathlib import Path

from nammasteru.domain.assessment import AssessmentPack
from nammasteru.domain.curriculum import CurriculumDocument
from nammasteru.domain.profiling import StudentProfile
from nammasteru.domain.rendering import RenderManifest
from nammasteru.domain.scripting import LessonScript


class SQLiteStore:
    """Thread-safe local SQLite store using parameterized queries."""

    def __init__(self, db_path: Path) -> None:
        self.db_path = db_path
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._init_schema()

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.db_path, check_same_thread=False)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA journal_mode=WAL;")
        conn.execute("PRAGMA foreign_keys=ON;")
        return conn

    def _init_schema(self) -> None:
        with self._connect() as conn:
            conn.executescript(
                """
                CREATE TABLE IF NOT EXISTS curriculum_docs (
                    doc_id TEXT PRIMARY KEY,
                    topic_id TEXT NOT NULL,
                    title TEXT NOT NULL,
                    payload_json TEXT NOT NULL,
                    created_at TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS lesson_scripts (
                    script_id TEXT PRIMARY KEY,
                    topic_id TEXT NOT NULL,
                    tier TEXT NOT NULL,
                    status TEXT NOT NULL,
                    payload_json TEXT NOT NULL,
                    updated_at TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS student_profiles (
                    student_id TEXT PRIMARY KEY,
                    payload_json TEXT NOT NULL,
                    updated_at TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS hitl_audit_log (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    script_id TEXT NOT NULL,
                    reviewer_sub TEXT NOT NULL,
                    action TEXT NOT NULL,
                    notes TEXT,
                    created_at TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS render_manifests (
                    script_id TEXT PRIMARY KEY,
                    render_id TEXT NOT NULL,
                    payload_json TEXT NOT NULL,
                    created_at TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS assessment_packs (
                    script_id TEXT PRIMARY KEY,
                    assessment_id TEXT NOT NULL,
                    payload_json TEXT NOT NULL,
                    created_at TEXT NOT NULL
                );
                """
            )

    def save_document(self, doc: CurriculumDocument) -> None:
        with self._connect() as conn:
            conn.execute(
                """
                INSERT INTO curriculum_docs (doc_id, topic_id, title, payload_json, created_at)
                VALUES (?, ?, ?, ?, ?)
                ON CONFLICT(doc_id) DO UPDATE SET
                    topic_id = excluded.topic_id,
                    title = excluded.title,
                    payload_json = excluded.payload_json
                """,
                (doc.doc_id, doc.topic_id, doc.title, doc.model_dump_json(), doc.created_at.isoformat()),
            )

    def get_document(self, doc_id: str) -> CurriculumDocument | None:
        with self._connect() as conn:
            row = conn.execute("SELECT payload_json FROM curriculum_docs WHERE doc_id = ?", (doc_id,)).fetchone()
        return CurriculumDocument.model_validate_json(row["payload_json"]) if row else None

    def list_documents(self) -> list[CurriculumDocument]:
        with self._connect() as conn:
            rows = conn.execute("SELECT payload_json FROM curriculum_docs ORDER BY created_at DESC").fetchall()
        return [CurriculumDocument.model_validate_json(r["payload_json"]) for r in rows]

    def save_script(self, script: LessonScript) -> None:
        with self._connect() as conn:
            conn.execute(
                """
                INSERT INTO lesson_scripts (script_id, topic_id, tier, status, payload_json, updated_at)
                VALUES (?, ?, ?, ?, ?, ?)
                ON CONFLICT(script_id) DO UPDATE SET
                    status = excluded.status,
                    payload_json = excluded.payload_json,
                    updated_at = excluded.updated_at
                """,
                (
                    script.script_id,
                    script.topic_id,
                    script.tier.value,
                    script.status.value,
                    script.model_dump_json(),
                    script.updated_at.isoformat(),
                ),
            )

    def get_script(self, script_id: str) -> LessonScript | None:
        with self._connect() as conn:
            row = conn.execute("SELECT payload_json FROM lesson_scripts WHERE script_id = ?", (script_id,)).fetchone()
        return LessonScript.model_validate_json(row["payload_json"]) if row else None

    def list_scripts(self, topic_id: str | None = None) -> list[LessonScript]:
        with self._connect() as conn:
            if topic_id:
                rows = conn.execute(
                    "SELECT payload_json FROM lesson_scripts WHERE topic_id = ? ORDER BY updated_at DESC",
                    (topic_id,),
                ).fetchall()
            else:
                rows = conn.execute("SELECT payload_json FROM lesson_scripts ORDER BY updated_at DESC").fetchall()
        return [LessonScript.model_validate_json(r["payload_json"]) for r in rows]

    def save_profile(self, profile: StudentProfile) -> None:
        now = datetime.now(timezone.utc).isoformat()
        with self._connect() as conn:
            conn.execute(
                """
                INSERT INTO student_profiles (student_id, payload_json, updated_at)
                VALUES (?, ?, ?)
                ON CONFLICT(student_id) DO UPDATE SET
                    payload_json = excluded.payload_json,
                    updated_at = excluded.updated_at
                """,
                (profile.student_id, profile.model_dump_json(), now),
            )

    def get_profile(self, student_id: str) -> StudentProfile | None:
        with self._connect() as conn:
            row = conn.execute(
                "SELECT payload_json FROM student_profiles WHERE student_id = ?",
                (student_id,),
            ).fetchone()
        return StudentProfile.model_validate_json(row["payload_json"]) if row else None

    def record_hitl_audit(self, script_id: str, reviewer_sub: str, action: str, notes: str | None) -> None:
        now = datetime.now(timezone.utc).isoformat()
        with self._connect() as conn:
            conn.execute(
                """
                INSERT INTO hitl_audit_log (script_id, reviewer_sub, action, notes, created_at)
                VALUES (?, ?, ?, ?, ?)
                """,
                (script_id, reviewer_sub, action, notes, now),
            )

    def list_hitl_audit(self, script_id: str) -> list[dict[str, str | None]]:
        with self._connect() as conn:
            rows = conn.execute(
                "SELECT script_id, reviewer_sub, action, notes, created_at FROM hitl_audit_log WHERE script_id = ? ORDER BY id ASC",
                (script_id,),
            ).fetchall()
        return [dict(r) for r in rows]

    def save_render_manifest(self, manifest: RenderManifest) -> None:
        with self._connect() as conn:
            conn.execute(
                """
                INSERT INTO render_manifests (script_id, render_id, payload_json, created_at)
                VALUES (?, ?, ?, ?)
                ON CONFLICT(script_id) DO UPDATE SET
                    render_id = excluded.render_id,
                    payload_json = excluded.payload_json,
                    created_at = excluded.created_at
                """,
                (manifest.script_id, manifest.render_id, manifest.model_dump_json(), manifest.created_at.isoformat()),
            )

    def get_render_manifest(self, script_id: str) -> RenderManifest | None:
        with self._connect() as conn:
            row = conn.execute("SELECT payload_json FROM render_manifests WHERE script_id = ?", (script_id,)).fetchone()
        return RenderManifest.model_validate_json(row["payload_json"]) if row else None

    def save_assessment_pack(self, pack: AssessmentPack) -> None:
        with self._connect() as conn:
            conn.execute(
                """
                INSERT INTO assessment_packs (script_id, assessment_id, payload_json, created_at)
                VALUES (?, ?, ?, ?)
                ON CONFLICT(script_id) DO UPDATE SET
                    assessment_id = excluded.assessment_id,
                    payload_json = excluded.payload_json,
                    created_at = excluded.created_at
                """,
                (pack.script_id, pack.assessment_id, pack.model_dump_json(), pack.created_at.isoformat()),
            )

    def get_assessment_pack(self, script_id: str) -> AssessmentPack | None:
        with self._connect() as conn:
            row = conn.execute("SELECT payload_json FROM assessment_packs WHERE script_id = ?", (script_id,)).fetchone()
        return AssessmentPack.model_validate_json(row["payload_json"]) if row else None
