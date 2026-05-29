# InsightFlow — AI Research Agent System

Research a topic from the internet and generate a validated report with citations.

**New to this repo?** Start with the full learning guide: **[docs/LEARNING_GUIDE.md](docs/LEARNING_GUIDE.md)** — project map, what each file does, how to run, test, and verify end to end.

## Quick start

```bash
cd /Users/pankaj/Documents/InsightFlow
python -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"
cp .env.example .env   # add GROQ_API_KEY etc.

# Local (no paid search API)
insightflow research "Why India struggles in jet engine manufacturing" \
  --llm ollama --search duckduckgo

# With Groq + Tavily
insightflow research "..." --llm groq --search tavily

# API server + live visual dashboard
insightflow serve --port 8000
# Open http://localhost:8000/dashboard
```

## Documentation

| Doc | Purpose |
|-----|---------|
| [docs/LEARNING_GUIDE.md](docs/LEARNING_GUIDE.md) | **Main learning doc** — architecture, file map, chapters, run/test/verify |
| [docs/GLOSSARY.md](docs/GLOSSARY.md) | Terms (state, RAG, router, …) → which file to read |
| [docs/LABS.md](docs/LABS.md) | Hands-on exercises with checklists |
| [examples/README.md](examples/README.md) | Small scripts — one concept per file |
| [.env.example](.env.example) | Environment variables |

**Visual dashboard (see each step live when using the API):**

```bash
insightflow serve --port 8000
# Browser: http://localhost:8000/dashboard
```

**Trace in terminal / files:**

```bash
insightflow research "your topic" --llm ollama --search duckduckgo --trace
# → outputs/{run_id}/trace.jsonl
```

## Learning curriculum (short)

| # | Concept | Module | Try it |
|---|---------|--------|--------|
| 1 | Structured state & reducers | `insightflow/state.py` | Read `ResearchState` |
| 2 | Tool orchestration | `insightflow/tools/search.py` | `pytest tests/test_search_duckduckgo.py` |
| 3 | Planning agent | `insightflow/nodes/planner.py` | Run CLI, inspect `search_queries` in output |
| 4 | Graph + routing | `insightflow/graph/` | `pytest tests/test_router.py` |
| 5 | Full pipeline | `insightflow/graph/build.py` | `insightflow research "topic"` |
| 6 | RAG | `insightflow/tools/rag.py` | Check `.chroma/` after a run |
| 7 | API | `insightflow/api/` | `curl` POST/GET `/research` |

Details and exercises for each chapter are in [docs/LEARNING_GUIDE.md](docs/LEARNING_GUIDE.md).

## Workflow

```
START → Planner → Search → [retry?] → Scrape → Extract → Validate → RAG → Summarize → Report → END
```

## Environment variables

See [`.env.example`](.env.example). Key settings:

- `LLM_PROVIDER`: `groq` | `ollama`
- `SEARCH_PROVIDER`: `tavily` | `serper` | `duckduckgo`
- `MAX_URLS`, `MAX_RETRIES`

## Outputs

Each run writes to `outputs/{run_id}/`:

- `report.md` — human-readable report
- `report.json` — structured facts and citations
- `trace.jsonl` — per-node log (with `--trace` only)

## Phase 2 ideas

- LangGraph Postgres checkpointing
- PDF extraction
- SSE streaming from FastAPI
