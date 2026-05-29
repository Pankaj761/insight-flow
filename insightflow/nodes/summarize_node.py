"""
Graph node: Summarizer — compress facts + RAG context into rolling memory.

CONCEPT: Agent memory
  state["memory"] holds a running synthesis — later nodes (report) read this
  instead of re-processing all raw chunks (saves tokens, improves coherence).

Unlike planner/validate, this uses plain llm.invoke (free-form summary text).
"""

import logging

from langchain_core.language_models import BaseChatModel
from langchain_core.messages import HumanMessage, SystemMessage

from insightflow.state import ResearchState

logger = logging.getLogger(__name__)


def summarize_node(state: ResearchState, llm: BaseChatModel) -> dict:
    topic = state.get("topic", "")
    facts = state.get("validated_facts") or []
    existing_memory = state.get("memory", "")

    if not facts and not existing_memory:
        return {}

    facts_text = "\n".join(
        f"- {f.get('claim', '')} (confidence: {f.get('confidence', 0):.0%})"
        for f in facts
    )

    prompt = f"""Topic: {topic}

Validated facts:
{facts_text}

Existing notes:
{existing_memory[:2000]}

Write a concise research summary (300-500 words) synthesizing the key points."""

    try:
        response = llm.invoke(
            [
                SystemMessage(
                    content="You are a research summarizer. Be factual and concise."
                ),
                HumanMessage(content=prompt),
            ]
        )
        summary = response.content if isinstance(response.content, str) else str(response.content)
    except Exception as exc:
        logger.warning("Summarize failed: %s", exc)
        summary = facts_text or existing_memory
        return {"memory": summary, "errors": [f"Summarize fallback: {exc}"]}

    return {"memory": summary}
