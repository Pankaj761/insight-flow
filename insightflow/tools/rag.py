"""
RAG (Retrieval-Augmented Generation) — index scraped text, retrieve relevant chunks.

CONCEPT: RAG
  1) Chunk long documents into smaller pieces
  2) Embed chunks into vectors (Ollama nomic-embed-text)
  3) Store in vector DB (Chroma)
  4) At query time: find chunks most similar to the topic → feed to LLM

Why RAG here? Validates/summarizes with the most relevant passages, not full pages.

Files on disk: .chroma/ (gitignored)
"""

import logging
from pathlib import Path
from typing import Any

from langchain_chroma import Chroma
from langchain_core.documents import Document
from langchain_text_splitters import RecursiveCharacterTextSplitter

from insightflow.llm.factory import get_embeddings

logger = logging.getLogger(__name__)

CHROMA_DIR = Path(".chroma")


class RAGStore:
    """
    Per-run vector store — one Chroma collection per research job.

    run_id in collection name avoids mixing chunks from different topics.
    """

    def __init__(self, run_id: str):
        self.run_id = run_id
        self.collection_name = f"run_{run_id.replace('-', '_')[:48]}"
        # Splitter: break long articles into ~800-char chunks with overlap for context continuity
        self._splitter = RecursiveCharacterTextSplitter(
            chunk_size=800,
            chunk_overlap=100,
            separators=["\n\n", "\n", ". ", " "],
        )
        self._vectorstore: Chroma | None = None

    def _get_store(self) -> Chroma:
        """Lazy init — only create DB when we actually have documents to index."""
        if self._vectorstore is None:
            CHROMA_DIR.mkdir(parents=True, exist_ok=True)
            self._vectorstore = Chroma(
                collection_name=self.collection_name,
                embedding_function=get_embeddings(),
                persist_directory=str(CHROMA_DIR / self.collection_name),
            )
        return self._vectorstore

    def index_chunks(self, chunks: list[dict[str, Any]]) -> int:
        """
        Embed and store scraped chunks.

        metadata (url, title) is stored with each vector for citation in retrieval.
        """
        documents: list[Document] = []
        for chunk in chunks:
            text = chunk.get("text", "")
            if not text or len(text) < 50:
                continue
            meta = {
                "url": chunk.get("url", ""),
                "title": chunk.get("title", ""),
                "chunk_id": chunk.get("chunk_id", ""),
            }
            for piece in self._splitter.split_text(text):
                documents.append(Document(page_content=piece, metadata=meta))

        if not documents:
            return 0

        store = self._get_store()
        store.add_documents(documents)
        logger.info("Indexed %d document chunks for run %s", len(documents), self.run_id)
        return len(documents)

    def retrieve(self, query: str, k: int = 5) -> list[Document]:
        """Similarity search — chunks whose embeddings are closest to query embedding."""
        store = self._get_store()
        try:
            return store.similarity_search(query, k=k)
        except Exception as exc:
            logger.warning("RAG retrieval failed: %s", exc)
            return []

    def retrieve_context(self, query: str, k: int = 5) -> str:
        """Format top-k chunks as one string for LLM prompts / state memory."""
        docs = self.retrieve(query, k=k)
        if not docs:
            return ""
        parts = []
        for i, doc in enumerate(docs, 1):
            url = doc.metadata.get("url", "")
            parts.append(f"[{i}] ({url})\n{doc.page_content}")
        return "\n\n---\n\n".join(parts)
