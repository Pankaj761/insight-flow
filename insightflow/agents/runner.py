"""Run the research graph and persist outputs."""

import json
import logging
import uuid
from pathlib import Path
from typing import Any, Literal

from insightflow.config import Settings, get_settings
from insightflow.graph.build import build_research_graph
from insightflow.llm.factory import get_llm
from insightflow.state import initial_state
from insightflow.tools.search import get_search_provider

logger = logging.getLogger(__name__)


class ResearchRunner:
    """Orchestrates a full research run."""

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

    def run(self, topic: str, run_id: str | None = None) -> dict[str, Any]:
        run_id = run_id or str(uuid.uuid4())[:8]
        state = initial_state(topic, run_id)

        logger.info("Starting research run %s: %s", run_id, topic)
        final_state = self.graph.invoke(state)

        output_dir = Path(self.settings.output_dir) / run_id
        output_dir.mkdir(parents=True, exist_ok=True)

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
        return {
            "run_id": run_id,
            "output_dir": str(output_dir),
            "final_report": report_md,
            "report_json": report_json,
            "errors": final_state.get("errors", []),
        }
