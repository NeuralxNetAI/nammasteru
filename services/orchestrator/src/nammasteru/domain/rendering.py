"""Stage 2 Domain Models: Visuals, Voiceover, Lip-Sync Phonemes, and Render Manifest."""

from __future__ import annotations

from datetime import datetime, timezone
from enum import StrEnum

from pydantic import BaseModel, Field

from nammasteru.domain.scripting import EmotionTag


class MouthShape(StrEnum):
    """Rhubarb-compatible mouth shapes for Rive mascot lip-sync."""

    X = "X"  # Silence / rest
    A = "A"  # Closed (M, B, P)
    B = "B"  # Slightly open consonants
    C = "C"  # Open vowels (E, I)
    D = "D"  # Wide open (A)
    E = "E"  # Rounded (O)
    F = "F"  # Puckered (U, W)


class PhonemeCue(BaseModel):
    """Timed mouth-shape and emotion cue for Rive mascot animation."""

    start_sec: float = Field(ge=0.0)
    end_sec: float = Field(ge=0.0)
    mouth_shape: MouthShape
    emotion: EmotionTag = EmotionTag.HAPPY


class SceneRenderAsset(BaseModel):
    """Generated assets for a single SceneBlock."""

    scene_number: int = Field(ge=1)
    manim_script_path: str
    image_path: str
    audio_path: str
    duration_sec: float = Field(gt=0.0)
    phoneme_cues: list[PhonemeCue] = Field(default_factory=list)


class RenderManifest(BaseModel):
    """Complete Stage 2 render output for an approved LessonScript."""

    render_id: str
    script_id: str
    topic_id: str
    video_path: str
    total_duration_sec: float = Field(gt=0.0)
    scenes: list[SceneRenderAsset] = Field(default_factory=list)
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
