"""
FastAPI routes — async job API for research.

CONCEPT: Job pattern (poll, don't block)
  POST /research → returns job_id immediately
  GET /research/{job_id} → poll until status is completed or failed

CONCEPT: In-memory job store (v1)
  _jobs dict is simple for learning; production would use Redis/Postgres.

Why asyncio.to_thread(runner.run)?
  graph.invoke() is synchronous/blocking — run in thread pool so FastAPI stays responsive.
"""

import asyncio
import uuid
from datetime import datetime, timezone
from enum import Enum
from typing import Any

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from insightflow.agents.runner import ResearchRunner

router = APIRouter(prefix="/research", tags=["research"])


class JobStatus(str, Enum):
    pending = "pending"
    running = "running"
    completed = "completed"
    failed = "failed"


class ResearchRequest(BaseModel):
    """Request body — validated by Pydantic before job starts."""

    topic: str = Field(..., min_length=3, max_length=500)
    llm: str | None = Field(default=None, pattern="^(groq|ollama)$")
    search: str | None = Field(
        default=None, pattern="^(tavily|serper|duckduckgo)$"
    )


class ResearchJobResponse(BaseModel):
    job_id: str
    status: JobStatus
    topic: str


class ResearchJobDetail(BaseModel):
    job_id: str
    status: JobStatus
    topic: str
    created_at: str
    completed_at: str | None = None
    output_dir: str | None = None
    final_report: str | None = None
    report_json: dict[str, Any] | None = None
    errors: list[str] = Field(default_factory=list)


# Module-level store — survives until server restarts (fine for local dev)
_jobs: dict[str, dict[str, Any]] = {}


async def _run_research_job(
    job_id: str,
    topic: str,
    llm: str | None,
    search: str | None,
) -> None:
    """Background worker — updates _jobs[job_id] when done."""
    _jobs[job_id]["status"] = JobStatus.running
    try:
        runner = ResearchRunner(
            llm_provider=llm,  # type: ignore[arg-type]
            search_provider=search,  # type: ignore[arg-type]
        )
        result = await asyncio.to_thread(runner.run, topic, job_id)
        _jobs[job_id].update(
            {
                "status": JobStatus.completed,
                "completed_at": datetime.now(timezone.utc).isoformat(),
                "output_dir": result["output_dir"],
                "final_report": result["final_report"],
                "report_json": result["report_json"],
                "errors": result.get("errors", []),
            }
        )
    except Exception as exc:
        _jobs[job_id].update(
            {
                "status": JobStatus.failed,
                "completed_at": datetime.now(timezone.utc).isoformat(),
                "errors": [str(exc)],
            }
        )


@router.post("", response_model=ResearchJobResponse)
async def create_research(request: ResearchRequest) -> ResearchJobResponse:
    """Enqueue a research job; poll GET /research/{job_id} for results."""
    job_id = str(uuid.uuid4())[:8]
    _jobs[job_id] = {
        "job_id": job_id,
        "status": JobStatus.pending,
        "topic": request.topic,
        "created_at": datetime.now(timezone.utc).isoformat(),
        "completed_at": None,
        "output_dir": None,
        "final_report": None,
        "report_json": None,
        "errors": [],
    }
    asyncio.create_task(
        _run_research_job(job_id, request.topic, request.llm, request.search)
    )
    return ResearchJobResponse(
        job_id=job_id, status=JobStatus.pending, topic=request.topic
    )


@router.get("/{job_id}", response_model=ResearchJobDetail)
async def get_research(job_id: str) -> ResearchJobDetail:
    """Get job status and report when completed."""
    job = _jobs.get(job_id)
    if not job:
        raise HTTPException(status_code=404, detail=f"Job {job_id} not found")
    return ResearchJobDetail(**job)
