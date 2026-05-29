"""
FastAPI application — HTTP API around the same research graph as the CLI.

CONCEPT: Production-style serving
  Long-running research jobs should not block HTTP threads.
  routes.py uses asyncio.create_task + asyncio.to_thread for that pattern.

Docs UI: http://localhost:8000/docs
"""

from fastapi import FastAPI

from insightflow import __version__
from insightflow.api.routes import router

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
