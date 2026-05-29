"""FastAPI application entrypoint."""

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
    return {"status": "ok", "version": __version__}
