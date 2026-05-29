"""
FastAPI application — HTTP API around the same research graph as the CLI.

CONCEPT: Production-style serving
  Long-running research jobs should not block HTTP threads.
  routes.py uses asyncio.create_task + asyncio.to_thread for that pattern.

Docs UI: http://localhost:8000/docs
Live dashboard: http://localhost:8000/dashboard
"""

from pathlib import Path

from fastapi import FastAPI
from fastapi.responses import FileResponse

from insightflow import __version__
from insightflow.api.routes import router

_STATIC = Path(__file__).parent / "static"

app = FastAPI(
    title="InsightFlow",
    description="AI Research Agent System — research topics and generate validated reports",
    version=__version__,
)

app.include_router(router)


@app.get("/health")
async def health() -> dict:
    """Liveness check for deployments and manual verification."""
    return {"status": "ok", "version": __version__}


@app.get("/dashboard")
async def dashboard() -> FileResponse:
    """Visual live view of research pipeline steps (polls /research/{job_id}/live)."""
    return FileResponse(_STATIC / "dashboard.html")
