"""Tests for Layer 2 Curriculum Ingestion Agent & Layer 3 ChromaDB RAG."""

from pathlib import Path

from nammasteru.agents.ingestion import CurriculumIngestionAgent
from nammasteru.domain.curriculum import GradeBand
from nammasteru.infra.database import SQLiteStore
from nammasteru.infra.vector_store import CurriculumVectorStore


def test_curriculum_ingestion_extracts_latex_diagrams_and_indexes_rag(tmp_path: Path) -> None:
    store = SQLiteStore(tmp_path / "test.db")
    vector_store = CurriculumVectorStore(tmp_path / "chroma")
    agent = CurriculumIngestionAgent(store=store, vector_store=vector_store)

    sample_md = (
        b"# Fractions for Kids\n"
        b"A half is written as $\\frac{1}{2}$.\n"
        b"[DIAGRAM: Pizza cut into two equal halves]\n"
        b"---\n"
        b"Two quarters make one half: $$\\frac{2}{4} = \\frac{1}{2}$$.\n"
    )
    doc = agent.ingest_bytes(
        content=sample_md,
        filename="fractions.md",
        topic_id="math-fractions-01",
        title="Fun with Fractions",
        subject="Mathematics",
        grade_band=GradeBand.AGES_5_7,
    )

    assert len(doc.chunks) == 2
    assert r"\frac{1}{2}" in doc.chunks[0].latex_formulas
    assert len(doc.chunks[0].diagrams) == 1
    assert doc.chunks[0].diagrams[0].label == "Pizza cut into two equal halves"

    rag_hits = vector_store.query_topic("pizza halves fractions", topic_id="math-fractions-01")
    assert len(rag_hits) >= 1
    assert store.get_document(doc.doc_id) is not None
