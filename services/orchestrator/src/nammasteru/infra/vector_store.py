"""Layer 3: 100% offline ChromaDB Curriculum RAG store with zero-network local embeddings."""

from __future__ import annotations

import hashlib
import math
import re
from pathlib import Path

import chromadb
from chromadb.api.types import Documents, EmbeddingFunction, Embeddings

from nammasteru.domain.curriculum import CurriculumDocument


class LocalHashEmbeddingFunction(EmbeddingFunction[Documents]):
    """Deterministic local bag-of-words hash embedding (zero network downloads)."""

    def __init__(self, dim: int = 128) -> None:
        self.dim = dim

    def __call__(self, input: Documents) -> Embeddings:
        embeddings: Embeddings = []
        for text in input:
            vec = [0.0] * self.dim
            tokens = re.findall(r"[a-z0-9]+", text.lower())
            for tok in tokens:
                idx = int(hashlib.sha256(tok.encode("utf-8")).hexdigest(), 16) % self.dim
                vec[idx] += 1.0
            norm = math.sqrt(sum(v * v for v in vec)) or 1.0
            embeddings.append([v / norm for v in vec])
        return embeddings


class CurriculumVectorStore:
    """Offline ChromaDB wrapper for indexing and querying curriculum chunks."""

    def __init__(self, chroma_dir: Path, collection_name: str = "curriculum_chunks") -> None:
        chroma_dir.mkdir(parents=True, exist_ok=True)
        self._client = chromadb.PersistentClient(path=str(chroma_dir))
        self._embed_fn = LocalHashEmbeddingFunction()
        self._collection = self._client.get_or_create_collection(
            name=collection_name,
            embedding_function=self._embed_fn,
        )

    def index_document(self, doc: CurriculumDocument) -> int:
        """Index all chunks of a CurriculumDocument into ChromaDB."""
        if not doc.chunks:
            return 0
        ids = [f"{doc.doc_id}:{c.chunk_id}" for c in doc.chunks]
        documents = [c.text for c in doc.chunks]
        metadatas = [
            {
                "doc_id": doc.doc_id,
                "topic_id": doc.topic_id,
                "subject": doc.subject,
                "grade_band": doc.grade_band.value,
                "page_number": c.page_number,
            }
            for c in doc.chunks
        ]
        self._collection.upsert(ids=ids, documents=documents, metadatas=metadatas)
        return len(ids)

    def query_topic(self, query: str, topic_id: str | None = None, n_results: int = 4) -> list[str]:
        """Retrieve relevant curriculum chunks for a topic."""
        where = {"topic_id": topic_id} if topic_id else None
        count = self._collection.count()
        if count == 0:
            return []
        result = self._collection.query(
            query_texts=[query],
            n_results=min(n_results, count),
            where=where,
        )
        docs = result.get("documents") or [[]]
        return list(docs[0])
