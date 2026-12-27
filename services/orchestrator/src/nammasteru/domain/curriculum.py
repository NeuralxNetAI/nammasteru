"""Domain models for Layer 2 Curriculum Ingestion Agent."""

from __future__ import annotations

from datetime import datetime, timezone
from enum import StrEnum

from pydantic import BaseModel, Field


class GradeBand(StrEnum):
    """Target age bands for primary school (Ages 5-10)."""

    AGES_5_7 = "ages_5_7"
    AGES_8_10 = "ages_8_10"


class DiagramBBox(BaseModel):
    """Bounding box metadata for a textbook diagram."""

    page_number: int = Field(ge=1)
    label: str
    x0: float = Field(ge=0.0, le=1.0)
    y0: float = Field(ge=0.0, le=1.0)
    x1: float = Field(ge=0.0, le=1.0)
    y1: float = Field(ge=0.0, le=1.0)


class ExtractedChunk(BaseModel):
    """Sanitized curriculum text chunk with extracted math & diagram cues."""

    chunk_id: str
    page_number: int = Field(ge=1)
    text: str
    latex_formulas: list[str] = Field(default_factory=list)
    diagrams: list[DiagramBBox] = Field(default_factory=list)


class CurriculumDocument(BaseModel):
    """Ingested textbook/syllabus unit ready for RAG & pedagogical scripting."""

    doc_id: str
    topic_id: str
    title: str
    subject: str
    grade_band: GradeBand = GradeBand.AGES_5_7
    source_filename: str
    chunks: list[ExtractedChunk] = Field(default_factory=list)
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
