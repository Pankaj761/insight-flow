"""
Research runner — glue between CLI/API and the LangGraph.

CONCEPT: Agent orchestrator
  Does not implement research logic itself; it:
  1) Builds LLM + search + compiled graph
  2) Calls graph.invoke(initial_state) OR graph.stream() with trace
  3) Persists outputs to disk

This is the pattern used by production apps: thin runner, fat graph.
"""

import json
import logging
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Literal

from insightflow.config import Settings, get_settings
from insightflow.graph.build import build_research_graph
from insightflow.llm.factory import get_llm
from insightflow.state import initial_state
from insightflow.jobs_store import register_memory_job
from insightflow.live import init_live, set_live_status
from insightflow.tools.search import get_search_provider
from insightflow.trace import stream_graph_with_trace

logger = logging.getLogger(__name__)


class ResearchRunner:
    """
    One instance per configuration (llm + search providers).

    Reuse for multiple topics; graph is compiled once in __init__.
    """

    def __init__(
        self,
        llm_provider: Literal["groq", "ollama"] | None = None,
        search_provider: Literal["tavily", "serper", "duckduckgo"] | None = None,
        settings: Settings | None = None,
    ):
        self.settings = settings or get_settings()
        self.llm_provider = llm_provider or self.settings.llm_provider
        self.search_provider_name = search_provider or self.settings.search_provider
        self.llm = get_llm(self.llm_provider, self.settings)
        self.search = get_search_provider(self.search_provider_name, self.settings)
        self.graph = build_research_graph(
            self.llm,
            search_provider=self.search,
            provider_name=self.search_provider_name,
        )

    def run(
        self,
        topic: str,
        run_id: str | None = None,
        *,
        trace: bool = False,
        trace_console: bool = False,
        visual: bool = False,
    ) -> dict[str, Any]:
        """
        Execute full pipeline synchronously.

        visual=True (default for API): stream graph + events.jsonl for dashboard.
        trace=True also writes trace.jsonl; trace_console prints steps in terminal.
        """
        run_id = run_id or str(uuid.uuid4())[:8]
        state = initial_state(topic, run_id)

        output_dir = Path(self.settings.output_dir) / run_id
        output_dir.mkdir(parents=True, exist_ok=True)
        events_path = output_dir / "events.jsonl"

        logger.info("Starting research run %s: %s", run_id, topic)
        stream_run = visual or trace

        if stream_run:
            init_live(run_id, topic)
            if trace_console:
                print("\n--- Graph trace (node → state keys updated) ---")
            final_state = stream_graph_with_trace(
                self.graph,
                state,
                trace_path=output_dir / "trace.jsonl" if trace else None,
                events_path=events_path,
                run_id=run_id,
                print_to_console=trace_console,
            )
            if trace_console:
                print("--- End trace ---\n")
            set_live_status(run_id, "completed")
        else:
            final_state = self.graph.invoke(state)

        report_md = final_state.get("final_report", "")
        report_json = final_state.get("report_json", {})

        (output_dir / "report.md").write_text(report_md, encoding="utf-8")
        (output_dir / "report.json").write_text(
            json.dumps(report_json, indent=2, ensure_ascii=False),
            encoding="utf-8",
        )
        (output_dir / "state_snapshot.json").write_text(
            json.dumps(
                {
                    "topic": final_state.get("topic"),
                    "urls": final_state.get("urls", []),
                    "search_queries": final_state.get("search_queries", []),
                    "validated_facts_count": len(
                        final_state.get("validated_facts", [])
                    ),
                    "errors": final_state.get("errors", []),
                },
                indent=2,
            ),
            encoding="utf-8",
        )

        logger.info("Research complete. Output: %s", output_dir)
        register_memory_job(
            {
                "job_id": run_id,
                "status": "completed",
                "topic": topic,
                "created_at": datetime.now(timezone.utc).isoformat(),
                "completed_at": datetime.now(timezone.utc).isoformat(),
                "output_dir": str(output_dir),
                "errors": final_state.get("errors", []),
                "source": "cli",
            }
        )
        result: dict[str, Any] = {
            "run_id": run_id,
            "output_dir": str(output_dir),
            "final_report": report_md,
            "report_json": report_json,
            "errors": final_state.get("errors", []),
        }
        if trace:
            result["trace_file"] = str(output_dir / "trace.jsonl")
        if stream_run:
            result["events_file"] = str(events_path)
            result["dashboard_url"] = f"/dashboard?job={run_id}"
        return result
