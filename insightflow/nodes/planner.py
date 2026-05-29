"""
Graph node: Planner agent — turn a topic into search queries.

CONCEPT: Planning agent
  First "reasoning" step: LLM decides WHAT to search before searching.
  Better than a single generic query — covers challenges, history, news, etc.

CONCEPT: Fallback
  If LLM fails (offline, rate limit), hardcoded query templates keep the pipeline running.
  Production agents always need a degrade path.

Input state:  topic
Output state: search_queries (list, merged via reducer)
"""

import logging

from langchain_core.language_models import BaseChatModel

from insightflow.schemas import PlannerOutput
from insightflow.state import ResearchState
from insightflow.utils import invoke_structured

logger = logging.getLogger(__name__)

SYSTEM_PROMPT = """You are a research planning agent.
Given a research topic, produce 3-5 diverse web search queries that will help
gather comprehensive information: challenges, history, recent developments, and expert views.
Output only the structured queries."""


def _fallback_queries(topic: str) -> list[str]:
    """Template queries when LLM is unavailable — still teaches the pipeline shape."""
    return [
        f"{topic} challenges",
        f"{topic} history",
        f"{topic} latest developments",
        f"{topic} expert analysis",
    ]


def planner_node(state: ResearchState, llm: BaseChatModel) -> dict:
    """
    LangGraph node signature: (state) -> partial state update.

    llm is injected via functools.partial in graph/build.py.
    """
    topic = state.get("topic", "")
    if not topic:
        return {"errors": ["Missing topic in state"]}

    try:
        output = invoke_structured(
            llm,
            PlannerOutput,
            SYSTEM_PROMPT,
            f"Research topic: {topic}",
        )
        queries = output.queries[:6]
    except Exception as exc:
        logger.warning("Planner LLM failed, using fallback queries: %s", exc)
        queries = _fallback_queries(topic)
        return {
            "search_queries": queries,
            "errors": [f"Planner fallback used: {exc}"],
        }

    return {"search_queries": queries}
