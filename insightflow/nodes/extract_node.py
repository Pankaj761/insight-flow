"""Extract node: normalize chunks (pass-through enrichment)."""

from insightflow.state import ResearchState


def extract_node(state: ResearchState) -> dict:
    """Ensure chunks have consistent structure; no-op if scrape already populated."""
    chunks = state.get("extracted_chunks") or []
    if not chunks:
        return {"errors": ["No extracted content to process"]}

    normalized = []
    for i, chunk in enumerate(chunks):
        text = chunk.get("text", "")
        if not text:
            continue
        normalized.append(
            {
                "url": chunk.get("url", ""),
                "title": chunk.get("title", ""),
                "text": text,
                "chunk_id": chunk.get("chunk_id", str(i)),
                "word_count": len(text.split()),
            }
        )

    if not normalized:
        return {"errors": ["All chunks empty after normalization"]}

    return {"extracted_chunks": normalized}
