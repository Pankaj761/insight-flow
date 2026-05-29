"""
Graph node: Fact validator — LLM extracts claims with confidence and citations.

CONCEPT: Multi-source reasoning
  Feeds multiple scraped articles; model compares and assigns confidence.
  supporting_urls = traceability (required for trustworthy research reports).

CONCEPT: Structured output
  Returns FactsOutput (Pydantic) → stored as dicts in validated_facts.

This is the "validation" step in the plan — not a separate fact-check API, but
cross-checking consistency across sources in one LLM pass.
"""

import logging

from langchain_core.language_models import BaseChatModel

from insightflow.schemas import FactsOutput
from insightflow.state import ResearchState
from insightflow.utils import invoke_structured

logger = logging.getLogger(__name__)

SYSTEM_PROMPT = """You are a fact validation agent.
Extract 5-10 key factual claims from the provided research content.
For each claim:
- Assign confidence 0.0-1.0 based on how well sources support it
- List supporting_urls from the content that back the claim
Prefer claims supported by multiple sources. Avoid speculation."""


def validate_node(state: ResearchState, llm: BaseChatModel) -> dict:
    chunks = state.get("extracted_chunks") or []
    sources = state.get("sources") or []
    topic = state.get("topic", "")

    if not chunks:
        return {"errors": ["No content for validation"]}

    # Truncate per chunk to stay within context limits
    content_parts = []
    for chunk in chunks[:10]:
        content_parts.append(
            f"### {chunk.get('title', chunk.get('url', 'Source'))}\n"
            f"URL: {chunk.get('url', '')}\n"
            f"{chunk.get('text', '')[:3000]}"
        )
    content = "\n\n".join(content_parts)

    source_list = "\n".join(
        f"- {s.get('title', s.get('url', ''))}: {s.get('url', '')}" for s in sources[:15]
    )

    try:
        output = invoke_structured(
            llm,
            FactsOutput,
            SYSTEM_PROMPT,
            f"Topic: {topic}\n\nSources:\n{source_list}\n\nContent:\n{content}",
        )
        facts = [f.model_dump() for f in output.facts]
    except Exception as exc:
        logger.warning("Validation LLM failed: %s", exc)
        facts = []
        return {"errors": [f"Validation failed: {exc}"]}

    return {"validated_facts": facts}
