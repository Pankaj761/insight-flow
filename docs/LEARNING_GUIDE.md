# InsightFlow — Learning Guide (End to End)

This document is your **map** for learning agentic AI by reading and running this codebase. Read it top to bottom once, then use the [chapter-by-chapter path](#7-learn-in-order-recommended) to go deep.

**In-code explanations:** Every main module has a docstring at the top explaining **what it is for**, **why we use it**, and **which concept** it teaches (e.g. structured state, RAG, routing). Open any file under `insightflow/` and read the header comment first.

| Extra learning material | File |
|-------------------------|------|
| Glossary (terms → files) | [docs/GLOSSARY.md](GLOSSARY.md) |
| Hands-on exercises | [docs/LABS.md](LABS.md) |
| Small single-concept scripts | [examples/README.md](../examples/README.md) |
| Per-node run log | `outputs/{run_id}/trace.jsonl` via `--trace` |

---

## 1. What this project is

**InsightFlow** is a small but complete **research agent**:

1. You give a **topic** (e.g. *"Why India struggles in jet engine manufacturing"*).
2. The system **plans** search queries, **searches** the web, **scrapes** pages, **validates** facts, uses **RAG** for context, **summarizes**, and writes a **report** with citations.

It is built to teach patterns used in real products (Perplexity-style research, copilots, enterprise agents):

| Concept | Where you see it in InsightFlow |
|---------|----------------------------------|
| Workflow graph | LangGraph `StateGraph` in `insightflow/graph/build.py` |
| Shared state | `insightflow/state.py` |
| Agents / nodes | `insightflow/nodes/*.py` |
| Tools | `insightflow/tools/*.py` |
| Structured output | `insightflow/schemas.py` + `insightflow/utils.py` |
| Routing & retries | `insightflow/graph/router.py` |
| RAG | `insightflow/tools/rag.py` |
| CLI + API | `insightflow/cli.py`, `insightflow/api/` |

---

## 2. High-level architecture

```text
                    ┌─────────────────────────────────────────┐
                    │           ResearchState (shared)         │
                    │  topic, urls, chunks, facts, memory, ...   │
                    └─────────────────────────────────────────┘
                                        ▲
        ┌───────────────────────────────┼───────────────────────────────┐
        │                               │                               │
   planner ──► search ──► [router] ──► scrape ──► extract ──► validate
        │          │         │                                              │
        │          │    retry? └──► back to search                           │
        │          │                                                         ▼
        │          │                                                    rag ──► summarize ──► report ──► END
        │          │
        └──────────┴── LLM (Groq or Ollama) + Search (Tavily / Serper / DuckDuckGo)
```

**Entry points** (where execution starts):

| Entry | File | Command |
|-------|------|---------|
| CLI | `insightflow/cli.py` | `insightflow research "topic"` |
| API | `insightflow/api/main.py` | `insightflow serve` then `POST /research` |
| Programmatic | `insightflow/agents/runner.py` | `ResearchRunner().run(topic)` |

All paths compile the same graph via `build_research_graph()` in `insightflow/graph/build.py`.

---

## 3. Project map — what lives where

```text
InsightFlow/
├── docs/
│   ├── LEARNING_GUIDE.md          ← you are here
│   ├── GLOSSARY.md                ← terms cheat sheet
│   └── LABS.md                    ← hands-on exercises
├── examples/                      ← run one concept at a time (01–05)
├── .env.example                   ← copy to .env and fill keys
├── pyproject.toml                 ← dependencies + `insightflow` CLI command
├── README.md                      ← quick start (short)
│
├── insightflow/                   ← main Python package
│   ├── config.py                  ← env settings (API keys, providers, limits)
│   ├── state.py                   ← ResearchState + initial_state()
│   ├── schemas.py                 ← Pydantic: Fact, Source, ReportOutput, ...
│   ├── utils.py                   ← invoke_structured() with JSON fallback
│   ├── cli.py                     ← Typer: research, serve
│   │
│   ├── llm/
│   │   └── factory.py             ← get_llm(), get_embeddings()
│   │
│   ├── tools/
│   │   ├── search.py              ← Tavily, Serper, DuckDuckGo
│   │   ├── scrape.py              ← httpx + trafilatura
│   │   └── rag.py                 ← Chroma + Ollama embeddings
│   │
│   ├── nodes/                     ← one file = one graph step
│   │   ├── planner.py             ← generate search queries
│   │   ├── search_node.py         ← run search, collect URLs
│   │   ├── scrape_node.py         ← fetch page text
│   │   ├── extract_node.py        ← normalize chunks
│   │   ├── validate_node.py       ← LLM extracts validated facts
│   │   ├── rag_node.py            ← index + retrieve context
│   │   ├── summarize_node.py      ← rolling memory summary
│   │   └── report_node.py         ← final markdown + JSON
│   │
│   ├── graph/
│   │   ├── router.py              ← conditional edges (retry / end_early)
│   │   └── build.py               ← wires nodes into StateGraph
│   │
│   ├── agents/
│   │   └── runner.py              ← runs graph, saves outputs/{run_id}/
│   ├── trace.py                   ← stream graph → trace.jsonl (--trace)
│   │
│   └── api/
│       ├── main.py                ← FastAPI app + /health
│       └── routes.py              ← POST/GET /research (in-memory jobs)
│
├── examples/                      ← 01–05 single-concept scripts
├── tests/                         ← automated verification
│   ├── test_router.py
│   ├── test_search_duckduckgo.py
│   ├── test_graph_smoke.py
│   └── test_trace.py
│
└── outputs/                       ← created per run (gitignored)
    └── {run_id}/
        ├── report.md
        ├── report.json
        ├── state_snapshot.json
        └── trace.jsonl              ← with CLI --trace only
```

After a run with RAG, you may also see `.chroma/` at the project root (vector DB files).

---

## 4. The shared state — read this first

**File:** [`insightflow/state.py`](../insightflow/state.py)

Every node receives `state` and returns a **partial update** (a dict). LangGraph merges updates into `ResearchState`.

Important fields:

| Field | Meaning |
|-------|---------|
| `topic` | Your research question |
| `search_queries` | Planner output (list grows via `operator.add`) |
| `urls` / `sources` | Pages found by search |
| `extracted_chunks` | Scraped text per URL |
| `validated_facts` | Claims + confidence + supporting URLs |
| `memory` | Running summary string |
| `retry_count` | How many search retries happened |
| `errors` | Non-fatal issues along the way |
| `final_report` / `report_json` | End artifacts |

**Learning exercise:** Open `state.py` and trace which nodes in `nodes/` write to which keys.

---

## 5. Node-by-node — what each step does

Read in pipeline order. For each file, find the function named `*_node`.

| Order | File | Function | Teaches |
|-------|------|----------|---------|
| 1 | `nodes/planner.py` | `planner_node` | LLM planning; fallback queries if LLM fails |
| 2 | `nodes/search_node.py` | `search_node` | Calling a search **tool** (provider pattern) |
| 3 | `graph/router.py` | `route_after_search` | **Conditional routing** + retries |
| 4 | `nodes/scrape_node.py` | `scrape_node` | HTTP fetch + HTML → text |
| 5 | `nodes/extract_node.py` | `extract_node` | Normalizing structured chunks |
| 6 | `nodes/validate_node.py` | `validate_node` | Structured facts from LLM |
| 7 | `nodes/rag_node.py` | `rag_node` | Embed, store, retrieve |
| 8 | `nodes/summarize_node.py` | `summarize_node` | Agent **memory** |
| 9 | `nodes/report_node.py` | `report_node` | Final structured report |

**Graph wiring:** [`insightflow/graph/build.py`](../insightflow/graph/build.py) — see `add_node`, `add_edge`, `add_conditional_edges`.

---

## 6. Setup (one time)

```bash
cd /Users/pankaj/Documents/InsightFlow

# Virtual environment (if not already done)
python3 -m venv .venv
source .venv/bin/activate

# Install package + dev tools
pip install -e ".[dev]"

# Configuration
cp .env.example .env
```

Edit `.env`:

| Variable | Required when | Notes |
|----------|----------------|-------|
| `GROQ_API_KEY` | `LLM_PROVIDER=groq` | Fast cloud LLM |
| `TAVILY_API_KEY` | `SEARCH_PROVIDER=tavily` | Best search for agents |
| `SERPER_API_KEY` | `SEARCH_PROVIDER=serper` | Google-style JSON API |
| *(none)* | `SEARCH_PROVIDER=duckduckgo` | Free; good for local learning |
| Ollama running | `LLM_PROVIDER=ollama` | `ollama serve` |
| `ollama pull nomic-embed-text` | RAG step | Embeddings for Chroma |

**Your Ollama models** (from your machine): `llama3.1:8b-instruct-q4_K_M`, `mistral`, etc. Set `OLLAMA_MODEL` in `.env` to match what you use.

---

## 7. Learn in order (recommended)

Do each step: **read file → run command → inspect output**.

### Chapter 1 — State (15 min)

- **Read:** `insightflow/state.py`, `insightflow/schemas.py`
- **Run:** nothing yet
- **Check:** You can explain what `Annotated[list[str], operator.add]` does

### Chapter 2 — Search tool (20 min)

- **Read:** `insightflow/tools/search.py` (Protocol + 3 classes)
- **Run:**
  ```bash
  pytest tests/test_search_duckduckgo.py -v
  ```
- **Check:** Tests pass; you see how `SearchResult` is built from raw API/DDG data

### Chapter 3 — Scrape tool (15 min)

- **Read:** `insightflow/tools/scrape.py`
- **Run** (Python REPL):
  ```bash
  python -c "from insightflow.tools.scrape import scrape_url; p=scrape_url('https://en.wikipedia.org/wiki/Jet_engine'); print(p.success, p.title[:50], len(p.text))"
  ```
- **Check:** `success=True` and `len(text) > 1000` for Wikipedia

### Chapter 4 — Planner node (20 min)

- **Read:** `insightflow/nodes/planner.py`, `insightflow/utils.py`
- **Run:** full pipeline once (short topic) — see Chapter 8
- **Check:** `outputs/{run_id}/state_snapshot.json` contains `search_queries`

### Chapter 5 — Graph & routing (25 min)

- **Read:** `insightflow/graph/build.py`, `insightflow/graph/router.py`
- **Run:**
  ```bash
  pytest tests/test_router.py tests/test_graph_smoke.py -v
  ```
- **Check:** Understand when `retry_search` vs `scrape` vs `end_early` is chosen

### Chapter 6 — RAG (20 min)

- **Read:** `insightflow/tools/rag.py`, `insightflow/nodes/rag_node.py`
- **Run:** one full research run with Ollama
- **Check:** `.chroma/` folder appears; `memory` in state snapshot may include retrieved context

### Chapter 7 — Runner & outputs (15 min)

- **Read:** `insightflow/agents/runner.py`
- **Check:** After a run, open `outputs/{run_id}/report.md` and `report.json`

### Chapter 8 — API (20 min)

- **Read:** `insightflow/api/routes.py`, `insightflow/api/main.py`
- **Run:** see [Section 9 — API verification](#9-run-the-api)

### Chapter 9 — Full pipeline (30–60 min)

- **Read:** skim all `nodes/` once
- **Run:** see [Section 8 — CLI verification](#8-run-a-full-research-job-cli)

---

## 8. Run a full research job (CLI)

### Option A — Fully local (no paid APIs)

```bash
cd /Users/pankaj/Documents/InsightFlow
source .venv/bin/activate

# Terminal 1: ensure Ollama is running
ollama serve

# Terminal 2: run research
insightflow research "Why India struggles in jet engine manufacturing" \
  --llm ollama \
  --search duckduckgo \
  --verbose
```

### Option B — Groq + Tavily (faster, needs keys in `.env`)

```bash
insightflow research "Why India struggles in jet engine manufacturing" \
  --llm groq \
  --search tavily \
  --verbose
```

### What to verify after CLI run

1. Terminal prints `Done! Run ID: xxxxxxxx`
2. Folder exists: `outputs/xxxxxxxx/`
3. **`report.md`** — readable sections (summary, findings, sources)
4. **`report.json`** — structured `validated_facts`, `sources`, `generated_at`
5. **`state_snapshot.json`** — `urls`, `search_queries`, `errors` (warnings are OK)

**Expected duration:** roughly 2–10 minutes depending on LLM, number of URLs, and network.

**If search returns no URLs:** router retries up to `MAX_RETRIES` (default 2). Check network or try `--search tavily` with a key.

**If RAG fails:** ensure `ollama pull nomic-embed-text` and Ollama is running; other steps can still complete.

---

## 9. Run the API

```bash
cd /Users/pankaj/Documents/InsightFlow
source .venv/bin/activate

insightflow serve --port 8000
# Or: uvicorn insightflow.api.main:app --reload --port 8000
```

**Health check:**

```bash
curl http://localhost:8000/health
# {"status":"ok","version":"0.1.0"}
```

**Start a job:**

```bash
curl -X POST http://localhost:8000/research \
  -H "Content-Type: application/json" \
  -d '{
    "topic": "Why India struggles in jet engine manufacturing",
    "llm": "ollama",
    "search": "duckduckgo"
  }'
# {"job_id":"abc12345","status":"pending","topic":"..."}
```

**Poll until complete** (replace `JOB_ID`):

```bash
curl http://localhost:8000/research/JOB_ID
```

When `"status": "completed"`, the response includes `final_report`, `report_json`, and `output_dir`.

**Interactive docs:** open http://localhost:8000/docs in a browser.

---

## 10. Run tests (automated verification)

From project root with venv active:

```bash
cd /Users/pankaj/Documents/InsightFlow
source .venv/bin/activate
pytest tests/ -v
```

### What each test file checks

| Test file | What it proves |
|-----------|----------------|
| `tests/test_router.py` | Retry vs scrape vs end_early routing logic |
| `tests/test_search_duckduckgo.py` | DuckDuckGo result parsing (mocked, no network) |
| `tests/test_graph_smoke.py` | Graph compiles; extract node works; fallback queries |

**Expected:** `12 passed` (approx.)

**Run a single file:**

```bash
pytest tests/test_router.py -v
```

**Note:** Live DuckDuckGo search is not required for CI; parsing is tested with mocks.

---

## 11. Verification checklist (end to end)

Use this after setup or when you change code.

| Step | Command / action | Pass criteria |
|------|------------------|---------------|
| 1 | `pip install -e ".[dev]"` | No errors |
| 2 | `pytest tests/ -v` | All tests pass |
| 3 | `insightflow --help` | Shows `research` and `serve` |
| 4 | `curl localhost:8000/health` (with server up) | `status: ok` |
| 5 | `insightflow research "short test topic" --llm ollama --search duckduckgo` | Creates `outputs/{id}/report.md` |
| 6 | Open `report.json` | Has `topic`, `sources`, `generated_at` |
| 7 | (Optional) Groq + Tavily run | Faster; needs keys in `.env` |

---

## 12. How data flows (trace one run)

1. **CLI** [`cli.py`](../insightflow/cli.py) → `ResearchRunner.run(topic)`
2. **Runner** [`runner.py`](../insightflow/agents/runner.py) → `initial_state()` → `graph.invoke(state)`
3. **Planner** adds `search_queries`
4. **Search** adds `urls` + `sources`
5. **Router** → scrape or retry
6. **Scrape** adds `extracted_chunks`
7. **Validate** adds `validated_facts`
8. **RAG** updates `memory`
9. **Summarize** updates `memory`
10. **Report** sets `final_report` + `report_json`
11. **Runner** writes files under `outputs/{run_id}/`

**Better exercise:** Run with `--trace` and open `trace.jsonl` (no code changes needed):

```bash
insightflow research "your topic" --llm ollama --search duckduckgo --trace
cat outputs/$(ls -t outputs | head -1)/trace.jsonl
```

Each line is JSON: `node`, `update_keys`, and a summary of what that step wrote.

---

## 13. Trace mode (see every graph step)

**CONCEPT:** `graph.stream()` vs `graph.invoke()`

- `invoke()` — runs to END, returns final state only (fast, normal runs)
- `stream()` — yields after **each node** (best for learning)

```bash
insightflow research "India jet engine challenges" \
  --llm ollama --search duckduckgo --trace
```

Output: `outputs/{run_id}/trace.jsonl`

Example line:

```json
{"step": 2, "node": "search", "update_keys": ["urls", "sources"], "update": {"urls_added": 5}}
```

Read the trace alongside [LABS.md](LABS.md) Lab 3.

---

## 14. Example scripts (one concept each)

Run from project root:

```bash
python examples/01_search_only.py "your query"
python examples/02_scrape_one_url.py https://en.wikipedia.org/wiki/Jet_engine
python examples/03_planner_only.py "your topic"
python examples/04_rag_mini.py
python examples/05_run_graph.py "topic" --trace
```

See [examples/README.md](../examples/README.md) for what each teaches.

---

## 15. Glossary and labs

- **[GLOSSARY.md](GLOSSARY.md)** — agent, state, reducer, RAG, router, etc. with file pointers
- **[LABS.md](LABS.md)** — 10+ exercises (change MAX_URLS, read trace, break search, API poll)

---

## 16. Configuration reference

From [`.env.example`](../.env.example):

| Setting | Default | Purpose |
|---------|---------|---------|
| `LLM_PROVIDER` | `groq` | `groq` or `ollama` |
| `GROQ_MODEL` | `llama-3.3-70b-versatile` | Groq chat model |
| `OLLAMA_MODEL` | `llama3.1:8b-instruct-q4_K_M` | Local chat model |
| `SEARCH_PROVIDER` | `duckduckgo` | `tavily`, `serper`, `duckduckgo` |
| `MAX_URLS` | `8` | Cap pages per run |
| `MAX_RETRIES` | `2` | Search/scrape retry limit |
| `OUTPUT_DIR` | `./outputs` | Report output base |

CLI flags `--llm` and `--search` override env for that run only.

---

## 17. Troubleshooting

| Problem | Likely cause | Fix |
|---------|--------------|-----|
| `GROQ_API_KEY is required` | Missing key | Add to `.env` or use `--llm ollama` |
| `TAVILY_API_KEY required` | Wrong search provider | Use `--search duckduckgo` or add key |
| Ollama connection error | Ollama not running | `ollama serve` |
| RAG / embedding error | Missing embed model | `ollama pull nomic-embed-text` |
| No URLs found | Search blocked / rate limit | Retry; try Tavily; check network |
| Empty `report.md` | Early `end_early` | Read `errors` in `state_snapshot.json` |
| Tests fail on import | Venv not active | `source .venv/bin/activate` |

---

## 18. What to build next (Phase 2)

Ideas to extend learning (not implemented yet):

- SQLite job store for API instead of in-memory dict
- PDF scraping
- Postgres checkpointing for long runs
- Compare two topics in one report

---

## 19. Quick reference commands

```bash
# Activate
cd /Users/pankaj/Documents/InsightFlow && source .venv/bin/activate

# Tests
pytest tests/ -v

# Local research (with step-by-step trace)
insightflow research "your topic" --llm ollama --search duckduckgo --trace

# Example scripts
python examples/01_search_only.py

# API
insightflow serve --port 8000

# View latest report (macOS)
ls -t outputs | head -1 | xargs -I{} open outputs/{}/report.md
```

---

## 20. Related reading order (files only)

1. `state.py` → `schemas.py` → `config.py`
2. `tools/search.py` → `tools/scrape.py` → `tools/rag.py`
3. `nodes/planner.py` → … → `nodes/report_node.py`
4. `graph/router.py` → `graph/build.py`
5. `agents/runner.py` → `cli.py` → `api/routes.py`

When stuck, search the repo for the state key you care about (e.g. `validated_facts`) and see which node writes it.

Happy learning.
