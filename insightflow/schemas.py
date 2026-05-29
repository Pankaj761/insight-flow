"""Pydantic models for structured LLM outputs."""

from datetime import datetime, timezone

from pydantic import BaseModel, Field


class Source(BaseModel):
    url: str
    title: str = ""
    snippet: str = ""


class Fact(BaseModel):
    claim: str
    confidence: float = Field(ge=0.0, le=1.0)
    supporting_urls: list[str] = Field(default_factory=list)


class PlannerOutput(BaseModel):
    queries: list[str] = Field(
        min_length=1,
        max_length=6,
        description="Search queries to research the topic",
    )


class FactsOutput(BaseModel):
    facts: list[Fact] = Field(default_factory=list)


class ReportOutput(BaseModel):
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
