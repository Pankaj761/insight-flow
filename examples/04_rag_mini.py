#!/usr/bin/env python3
"""
Example 04 — Mini RAG (index two chunks, retrieve by query).

CONCEPT: RAG (Retrieval-Augmented Generation)
  1) Split text → embed → store in Chroma
  2) Query → find similar chunks → use in prompts

Run:
  python examples/04_rag_mini.py

Needs: ollama serve && ollama pull nomic-embed-text
"""

from insightflow.tools.rag import RAGStore


def main() -> None:
    run_id = "example04_rag"
    store = RAGStore(run_id)

    chunks = [
        {
            "url": "https://example.com/a",
            "title": "Jet engine metallurgy",
            "text": (
                "Jet engines require nickel-based superalloys that withstand "
                "extreme temperatures above 1000°C. India has limited domestic "
                "production of these specialized alloys."
            ),
            "chunk_id": "0",
        },
        {
            "url": "https://example.com/b",
            "title": "Kaveri engine program",
            "text": (
                "India's Kaveri engine program aimed to develop an indigenous "
                "fighter jet engine but faced delays due to materials science "
                "and testing infrastructure gaps."
            ),
            "chunk_id": "1",
        },
    ]

    print("Indexing 2 chunks...")
    n = store.index_chunks(chunks)
    print(f"Indexed {n} vector documents.\n")

    query = "India indigenous jet engine challenges"
    print(f"Query: {query}\n")
    context = store.retrieve_context(query, k=2)
    print("--- Retrieved context ---")
    print(context or "(nothing retrieved)")


if __name__ == "__main__":
    main()
