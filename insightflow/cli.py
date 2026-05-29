"""
CLI entrypoint — run research from the terminal.

CONCEPT: Typer
  Wraps Python functions as CLI commands with --flags and help text.
  Registered in pyproject.toml as `insightflow` script.

Flow: research command → ResearchRunner → LangGraph → files in outputs/
"""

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
    trace: bool = typer.Option(
        False,
        "--trace",
        help="Write outputs/{run_id}/trace.jsonl — one line per graph node (for learning)",
    ),
    visual: bool = typer.Option(
        False,
        "--visual",
        help="Stream steps to events.jsonl; open dashboard if server is running",
    ),
) -> None:
    """Research a topic and generate a validated report."""
    _setup_logging(verbose)

    from insightflow.config import get_settings

    settings = get_settings()
    if output:
        settings.output_dir = output

    # CLI flags override .env for this run only
    llm_provider = llm or settings.llm_provider  # type: ignore[assignment]
    search_provider = search or settings.search_provider  # type: ignore[assignment]

    typer.echo(f"Researching: {topic}")
    typer.echo(f"  LLM: {llm_provider} | Search: {search_provider}")

    runner = ResearchRunner(
        llm_provider=llm_provider,  # type: ignore[arg-type]
        search_provider=search_provider,  # type: ignore[arg-type]
        settings=settings,
    )
    result = runner.run(
        topic,
        trace=trace,
        trace_console=trace or verbose,
        visual=visual or trace,
    )

    typer.echo(f"\nDone! Run ID: {result['run_id']}")
    typer.echo(f"Output: {result['output_dir']}")
    if result.get("trace_file"):
        typer.echo(f"Trace:  {result['trace_file']}")
    if result.get("events_file"):
        typer.echo(f"Events: {result['events_file']}")
    if result.get("dashboard_url"):
        typer.echo(
            f"Dashboard: http://localhost:8000{result['dashboard_url']}"
            "  (run: insightflow serve)"
        )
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
    """Start the FastAPI server (same graph as CLI, async job API)."""
    import uvicorn

    uvicorn.run(
        "insightflow.api.main:app",
        host=host,
        port=port,
        reload=reload,
    )


jobs_app = typer.Typer(help="List and inspect research runs by job_id")
app.add_typer(jobs_app, name="jobs")


@jobs_app.command("list")
def jobs_list(
    status: Optional[str] = typer.Option(
        None, "--status", help="Filter: completed, failed, running, pending"
    ),
    limit: int = typer.Option(20, "--limit", help="Max jobs to show"),
) -> None:
    """List all research runs (API + CLI) by job_id."""
    from insightflow.jobs_store import list_all_jobs

    entries = list_all_jobs(status=status, limit=limit)
    if not entries:
        typer.echo("No jobs found. Run: insightflow research \"your topic\"")
        return

    typer.echo(f"{'JOB ID':<10} {'STATUS':<12} {'SOURCE':<6} TOPIC")
    typer.echo("-" * 70)
    for j in entries:
        typer.echo(
            f"{j['job_id']:<10} {str(j.get('status', '')):<12} "
            f"{str(j.get('source', '')):<6} {j.get('topic', '')[:40]}"
        )
    typer.echo(f"\nTotal: {len(entries)}  |  Show one: insightflow jobs show <job_id>")


@jobs_app.command("show")
def jobs_show(
    job_id: str = typer.Argument(..., help="Job / run id"),
) -> None:
    """Show full result for one job_id (report path + preview)."""
    from insightflow.jobs_store import get_job_detail

    job = get_job_detail(job_id, include_report=True)
    if not job:
        typer.echo(f"Job not found: {job_id}")
        raise typer.Exit(1)

    typer.echo(f"Job ID:    {job['job_id']}")
    typer.echo(f"Status:    {job.get('status')}")
    typer.echo(f"Topic:     {job.get('topic')}")
    typer.echo(f"Output:    {job.get('output_dir')}")
    if job.get("trace_file"):
        typer.echo(f"Trace:     {job['trace_file']}")
    if job.get("errors"):
        typer.echo(f"Errors:    {len(job['errors'])}")
    report = job.get("final_report") or ""
    if report:
        typer.echo("\n--- Report preview ---")
        typer.echo(report[:800])
        if len(report) > 800:
            typer.echo("...")


if __name__ == "__main__":
    app()
