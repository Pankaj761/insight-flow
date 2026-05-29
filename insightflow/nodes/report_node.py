"""
Graph node: Report generator — final markdown + JSON with citations.

CONCEPT: Structured generation (again)
  ReportOutput schema ensures sections: summary, challenges, findings, sources.

CONCEPT: Fallback report
  If LLM fails, build minimal ReportOutput from memory + facts so user always gets files.

Output: final_report (str), report_json (dict) — written to disk by ResearchRunner.
"""

import logging

from langchain_core.language_models import BaseChatModel

from insightflow.schemas import Fact, ReportOutput, Source
from insightflow.state import ResearchState
from insightflow.utils import invoke_structured

logger = logging.getLogger(__name__)

SYSTEM_PROMPT = """You are a research report writer.
Produce a comprehensive, well-structured research report based on the validated facts and sources.
Include executive summary, key challenges, key findings, and timeline notes where relevant.
Cite sources by URL in the sources list."""


def report_node(state: ResearchState, llm: BaseChatModel) -> dict:
    topic = state.get("topic", "")
    memory = state.get("memory", "")
    facts = state.get("validated_facts") or []
    sources = state.get("sources") or []

    facts_text = "\n".join(
        f"- {f.get('claim', '')} [{', '.join(f.get('supporting_urls', []))}]"
        for f in facts
    )
    sources_text = "\n".join(
        f"- {s.get('title', '')}: {s.get('url', '')}" for s in sources
    )

    user_prompt = f"""Topic: {topic}

Research summary:
{memory}

Validated facts:
{facts_text}

Sources:
{sources_text}
"""

    try:
        report = invoke_structured(
            llm,
            ReportOutput,
            SYSTEM_PROMPT,
            user_prompt,
        )
        # Backfill citations if LLM omitted them
        if not report.sources and sources:
            report.sources = [
                Source(
                    url=s.get("url", ""),
                    title=s.get("title", ""),
                    snippet=s.get("snippet", ""),
                )
                for s in sources
            ]
        if not report.validated_facts and facts:
            report.validated_facts = [
                Fact(
                    claim=f.get("claim", ""),
                    confidence=float(f.get("confidence", 0.5)),
                    supporting_urls=f.get("supporting_urls", []),
                )
                for f in facts
            ]
    except Exception as exc:
        logger.warning("Report generation failed, building minimal report: %s", exc)
        report = ReportOutput(
            topic=topic,
            executive_summary=memory[:1500] if memory else f"Research on {topic}",
            key_challenges=[],
            key_findings=[f.get("claim", "") for f in facts[:5]],
            validated_facts=[
                Fact(
                    claim=f.get("claim", ""),
                    confidence=float(f.get("confidence", 0.5)),
                    supporting_urls=f.get("supporting_urls", []),
                )
                for f in facts
            ],
            sources=[
                Source(url=s.get("url", ""), title=s.get("title", ""))
                for s in sources
            ],
        )

    return {
        "final_report": report.to_markdown(),
        "report_json": report.to_report_json(),
    }
