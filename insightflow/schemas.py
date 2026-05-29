"""
Pydantic models for structured LLM outputs.

CONCEPT: Structured generation
  Instead of parsing free-form text, we ask the LLM to fill a schema (JSON).
  Benefits: reliable fields, validation (confidence 0–1), easy API responses.

Used by: planner (PlannerOutput), validate (FactsOutput), report (ReportOutput)
"""

from datetime import datetime, timezone

from pydantic import BaseModel, Field


class Source(BaseModel):
    """One citation — URL + optional title/snippet from search."""

    url: str
    title: str = ""
    snippet: str = ""


class Fact(BaseModel):
    """
    A claim backed by sources.

    confidence: how strongly multiple sources support this (0.0–1.0).
    supporting_urls: traceability — critical for research agents.
    """

    claim: str
    confidence: float = Field(ge=0.0, le=1.0)
    supporting_urls: list[str] = Field(default_factory=list)


class PlannerOutput(BaseModel):
    """What the planning agent must return — list of web search queries."""

    queries: list[str] = Field(
        min_length=1,
        max_length=6,
        description="Search queries to research the topic",
    )


class FactsOutput(BaseModel):
    """Wrapper for validate_node — LLM returns a list of Fact objects."""

    facts: list[Fact] = Field(default_factory=list)


class ReportOutput(BaseModel):
    """Final artifact schema — maps to report.md and report.json on disk."""

    topic: str
    executive_summary: str
    key_challenges: list[str] = Field(default_factory=list)
    key_findings: list[str] = Field(default_factory=list)
    timeline_notes: list[str] = Field(default_factory=list)
    validated_facts: list[Fact] = Field(default_factory=list)
    sources: list[Source] = Field(default_factory=list)
    generated_at: str = Field(
        default_factory=lambda: datetime.now(timezone.utc).isoformat()
    )

    def to_report_json(self) -> dict:
        """Serialize for APIs and machine-readable storage."""
        return {
            "topic": self.topic,
            "executive_summary": self.executive_summary,
            "key_challenges": self.key_challenges,
            "key_findings": self.key_findings,
            "timeline_notes": self.timeline_notes,
            "validated_facts": [f.model_dump() for f in self.validated_facts],
            "sources": [s.model_dump() for s in self.sources],
            "generated_at": self.generated_at,
        }

    def to_markdown(self) -> str:
        """Human-readable report — written to outputs/{run_id}/report.md."""
        lines = [
            f"# Research Report: {self.topic}",
            "",
            f"*Generated: {self.generated_at}*",
            "",
            "## Executive Summary",
            "",
            self.executive_summary,
            "",
        ]
        if self.key_challenges:
            lines.extend(["## Key Challenges", ""])
            lines.extend(f"- {c}" for c in self.key_challenges)
            lines.append("")
        if self.key_findings:
            lines.extend(["## Key Findings", ""])
            lines.extend(f"- {f}" for f in self.key_findings)
            lines.append("")
        if self.timeline_notes:
            lines.extend(["## Timeline", ""])
            lines.extend(f"- {n}" for n in self.timeline_notes)
            lines.append("")
        if self.validated_facts:
            lines.extend(["## Validated Facts", ""])
            for fact in self.validated_facts:
                urls = ", ".join(fact.supporting_urls) or "n/a"
                lines.append(
                    f"- **{fact.claim}** (confidence: {fact.confidence:.0%}) — {urls}"
                )
            lines.append("")
        if self.sources:
            lines.extend(["## Sources", ""])
            for src in self.sources:
                title = src.title or src.url
                lines.append(f"- [{title}]({src.url})")
            lines.append("")
        return "\n".join(lines)
