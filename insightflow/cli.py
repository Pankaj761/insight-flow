"""CLI entrypoint for InsightFlow."""

import logging
from typing import Optional

import typer

from insightflow.agents.runner import ResearchRunner

app = typer.Typer(
    name="insightflow",
    help="InsightFlow — AI Research Agent System",
    no_args_is_help=True,
)


def _setup_logging(verbose: bool) -> None:
    level = logging.DEBUG if verbose else logging.INFO
    logging.basicConfig(
        level=level,
        format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    )


@app.command()
def research(
    topic: str = typer.Argument(..., help="Research topic"),
    llm: Optional[str] = typer.Option(
        None, "--llm", help="LLM provider: groq | ollama"
    ),
    search: Optional[str] = typer.Option(
        None, "--search", help="Search provider: tavily | serper | duckduckgo"
    ),
    output: Optional[str] = typer.Option(
        None, "--output", help="Output directory base path"
    ),
    verbose: bool = typer.Option(False, "--verbose", "-v"),
) -> None:
    """Research a topic and generate a validated report."""
    _setup_logging(verbose)

    from insightflow.config import get_settings

    settings = get_settings()
    if output:
        settings.output_dir = output

    llm_provider = llm or settings.llm_provider  # type: ignore[assignment]
    search_provider = search or settings.search_provider  # type: ignore[assignment]

    typer.echo(f"Researching: {topic}")
    typer.echo(f"  LLM: {llm_provider} | Search: {search_provider}")

    runner = ResearchRunner(
        llm_provider=llm_provider,  # type: ignore[arg-type]
        search_provider=search_provider,  # type: ignore[arg-type]
        settings=settings,
    )
    result = runner.run(topic)

    typer.echo(f"\nDone! Run ID: {result['run_id']}")
    typer.echo(f"Output: {result['output_dir']}")
    if result.get("errors"):
        typer.echo(f"Warnings: {len(result['errors'])} issue(s)")
        for err in result["errors"][:5]:
            typer.echo(f"  - {err}")

    report_preview = result.get("final_report", "")[:500]
    if report_preview:
        typer.echo("\n--- Report preview ---")
        typer.echo(report_preview)
        if len(result.get("final_report", "")) > 500:
            typer.echo("...")


@app.command()
def serve(
    host: str = typer.Option("0.0.0.0", help="Bind host"),
    port: int = typer.Option(8000, help="Bind port"),
    reload: bool = typer.Option(False, help="Enable auto-reload"),
) -> None:
    """Start the FastAPI server."""
    import uvicorn

    uvicorn.run(
        "insightflow.api.main:app",
        host=host,
        port=port,
        reload=reload,
    )


if __name__ == "__main__":
    app()
