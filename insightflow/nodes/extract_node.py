"""
Graph node: Extract — normalize scraped chunks to a consistent shape.

CONCEPT: ETL-style transform
  Separate scrape (IO) from extract (data shaping) so each node has one job.
  Adds word_count — useful for debugging and future ranking/filtering.

Why a separate node if scrape already returns text?
  Teaches pipeline decomposition; you can add NLP cleanup here later without touching scrape.
"""

from insightflow.state import ResearchState


def extract_node(state: ResearchState) -> dict:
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
