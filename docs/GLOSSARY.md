# InsightFlow — Glossary

Short definitions with **where to look in the codebase**.

---

## A

**Agent**  
A component that uses an LLM to decide or generate something. In InsightFlow, each graph *node* that calls the LLM (planner, validate, summarize, report) acts like a small agent.  
→ `insightflow/nodes/planner.py`, `validate_node.py`

**API (FastAPI)**  
HTTP interface to start research jobs and poll results.  
→ `insightflow/api/routes.py`

---

## C

**Checkpointing**  
Saving graph state mid-run so you can resume later. Not implemented in v1 (Phase 2).  
→ Mentioned in README Phase 2

**Chroma**  
Local vector database used for RAG embeddings.  
→ `insightflow/tools/rag.py`, folder `.chroma/`

**Citation / Source**  
URL + title (+ snippet) backing a claim in the report.  
→ `insightflow/schemas.py` → `Source`

**CLI**  
Command-line interface: `insightflow research`, `insightflow serve`.  
→ `insightflow/cli.py`

**Conditional edge / Router**  
Graph branch: next node depends on state (e.g. retry search vs scrape).  
→ `insightflow/graph/router.py`

**Confidence**  
0.0–1.0 score on how well sources support a fact.  
→ `insightflow/schemas.py` → `Fact`

---

## E

**Edge**  
Connection between two nodes in the workflow (fixed or conditional).  
→ `insightflow/graph/build.py` → `add_edge`, `add_conditional_edges`

**Embedding**  
Numeric vector representing text meaning; used for similarity search in RAG.  
→ `insightflow/llm/factory.py` → `get_embeddings()`

---

## F

**Fact**  
A validated claim with confidence and supporting URLs.  
→ `insightflow/schemas.py` → `Fact`, `nodes/validate_node.py`

---

## G

**Graph (workflow graph)**  
Directed workflow: nodes + edges. Implemented with LangGraph `StateGraph`.  
→ `insightflow/graph/build.py`

**Groq**  
Cloud LLM API (fast inference). Optional chat provider.  
→ `insightflow/llm/factory.py`, `GROQ_API_KEY` in `.env`

---

## I

**invoke()**  
Run the whole graph once; returns final state only.  
→ `ResearchRunner.run()` when `trace=False`

---

## L

**LangChain**  
Library for LLM apps (models, messages, tools). InsightFlow uses it for chat + embeddings.

**LangGraph**  
Library for stateful multi-step workflows (graphs). Core of this project.  
→ `insightflow/graph/build.py`

**LLM**  
Large language model (Groq or Ollama here).  
→ `insightflow/llm/factory.py`

---

## M

**Memory**  
Running text summary in `state["memory"]` — updated by RAG and summarizer.  
→ `insightflow/nodes/summarize_node.py`, `rag_node.py`

---

## N

**Node**  
One step in the graph (function: `state` in → partial update out).  
→ `insightflow/nodes/*.py`

---

## O

**Ollama**  
Runs LLMs locally. Used for chat and embeddings in InsightFlow.  
→ `OLLAMA_*` in `.env`, `llm/factory.py`

---

## P

**Planner**  
First LLM step: turns topic into search queries.  
→ `insightflow/nodes/planner.py`

**Protocol**  
Python typing pattern: define an interface without a base class. Used for search providers.  
→ `insightflow/tools/search.py` → `SearchProvider`

**Pydantic**  
Data validation library; schemas for structured LLM outputs.  
→ `insightflow/schemas.py`

---

## R

**RAG (Retrieval-Augmented Generation)**  
Retrieve relevant text chunks from a vector DB, then use them in LLM prompts.  
→ `insightflow/tools/rag.py`, `nodes/rag_node.py`

**Reducer**  
How LangGraph merges list fields: `operator.add` appends instead of replacing.  
→ `insightflow/state.py` → `Annotated[list, operator.add]`

**Report**  
Final markdown + JSON output with summary and citations.  
→ `insightflow/nodes/report_node.py`, `outputs/{run_id}/report.md`

**Retry**  
Router sends flow back to search when URLs or scrapes fail (up to `MAX_RETRIES`).  
→ `insightflow/graph/router.py`, `increment_retry`

**Runner**  
Class that builds the graph and runs it; saves outputs.  
→ `insightflow/agents/runner.py`

---

## S

**Scrape**  
Download a URL and extract main article text.  
→ `insightflow/tools/scrape.py`, `nodes/scrape_node.py`

**Search provider**  
Backend for web search: Tavily, Serper, or DuckDuckGo.  
→ `insightflow/tools/search.py`

**State**  
Shared dict passed through every node (`ResearchState`).  
→ `insightflow/state.py`

**stream()**  
Run graph step-by-step; used for `--trace` logging.  
→ `insightflow/trace.py`

**Structured output**  
LLM response forced into a Pydantic schema (JSON).  
→ `insightflow/utils.py` → `invoke_structured()`

---

## T

**Tool**  
External capability (search, scrape) called by a node — not the LLM itself.  
→ `insightflow/tools/`

**Trace**  
`trace.jsonl` — one JSON line per graph node showing what changed.  
→ `outputs/{run_id}/trace.jsonl`, CLI `--trace`

**TypedDict**  
Typed dictionary for state keys (documentation + type checking).  
→ `insightflow/state.py` → `ResearchState`

---

## V

**Validate (fact validation)**  
LLM extracts claims from scraped content with confidence and URLs.  
→ `insightflow/nodes/validate_node.py`

**Vector store**  
Database of embeddings for similarity search (Chroma).  
→ `insightflow/tools/rag.py`

---

## Quick map: concept → file

| Term | Primary file |
|------|----------------|
| State | `state.py` |
| Graph | `graph/build.py` |
| Router | `graph/router.py` |
| Search tool | `tools/search.py` |
| Scrape tool | `tools/scrape.py` |
| RAG | `tools/rag.py` |
| Trace | `trace.py` |
| Structured output | `schemas.py`, `utils.py` |
| Examples | `examples/*.py` |

See also: [LEARNING_GUIDE.md](LEARNING_GUIDE.md), [LABS.md](LABS.md).
