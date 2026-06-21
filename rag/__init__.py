"""RAG over operator downtime/curtailment notes — semantic search + cited synthesis.

A keyword reason-code classifier can answer "what bucket is this note?"; this
answers the questions a keyword match can't:

    "find shutdowns that read like a slow ESP failure, not an instant trip"
    "what freeze-offs lasted more than three days last winter?"
    "have we seen this separator emulsion upset before, and what fixed it?"

Architecture (each layer is independently swappable — that's the point):

    corpus.py   operator notes  -> documents + metadata   (pure Python, no deps)
    store.py    documents       -> pgvector index          (Postgres + pgvector)
    engine.py   query           -> retrieved notes + cited LLM synthesis
                                   (embeddings: fastembed/ONNX, local & free;
                                    synthesis: Anthropic Claude, BYOK)

The RAG extras (see requirements-rag.txt) are optional: importing this package
never forces llama-index/pgvector, and the modules degrade to a readable
"extended install required" message when the deps or the vector DB are absent.
"""
from __future__ import annotations

__all__ = ["corpus", "store", "engine"]
