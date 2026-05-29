#!/usr/bin/env python3
"""
Example 05 — Run the full research graph (thin wrapper).

CONCEPT: End-to-end workflow
  Same as `insightflow research` but from a script you can debug in the IDE.

Run:
  python examples/05_run_graph.py
  python examples/05_run_graph.py "short topic" --trace

Flags:
  --trace   Write outputs/{id}/trace.jsonl and print steps
  --llm ollama|groq
  --search duckduckgo|tavily|serper
"""

import sys

from insightflow.agents.runner import ResearchRunner


def main() -> None:
    args = sys.argv[1:]
    trace = "--trace" in args
    args = [a for a in args if a != "--trace"]

    llm = search = None
    positional = []
    i = 0
    while i < len(args):
        if args[i] == "--llm" and i + 1 < len(args):
            llm = args[i + 1]
            i += 2
        elif args[i] == "--search" and i + 1 < len(args):
            search = args[i + 1]
            i += 2
        else:
            positional.append(args[i])
            i += 1

    topic = positional[0] if positional else "India jet engine manufacturing challenges"

    print(f"Topic:  {topic}")
    print(f"LLM:    {llm or '(from .env)'}")
    print(f"Search: {search or '(from .env)'}")
    print(f"Trace:  {trace}\n")

    runner = ResearchRunner(
        llm_provider=llm,  # type: ignore[arg-type]
        search_provider=search,  # type: ignore[arg-type]
    )
    result = runner.run(topic, trace=trace, trace_console=trace)

    print(f"\nDone: {result['output_dir']}")
    if result.get("trace_file"):
        print(f"Trace: {result['trace_file']}")
    print(f"Preview:\n{result['final_report'][:400]}...")


if __name__ == "__main__":
    main()
