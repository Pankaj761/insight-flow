"""
Job index — list all research runs by job_id (API + CLI outputs on disk).

CONCEPT: Job registry
  API keeps live jobs in memory; completed runs also live under outputs/{job_id}/.
  This module merges both so you can list every run after restart.

Index file: outputs/jobs_index.json
"""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from insightflow.config import get_settings

# In-memory jobs (API runs while server is up) — synced from api/routes
_memory_jobs: dict[str, dict[str, Any]] = {}


def register_memory_job(job: dict[str, Any]) -> None:
    """Called when API creates or updates a job."""
    job_id = job.get("job_id")
    if job_id:
        _memory_jobs[job_id] = job
        _persist_index()


def get_memory_job(job_id: str) -> dict[str, Any] | None:
    return _memory_jobs.get(job_id)


def update_memory_job(job_id: str, updates: dict[str, Any]) -> None:
    if job_id in _memory_jobs:
        _memory_jobs[job_id].update(updates)
        _persist_index()


def _index_path() -> Path:
    settings = get_settings()
    return Path(settings.output_dir) / "jobs_index.json"


def _persist_index() -> None:
    """Save lightweight index of all known jobs."""
    entries = list_all_jobs(include_reports=False)
    path = _index_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps({"jobs": entries, "updated_at": _now_iso()}, indent=2),
        encoding="utf-8",
    )


def _now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def _job_from_output_dir(run_dir: Path) -> dict[str, Any] | None:
    """Build job summary from outputs/{run_id}/ files."""
    run_id = run_dir.name
    snapshot = run_dir / "state_snapshot.json"
    report_json = run_dir / "report.json"

    topic = ""
    errors: list[str] = []
    if snapshot.exists():
        try:
            data = json.loads(snapshot.read_text(encoding="utf-8"))
            topic = data.get("topic", "")
            errors = data.get("errors", [])
        except (json.JSONDecodeError, OSError):
            pass

    status = "completed" if report_json.exists() else "unknown"
    report_data: dict[str, Any] | None = None
    if report_json.exists():
        try:
            report_data = json.loads(report_json.read_text(encoding="utf-8"))
            if not topic:
                topic = report_data.get("topic", "")
        except (json.OSError, json.JSONDecodeError):
            pass

    mtime = run_dir.stat().st_mtime
    completed_at = datetime.fromtimestamp(mtime, tz=timezone.utc).isoformat()

    return {
        "job_id": run_id,
        "status": status,
        "topic": topic or "(unknown topic)",
        "created_at": completed_at,
        "completed_at": completed_at if report_json.exists() else None,
        "output_dir": str(run_dir),
        "errors": errors,
        "source": "disk",
    }


def _scan_disk_jobs() -> dict[str, dict[str, Any]]:
    settings = get_settings()
    out = Path(settings.output_dir)
    if not out.exists():
        return {}
    jobs: dict[str, dict[str, Any]] = {}
    for run_dir in out.iterdir():
        if not run_dir.is_dir() or run_dir.name.startswith("."):
            continue
        job = _job_from_output_dir(run_dir)
        if job:
            jobs[job["job_id"]] = job
    return jobs


def list_all_jobs(
    *,
    status: str | None = None,
    limit: int = 100,
    include_reports: bool = False,
) -> list[dict[str, Any]]:
    """
    Merge in-memory API jobs with outputs/ on disk.

    Memory wins for status/topic when the same job_id exists in both.
    """
    merged: dict[str, dict[str, Any]] = _scan_disk_jobs()

    for job_id, job in _memory_jobs.items():
        entry = {**merged.get(job_id, {}), **job, "source": "api"}
        if not include_reports:
            entry.pop("final_report", None)
            entry.pop("report_json", None)
        merged[job_id] = entry

    jobs = list(merged.values())
    jobs.sort(key=lambda j: j.get("created_at") or "", reverse=True)

    if status:
        jobs = [j for j in jobs if j.get("status") == status]
    return jobs[:limit]


def get_job_detail(job_id: str, *, include_report: bool = True) -> dict[str, Any] | None:
    """Full job record; loads report from disk if needed."""
    job = get_memory_job(job_id)
    disk_jobs = _scan_disk_jobs()
    if job:
        result = {**disk_jobs.get(job_id, {}), **job}
    elif job_id in disk_jobs:
        result = disk_jobs[job_id]
    else:
        return None

    settings = get_settings()
    out_dir = Path(result.get("output_dir") or settings.output_dir) / job_id
    if not out_dir.exists():
        out_dir = Path(settings.output_dir) / job_id

    if include_report:
        report_md = out_dir / "report.md"
        report_json = out_dir / "report.json"
        if report_md.exists():
            result["final_report"] = report_md.read_text(encoding="utf-8")
        if report_json.exists():
            try:
                result["report_json"] = json.loads(
                    report_json.read_text(encoding="utf-8")
                )
            except json.JSONDecodeError:
                pass
        result["output_dir"] = str(out_dir)
        trace = out_dir / "trace.jsonl"
        if trace.exists():
            result["trace_file"] = str(trace)

    return result
