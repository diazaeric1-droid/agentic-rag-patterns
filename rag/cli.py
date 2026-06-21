"""CLI for the RAG engine — build the index and query it without a UI.

    python -m rag.cli build                       # embed the corpus into pgvector
    python -m rag.cli build --reset               # drop the table first, then build
    python -m rag.cli query "slow ESP failure"    # retrieve + cited answer
    python -m rag.cli query "freeze-offs" --cause weather --top-k 8

Needs a running pgvector (docker compose -f docker-compose.rag.yml up -d).
Embeddings are local (fastembed). Set ANTHROPIC_API_KEY for a narrated answer;
without it you get a deterministic extractive rollup.
"""
from __future__ import annotations

import argparse
import os
import sys

from .engine import NoteSearchEngine, deps_available


def main(argv=None) -> int:
    ok, hint = deps_available()
    if not ok:
        print(f"RAG extras missing: {hint}", file=sys.stderr)
        return 2

    ap = argparse.ArgumentParser(prog="rag.cli", description="RAG over operator notes")
    sub = ap.add_subparsers(dest="cmd", required=True)
    b = sub.add_parser("build", help="(re)build the pgvector index from the corpus")
    b.add_argument("--reset", action="store_true", help="drop the table first")
    q = sub.add_parser("query", help="retrieve + answer")
    q.add_argument("text")
    q.add_argument("--cause", default=None, help="filter by reason code")
    q.add_argument("--top-k", type=int, default=6)
    args = ap.parse_args(argv)

    engine = NoteSearchEngine()

    if args.cmd == "build":
        if args.reset:
            engine.reset_table()
        n = engine.build_index(show_progress=True)
        print(f"indexed {n} documents into pgvector")
        return 0

    # query
    ans = engine.answer(args.text, top_k=args.top_k, cause=args.cause,
                        anthropic_key=os.environ.get("ANTHROPIC_API_KEY"))
    print(ans.text)
    print(f"\n[{'LLM' if ans.used_llm else 'extractive'} answer · "
          f"{len(ans.sources)} sources]")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
