"""RAG: chunk documents, index in Chroma, retrieve context."""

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
    """Per-run vector store for retrieved context."""

    def __init__(self, run_id: str):
        self.run_id = run_id
        self.collection_name = f"run_{run_id.replace('-', '_')[:48]}"
        self._splitter = RecursiveCharacterTextSplitter(
            chunk_size=800,
            chunk_overlap=100,
            separators=["\n\n", "\n", ". ", " "],
        )
        self._vectorstore: Chroma | None = None

    def _get_store(self) -> Chroma:
        if self._vectorstore is None:
            CHROMA_DIR.mkdir(parents=True, exist_ok=True)
            self._vectorstore = Chroma(
                collection_name=self.collection_name,
                embedding_function=get_embeddings(),
                persist_directory=str(CHROMA_DIR / self.collection_name),
            )
        return self._vectorstore

    def index_chunks(self, chunks: list[dict[str, Any]]) -> int:
        """Index extracted chunks. Returns number of documents indexed."""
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
        store = self._get_store()
        try:
            return store.similarity_search(query, k=k)
        except Exception as exc:
            logger.warning("RAG retrieval failed: %s", exc)
            return []

    def retrieve_context(self, query: str, k: int = 5) -> str:
        docs = self.retrieve(query, k=k)
        if not docs:
            return ""
        parts = []
        for i, doc in enumerate(docs, 1):
            url = doc.metadata.get("url", "")
            parts.append(f"[{i}] ({url})\n{doc.page_content}")
        return "\n\n---\n\n".join(parts)
