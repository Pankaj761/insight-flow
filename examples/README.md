# InsightFlow — Example scripts

Small scripts that teach **one concept each** without running the full pipeline.

Run from project root with venv active:

```bash
cd /Users/pankaj/Documents/InsightFlow
source .venv/bin/activate
```

| Script | Concept | Needs |
|--------|---------|-------|
| [01_search_only.py](01_search_only.py) | Search tool | Network; DuckDuckGo default |
| [02_scrape_one_url.py](02_scrape_one_url.py) | Scrape tool | Network |
| [03_planner_only.py](03_planner_only.py) | Planning + structured LLM | Ollama or Groq |
| [04_rag_mini.py](04_rag_mini.py) | RAG index + retrieve | Ollama + `nomic-embed-text` |
| [05_run_graph.py](05_run_graph.py) | Full graph (minimal) | Ollama/Groq + search |

```bash
python examples/01_search_only.py
python examples/03_planner_only.py "jet engines in India"
```

See [docs/LEARNING_GUIDE.md](../docs/LEARNING_GUIDE.md) for the full path and [docs/LABS.md](../docs/LABS.md) for exercises.
