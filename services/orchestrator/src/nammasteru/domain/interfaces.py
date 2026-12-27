"""Clean Protocol interfaces for Stage 2+ agents & swappable Layer 3 repositories."""

from __future__ import annotations

from typing import Protocol

from nammasteru.domain.curriculum import CurriculumDocument
from nammasteru.domain.profiling import StudentProfile
from nammasteru.domain.scripting import LessonScript


class CurriculumRepository(Protocol):
    """Storage interface for ingested curriculum documents."""

    def save_document(self, doc: CurriculumDocument) -> None: ...
    def get_document(self, doc_id: str) -> CurriculumDocument | None: ...
    def list_documents(self) -> list[CurriculumDocument]: ...


class ScriptRepository(Protocol):
    """Storage interface for generated scripts and HITL state."""

    def save_script(self, script: LessonScript) -> None: ...
    def get_script(self, script_id: str) -> LessonScript | None: ...
    def list_scripts(self, topic_id: str | None = None) -> list[LessonScript]: ...


class ProfileRepository(Protocol):
    """Storage interface for anonymized student profiles & mastery matrix."""

    def save_profile(self, profile: StudentProfile) -> None: ...
    def get_profile(self, student_id: str) -> StudentProfile | None: ...


# --- Stage 2+ Agent Contracts (implemented in later stages) ---


class VisualAgentProtocol(Protocol):
    """Stage 2: Scientific Visuals (Manim CE / GeoGebra) Agent."""

    def generate_scene_visuals(self, script: LessonScript) -> list[str]: ...


class LipSyncAgentProtocol(Protocol):
    """Stage 2: Character & Lip-Sync (Rive / Rhubarb CLI) Agent."""

    def generate_phoneme_maps(self, script: LessonScript, audio_paths: list[str]) -> list[str]: ...


class VoiceAgentProtocol(Protocol):
    """Stage 2: Voice & Audio (Kokoro TTS / F5-TTS offline) Agent."""

    def synthesize_voiceover(self, script: LessonScript) -> list[str]: ...


class CompositorAgentProtocol(Protocol):
    """Stage 2: Compositing & Rendering (Motion Canvas / Revideo / FFmpeg) Agent."""

    def render_lesson_video(self, script: LessonScript, asset_paths: list[str]) -> str: ...
