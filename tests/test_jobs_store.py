"""Tests for job listing by job_id."""

import json
from pathlib import Path

from insightflow.jobs_store import get_job_detail, list_all_jobs, register_memory_job


def test_list_includes_memory_job(tmp_path, monkeypatch):
    monkeypatch.setenv("OUTPUT_DIR", str(tmp_path))
    from insightflow.config import get_settings

    get_settings.cache_clear()

    register_memory_job(
        {
            "job_id": "abc12345",
            "status": "completed",
            "topic": "test topic",
            "created_at": "2025-01-01T00:00:00+00:00",
            "source": "api",
        }
    )

    jobs = list_all_jobs(limit=10)
    ids = [j["job_id"] for j in jobs]
    assert "abc12345" in ids


def test_get_job_detail_from_disk(tmp_path, monkeypatch):
    monkeypatch.setenv("OUTPUT_DIR", str(tmp_path))
    from insightflow.config import get_settings

    get_settings.cache_clear()

    run_dir = tmp_path / "diskrun1"
    run_dir.mkdir()
    (run_dir / "state_snapshot.json").write_text(
        json.dumps({"topic": "disk topic", "errors": []}),
        encoding="utf-8",
    )
    (run_dir / "report.json").write_text(
        json.dumps({"topic": "disk topic", "executive_summary": "hi"}),
        encoding="utf-8",
    )
    (run_dir / "report.md").write_text("# Report\n\nBody", encoding="utf-8")

    job = get_job_detail("diskrun1")
    assert job is not None
    assert job["topic"] == "disk topic"
    assert "final_report" in job
