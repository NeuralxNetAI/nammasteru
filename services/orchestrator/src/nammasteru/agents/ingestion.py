"""Layer 2: Curriculum Ingestion Agent (PDF/Markdown/Text parsing, LaTeX, Diagrams, RAG)."""

from __future__ import annotations

import io
import re
import uuid

from pypdf import PdfReader

from nammasteru.domain.curriculum import (
    CurriculumDocument,
    DiagramBBox,
    ExtractedChunk,
    GradeBand,
)
from nammasteru.infra.database import SQLiteStore
from nammasteru.infra.vector_store import CurriculumVectorStore
from nammasteru.security.sanitizer import sanitize_curriculum_text, validate_latex_syntax

LATEX_INLINE_OR_BLOCK = re.compile(r"\$\$(.+?)\$\$|\$(.+?)\$", re.DOTALL)
DIAGRAM_MARKER = re.compile(r"\[(?:DIAGRAM|FIGURE)\s*:?\s*([^\]]+)\]", re.IGNORECASE)


def extract_latex_formulas(text: str) -> list[str]:
    """Extract and validate LaTeX math expressions from curriculum text."""
    formulas: list[str] = []
    for block_match, inline_match in LATEX_INLINE_OR_BLOCK.findall(text):
        expr = (block_match or inline_match).strip()
        if expr and validate_latex_syntax(expr):
            formulas.append(expr)
    return formulas


def extract_diagram_bboxes(text: str, page_number: int) -> list[DiagramBBox]:
    """Extract diagram bounding-box placeholders from textbook annotations."""
    diagrams: list[DiagramBBox] = []
    for idx, match in enumerate(DIAGRAM_MARKER.finditer(text)):
        y_top = min(0.8, 0.1 + idx * 0.25)
        diagrams.append(
            DiagramBBox(
                page_number=page_number,
                label=match.group(1).strip()[:100],
                x0=0.1,
                y0=y_top,
                x1=0.9,
                y1=min(0.95, y_top + 0.2),
            )
        )
    return diagrams


class CurriculumIngestionAgent:
    """Parses, sanitizes, and indexes syllabus documents into SQLite + ChromaDB."""

    def __init__(self, store: SQLiteStore, vector_store: CurriculumVectorStore) -> None:
        self.store = store
        self.vector_store = vector_store

    def ingest_bytes(
        self,
        *,
        content: bytes,
        filename: str,
        topic_id: str,
        title: str,
        subject: str,
        grade_band: GradeBand,
    ) -> CurriculumDocument:
        """Parse uploaded PDF/TXT/MD bytes into a sanitized CurriculumDocument."""
        pages = self._extract_pages(content, filename)
        chunks: list[ExtractedChunk] = []

        for page_num, raw_text in pages:
            clean_text = sanitize_curriculum_text(raw_text)
            if not clean_text:
                continue
            formulas = extract_latex_formulas(clean_text)
            diagrams = extract_diagram_bboxes(clean_text, page_number=page_num)
            chunks.append(
                ExtractedChunk(
                    chunk_id=f"p{page_num}-{uuid.uuid4().hex[:8]}",
                    page_number=page_num,
                    text=clean_text,
                    latex_formulas=formulas,
                    diagrams=diagrams,
                )
            )

        doc = CurriculumDocument(
            doc_id=f"doc-{uuid.uuid4().hex[:10]}",
            topic_id=topic_id,
            title=title,
            subject=subject,
            grade_band=grade_band,
            source_filename=filename,
            chunks=chunks,
        )
        self.store.save_document(doc)
        self.vector_store.index_document(doc)
        return doc

    def _extract_pages(self, content: bytes, filename: str) -> list[tuple[int, str]]:
        if filename.lower().endswith(".pdf"):
            reader = PdfReader(io.BytesIO(content))
            return [(idx + 1, page.extract_text() or "") for idx, page in enumerate(reader.pages)]
        text = content.decode("utf-8")
        sections = [s.strip() for s in text.split("\n---\n") if s.strip()]
        if not sections:
            sections = [text]
        return [(idx + 1, sec) for idx, sec in enumerate(sections)]
