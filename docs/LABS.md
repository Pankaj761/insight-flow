# InsightFlow — Hands-on labs

Exercises to learn by changing code. Do them in order after reading [LEARNING_GUIDE.md](LEARNING_GUIDE.md).

**Tips:** Use `--trace` on CLI runs. Compare `trace.jsonl` before/after changes.

---

## Lab 0 — Baseline run

**Goal:** Know what “normal” looks like.

```bash
source .venv/bin/activate
pytest tests/ -v
insightflow research "India jet engine challenges" --llm ollama --search duckduckgo --trace
```

**Check:**

- [ ] `outputs/{id}/trace.jsonl` exists
- [ ] Each line has `"node"` and `"update_keys"`
- [ ] `report.md` has sections and sources

**Questions:**

1. Which node first writes `search_queries`?
2. Which node writes `validated_facts`?
3. How many steps in `trace.jsonl`? (count lines)

<details>
<summary>Answers</summary>

1. `planner`  
2. `validate`  
3. Varies (retries add `increment_retry` + extra `search`); typically ~10–15 lines

</details>

---

## Lab 1 — Search only (no graph)

**Goal:** Understand the search tool in isolation.

```bash
python examples/01_search_only.py "Kaveri jet engine India"
```

**Exercise A:** Change `max_results=5` to `2` in the script. Run again.

**Exercise B:** In `.env`, set `SEARCH_PROVIDER=tavily` (if you have a key). Run again. Compare snippet quality.

---

## Lab 2 — Scrape one page

**Goal:** See raw text extraction.

```bash
python examples/02_scrape_one_url.py https://en.wikipedia.org/wiki/Gas-turbine_engine
```

**Exercise:** Pick a news URL from Lab 1. Scrape it. If it fails, read `error` — why? (paywall, JS-only site, PDF?)

---

## Lab 3 — Trace the graph

**Goal:** Read `trace.jsonl` like a debugger.

```bash
insightflow research "electric vehicles in India" --llm ollama --search duckduckgo --trace
cat outputs/$(ls -t outputs | head -1)/trace.jsonl
```

**Exercise:** Draw on paper: node order from trace. Mark where `urls` and `validated_facts` first appear.

---

## Lab 4 — Change MAX_URLS

**Goal:** See how config limits behavior.

1. In `.env`, set `MAX_URLS=2`
2. Run research with `--trace`
3. Open `state_snapshot.json` — how many URLs?

**Exercise:** Set `MAX_URLS=15`. What changes in runtime and report quality?

Reset to `8` when done.

---

## Lab 5 — Break and fix search

**Goal:** Understand router retries.

1. Temporarily break search: in `.env` set invalid `TAVILY_API_KEY` and `SEARCH_PROVIDER=tavily`
2. Run with `--trace`
3. Observe `retry_search` and `increment_retry` in trace (or `end_early`)

**Fix:** Switch to `SEARCH_PROVIDER=duckduckgo` or fix the key.

---

## Lab 6 — Planner fallback

**Goal:** See degrade path when LLM fails.

1. Stop Ollama (or unset `GROQ_API_KEY` if using groq)
2. Run `python examples/03_planner_only.py "test topic"`
3. Note fallback queries in output

**Exercise:** Read `_fallback_queries()` in `nodes/planner.py`. Add a fifth template query. Run again (with LLM still off).

---

## Lab 7 — Mini RAG

**Goal:** Index and retrieve without full pipeline.

```bash
ollama pull nomic-embed-text
python examples/04_rag_mini.py
```

**Exercise:** Add a third chunk about "precision manufacturing tolerances" in the script. Re-run. Does retrieval rank it for query "manufacturing precision"?

---

## Lab 8 — Add a log line to one node

**Goal:** Prove you understand node I/O.

1. Open `insightflow/nodes/search_node.py`
2. After collecting URLs, add:  
   `logger.info("search_node found %d new URLs", len(new_urls))`
3. Run: `insightflow research "test" --llm ollama --search duckduckgo -v`

**Exercise:** Which state keys does `search_node` return? (check trace `update_keys` for `search`)

---

## Lab 9 — Structured output experiment

**Goal:** See Pydantic + LLM.

```bash
python examples/03_planner_only.py "quantum computing in 2025"
```

**Exercise:** Open `schemas.py` → `PlannerOutput`. Change `max_length=6` to `3`. Run planner again. What happens?

---

## Lab 10 — API job lifecycle

**Goal:** Same graph, different entry point.

```bash
# terminal 1
insightflow serve --port 8000

# terminal 2
curl -s -X POST http://localhost:8000/research \
  -H "Content-Type: application/json" \
  -d '{"topic":"India space program","llm":"ollama","search":"duckduckgo"}' | jq

# poll JOB_ID from response
curl -s http://localhost:8000/research/JOB_ID | jq .status,.output_dir
```

**Exercise:** Where does the API store jobs? (hint: in-memory dict in `api/routes.py`)

---

## Challenge labs (harder)

### Challenge A — Broader queries on retry

Modify `search_node` so when `retry_count > 0`, it appends `" overview"` to each query. Run with broken scrape or empty search and observe trace.

### Challenge B — Minimum confidence filter

After `validate_node`, add logic (new small node or inside validate) to drop facts with `confidence < 0.5`. Requires editing `graph/build.py` if you add a node.

### Challenge C — Critic node

Add node `critic` between `validate` and `rag` that adds an error if fewer than 3 facts. Wire in `build.py`. Learn: `add_node` + `add_edge`.

---

## Lab checklist (track progress)

| Lab | Done |
|-----|------|
| 0 Baseline + trace | ☐ |
| 1 Search only | ☐ |
| 2 Scrape | ☐ |
| 3 Read trace.jsonl | ☐ |
| 4 MAX_URLS | ☐ |
| 5 Retry routing | ☐ |
| 6 Planner fallback | ☐ |
| 7 Mini RAG | ☐ |
| 8 Log in node | ☐ |
| 9 Planner schema | ☐ |
| 10 API | ☐ |

When all checked, read `graph/build.py` once more — it should feel familiar.
