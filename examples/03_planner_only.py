#!/usr/bin/env python3
"""
Example 03 — Planner agent only (structured LLM output).

CONCEPT: Planning agent + structured generation
  LLM returns PlannerOutput (list of search queries) via Pydantic schema.

Run:
  python examples/03_planner_only.py
  python examples/03_planner_only.py "Why India struggles in jet engine manufacturing"

Needs: LLM_PROVIDER in .env (ollama or groq) and Ollama running / GROQ_API_KEY set.
"""

import sys

from insightflow.llm.factory import get_llm
from insightflow.nodes.planner import planner_node
from insightflow.state import initial_state


def main() -> None:
    topic = (
        sys.argv[1]
        if len(sys.argv) > 1
        else "Why India struggles in jet engine manufacturing"
    )
    print(f"Topic: {topic}\n")

    llm = get_llm()
    state = initial_state(topic, run_id="example03")
    update = planner_node(state, llm)

    queries = update.get("search_queries", [])
    print("Generated search queries:")
    for i, q in enumerate(queries, 1):
        print(f"  {i}. {q}")

    if update.get("errors"):
        print("\nNotes:", update["errors"])


if __name__ == "__main__":
    main()
