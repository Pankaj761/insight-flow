"""
Graph node: RAG — index chunks and pull relevant context into state memory.

CONCEPT: RAG in a workflow
  Index AFTER scrape (we have documents) and BEFORE summarize/report (LLM uses context).
  Retrieved text is appended to state["memory"] for downstream nodes.

If embedding fails (Ollama down), errors are recorded but graph can continue.
"""

import logging

from insightflow.state import ResearchState
from insightflow.tools.rag import RAGStore

logger = logging.getLogger(__name__)


def rag_node(state: ResearchState) -> dict:
    run_id = state.get("run_id", "default")
    chunks = state.get("extracted_chunks") or []
    topic = state.get("topic", "")

    if not chunks:
        return {"errors": ["No chunks to index for RAG"]}

    store = RAGStore(run_id)
    try:
        count = store.index_chunks(chunks)
    except Exception as exc:
        logger.warning("RAG indexing failed: %s", exc)
        return {"errors": [f"RAG indexing failed: {exc}"]}

    context = ""
    if count > 0:
        try:
            # Query = research topic → most relevant chunks across all sources
            context = store.retrieve_context(topic, k=5)
        except Exception as exc:
            logger.warning("RAG retrieval failed: %s", exc)

    memory_update = state.get("memory", "")
    if context:
        memory_update = (
            f"{memory_update}\n\n## Retrieved context\n{context[:4000]}".strip()
        )

    return {"memory": memory_update}
