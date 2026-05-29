"""
Live run state for the visual dashboard (poll while a job is running).

CONCEPT: Observability
  The graph runs in a background thread; the UI polls GET /research/{id}/live
  instead of blocking until the report is ready.
"""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

# job_id → latest snapshot for fast polling
_live: dict[str, dict[str, Any]] = {}

# Canonical pipeline steps shown on the dashboard (in order)
PIPELINE_STEPS: list[dict[str, str]] = [
    {"id": "planner", "label": "Planner", "desc": "Generate search queries"},
    {"id": "search", "label": "Search", "desc": "Find URLs on the web"},
    {"id": "scrape", "label": "Scrape", "desc": "Download page content"},
    {"id": "extract", "label": "Extract", "desc": "Normalize text chunks"},
    {"id": "validate", "label": "Validate", "desc": "Extract facts with LLM"},
    {"id": "rag", "label": "RAG", "desc": "Embed & retrieve context"},
    {"id": "summarize", "label": "Summarize", "desc": "Build rolling memory"},
    {"id": "report", "label": "Report", "desc": "Write final report"},
]


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


def init_live(job_id: str, topic: str) -> None:
    _live[job_id] = {
        "job_id": job_id,
        "topic": topic,
        "status": "running",
        "current_node": "starting",
        "started_at": _now(),
        "completed_at": None,
        "steps_completed": [],
        "events": [],
        "errors": [],
    }


def set_live_status(job_id: str, status: str) -> None:
    if job_id not in _live:
        return
    _live[job_id]["status"] = status
    if status in ("completed", "failed"):
        _live[job_id]["completed_at"] = _now()


def record_step(job_id: str, node: str, update: dict[str, Any], summary: dict[str, Any]) -> None:
    """Called after each graph node finishes."""
    if job_id not in _live:
        init_live(job_id, "")

    entry = {
        "time": _now(),
        "node": node,
        "update_keys": list(update.keys()),
        "summary": summary,
    }
    if update.get("errors"):
        _live[job_id]["errors"].extend(update["errors"])

    steps = _live[job_id].setdefault("steps_completed", [])
    if node not in steps and node not in ("increment_retry",):
        steps.append(node)

    events = _live[job_id].setdefault("events", [])
    events.append(entry)
    # Keep last 50 events in memory
    _live[job_id]["events"] = events[-50:]
    _live[job_id]["current_node"] = node


def get_live(job_id: str) -> dict[str, Any] | None:
    return _live.get(job_id)


def append_event_file(events_path: Path, payload: dict[str, Any]) -> None:
    events_path.parent.mkdir(parents=True, exist_ok=True)
    with events_path.open("a", encoding="utf-8") as f:
        f.write(json.dumps(payload, ensure_ascii=False) + "\n")
        f.flush()


def read_events_file(events_path: Path) -> list[dict[str, Any]]:
    if not events_path.exists():
        return []
    events = []
    for line in events_path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if line:
            try:
                events.append(json.loads(line))
            except json.JSONDecodeError:
                continue
    return events
