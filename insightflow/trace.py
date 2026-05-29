"""
Trace helpers — log each graph step for learning/debugging.

CONCEPT: Graph streaming
  graph.stream() yields events as each node finishes (unlike invoke() which only
  returns the end). trace.jsonl / events.jsonl record what changed after every node.

Used by: ResearchRunner; dashboard polls events.jsonl + live.py
"""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from insightflow.live import append_event_file, record_step

def summarize_partial(update: dict[str, Any]) -> dict[str, Any]:
    """Compact view of one node's state update (avoid dumping full article text)."""
    summary: dict[str, Any] = {}
    for key, value in update.items():
        if key == "search_queries" and isinstance(value, list):
            summary["search_queries"] = value
        elif key == "urls" and isinstance(value, list):
            summary["urls_added"] = len(value)
            summary["urls_sample"] = value[:3]
        elif key == "sources" and isinstance(value, list):
            summary["sources_added"] = len(value)
        elif key == "extracted_chunks" and isinstance(value, list):
            summary["chunks_added"] = len(value)
        elif key == "validated_facts" and isinstance(value, list):
            summary["facts_added"] = len(value)
        elif key == "memory" and isinstance(value, str):
            summary["memory_chars"] = len(value)
        elif key == "errors" and isinstance(value, list):
            summary["errors"] = value
        elif key == "retry_count":
            summary["retry_count"] = value
        elif key == "final_report" and isinstance(value, str):
            summary["report_chars"] = len(value)
        elif key == "report_json" and isinstance(value, dict):
            summary["report_json_keys"] = list(value.keys())
        else:
            summary[key] = value
    return summary


def state_summary(state: dict[str, Any]) -> dict[str, Any]:
    """Snapshot of full state after a step (for stream_mode=values)."""
    return {
        "topic": state.get("topic"),
        "search_query_count": len(state.get("search_queries") or []),
        "url_count": len(state.get("urls") or []),
        "source_count": len(state.get("sources") or []),
        "chunk_count": len(state.get("extracted_chunks") or []),
        "fact_count": len(state.get("validated_facts") or []),
        "memory_chars": len(state.get("memory") or ""),
        "retry_count": state.get("retry_count", 0),
        "error_count": len(state.get("errors") or []),
        "has_final_report": bool(state.get("final_report")),
    }


def write_trace_line(
    file_handle,
    *,
    step: int,
    node: str,
    update: dict[str, Any],
    state_after: dict[str, Any] | None = None,
) -> None:
    """Append one JSON line to trace.jsonl."""
    entry = {
        "step": step,
        "node": node,
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "update_keys": list(update.keys()),
        "update": summarize_partial(update),
    }
    if state_after is not None:
        entry["state_after"] = state_summary(state_after)
    file_handle.write(json.dumps(entry, ensure_ascii=False) + "\n")
    file_handle.flush()


def _emit_step(
    *,
    step: int,
    node_name: str,
    update: dict[str, Any],
    run_id: str | None,
    events_path: Path | None,
    trace_file,
) -> None:
    summary = summarize_partial(update)
    if run_id:
        record_step(run_id, node_name, update, summary)
    payload = {
        "step": step,
        "node": node_name,
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "update_keys": list(update.keys()),
        "update": summary,
    }
    if events_path:
        append_event_file(events_path, payload)
    if trace_file is not None:
        write_trace_line(trace_file, step=step, node=node_name, update=update)


def stream_graph_with_trace(
    graph,
    initial_state: dict[str, Any],
    *,
    trace_path: Path | None = None,
    events_path: Path | None = None,
    run_id: str | None = None,
    print_to_console: bool = False,
) -> dict[str, Any]:
    """
    Run the compiled graph with streaming.

    Always prefer events_path for the dashboard; trace_path is optional (--trace).
    """
    step = 0
    final_state: dict[str, Any] | None = None
    trace_ctx = trace_path.open("w", encoding="utf-8") if trace_path else None

    try:
        stream = graph.stream(initial_state, stream_mode=["updates", "values"])
        for event in stream:
            if isinstance(event, tuple) and len(event) == 2:
                mode, payload = event
            elif isinstance(event, dict):
                mode, payload = "updates", event
            else:
                continue

            if mode == "updates" and isinstance(payload, dict):
                for node_name, update in payload.items():
                    step += 1
                    _emit_step(
                        step=step,
                        node_name=node_name,
                        update=update,
                        run_id=run_id,
                        events_path=events_path,
                        trace_file=trace_ctx,
                    )
                    if print_to_console:
                        keys = ", ".join(update.keys()) or "(empty)"
                        print(f"  [{step:02d}] {node_name} → {keys}")
            elif mode == "values" and isinstance(payload, dict):
                final_state = payload
    except TypeError:
        final_state = _stream_updates_only(
            graph,
            initial_state,
            run_id=run_id,
            events_path=events_path,
            trace_file=trace_ctx,
            print_to_console=print_to_console,
        )
    finally:
        if trace_ctx is not None:
            trace_ctx.close()

    if final_state is None:
        final_state = graph.invoke(initial_state)

    return final_state


def _stream_updates_only(
    graph,
    initial_state: dict[str, Any],
    *,
    run_id: str | None,
    events_path: Path | None,
    trace_file,
    print_to_console: bool,
) -> dict[str, Any]:
    step = 0
    for chunk in graph.stream(initial_state, stream_mode="updates"):
        if not isinstance(chunk, dict):
            continue
        for node_name, update in chunk.items():
            step += 1
            _emit_step(
                step=step,
                node_name=node_name,
                update=update,
                run_id=run_id,
                events_path=events_path,
                trace_file=trace_file,
            )
            if print_to_console:
                keys = ", ".join(update.keys()) or "(empty)"
                print(f"  [{step:02d}] {node_name} → {keys}")
    return graph.invoke(initial_state)
