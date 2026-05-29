"""
FastAPI routes — async job API for research.

CONCEPT: Job pattern (poll, don't block)
  POST /research → returns job_id immediately
  GET /research/jobs → list all runs (API + past outputs on disk)
  GET /research/{job_id} → one job with full report

CONCEPT: In-memory job store (v1)
  Live jobs in memory; persisted index at outputs/jobs_index.json
"""

import asyncio
import uuid
from datetime import datetime, timezone
from pathlib import Path
from enum import Enum
from typing import Any

from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel, Field

from insightflow.agents.runner import ResearchRunner
from insightflow.config import get_settings
from insightflow.jobs_store import (
    get_job_detail,
    list_all_jobs,
    register_memory_job,
    update_memory_job,
)
from insightflow.live import PIPELINE_STEPS, get_live, read_events_file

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
    dashboard_url: str | None = None


class ResearchJobSummary(BaseModel):
    job_id: str
    status: str
    topic: str
    created_at: str | None = None
    completed_at: str | None = None
    output_dir: str | None = None
    source: str | None = None
    error_count: int = 0


class ResearchJobListResponse(BaseModel):
    total: int
    jobs: list[ResearchJobSummary]


class ResearchJobDetail(BaseModel):
    job_id: str
    status: JobStatus | str
    topic: str
    created_at: str
    completed_at: str | None = None
    output_dir: str | None = None
    final_report: str | None = None
    report_json: dict[str, Any] | None = None
    errors: list[str] = Field(default_factory=list)
    trace_file: str | None = None


async def _run_research_job(
    job_id: str,
    topic: str,
    llm: str | None,
    search: str | None,
) -> None:
    """Background worker — updates job when done; streams steps for dashboard."""
    update_memory_job(job_id, {"status": JobStatus.running})
    try:
        runner = ResearchRunner(
            llm_provider=llm,  # type: ignore[arg-type]
            search_provider=search,  # type: ignore[arg-type]
        )
        result = await asyncio.to_thread(
            runner.run,
            topic,
            job_id,
            visual=True,
        )
        update_memory_job(
            job_id,
            {
                "status": JobStatus.completed,
                "completed_at": datetime.now(timezone.utc).isoformat(),
                "output_dir": result["output_dir"],
                "final_report": result["final_report"],
                "report_json": result["report_json"],
                "errors": result.get("errors", []),
            },
        )
    except Exception as exc:
        from insightflow.live import set_live_status

        set_live_status(job_id, "failed")
        update_memory_job(
            job_id,
            {
                "status": JobStatus.failed,
                "completed_at": datetime.now(timezone.utc).isoformat(),
                "errors": [str(exc)],
            },
        )


@router.post("", response_model=ResearchJobResponse)
async def create_research(request: ResearchRequest) -> ResearchJobResponse:
    """Enqueue a research job; poll GET /research/{job_id} for results."""
    job_id = str(uuid.uuid4())[:8]
    job = {
        "job_id": job_id,
        "status": JobStatus.pending,
        "topic": request.topic,
        "created_at": datetime.now(timezone.utc).isoformat(),
        "completed_at": None,
        "output_dir": None,
        "final_report": None,
        "report_json": None,
        "errors": [],
        "llm": request.llm,
        "search": request.search,
    }
    register_memory_job(job)
    asyncio.create_task(
        _run_research_job(job_id, request.topic, request.llm, request.search)
    )
    return ResearchJobResponse(
        job_id=job_id,
        status=JobStatus.pending,
        topic=request.topic,
        dashboard_url=f"/dashboard?job={job_id}",
    )


@router.get("/{job_id}/live")
async def get_research_live(job_id: str) -> dict[str, Any]:
    """
    Live progress for the visual dashboard (poll every ~1s while running).

    Returns pipeline step status, recent events, and errors.
    """
    settings = get_settings()
    events_path = Path(settings.output_dir) / job_id / "events.jsonl"

    live = get_live(job_id)
    events = read_events_file(events_path)
    if live and live.get("events"):
        events = live["events"][-30:]
    elif not events and events_path.exists():
        events = read_events_file(events_path)[-30:]

    job = get_job_detail(job_id, include_report=False)
    status = (
        live.get("status")
        if live
        else (job.get("status") if job else "unknown")
    )
    steps_completed = live.get("steps_completed", []) if live else []
    pipeline = []
    for step in PIPELINE_STEPS:
        sid = step["id"]
        if sid in steps_completed:
            st = "done"
        elif live and live.get("current_node") == sid:
            st = "active"
        elif live and live.get("current_node") == "increment_retry" and sid == "search":
            st = "active"
        else:
            st = "pending"
        pipeline.append({**step, "status": st})

    return {
        "job_id": job_id,
        "status": status,
        "topic": (live or job or {}).get("topic", ""),
        "current_node": (live or {}).get("current_node"),
        "pipeline": pipeline,
        "events": events,
        "errors": (live or {}).get("errors") or (job or {}).get("errors") or [],
    }


@router.get("/jobs", response_model=ResearchJobListResponse)
async def list_research_jobs(
    status: str | None = Query(
        None, description="Filter: pending, running, completed, failed, unknown"
    ),
    limit: int = Query(100, ge=1, le=500),
) -> ResearchJobListResponse:
    """
    List all research runs by job_id.

    Includes API jobs and CLI runs found under outputs/{job_id}/.
    """
    raw = list_all_jobs(status=status, limit=limit, include_reports=False)
    summaries = [
        ResearchJobSummary(
            job_id=j["job_id"],
            status=str(j.get("status", "unknown")),
            topic=j.get("topic", ""),
            created_at=j.get("created_at"),
            completed_at=j.get("completed_at"),
            output_dir=j.get("output_dir"),
            source=j.get("source"),
            error_count=len(j.get("errors") or []),
        )
        for j in raw
    ]
    return ResearchJobListResponse(total=len(summaries), jobs=summaries)


@router.get("/{job_id}", response_model=ResearchJobDetail)
async def get_research(job_id: str) -> ResearchJobDetail:
    """Get one job by id — status, report, report_json, errors."""
    job = get_job_detail(job_id, include_report=True)
    if not job:
        raise HTTPException(status_code=404, detail=f"Job {job_id} not found")
    return ResearchJobDetail(
        job_id=job["job_id"],
        status=job.get("status", "unknown"),
        topic=job.get("topic", ""),
        created_at=job.get("created_at") or "",
        completed_at=job.get("completed_at"),
        output_dir=job.get("output_dir"),
        final_report=job.get("final_report"),
        report_json=job.get("report_json"),
        errors=job.get("errors") or [],
        trace_file=job.get("trace_file"),
    )
