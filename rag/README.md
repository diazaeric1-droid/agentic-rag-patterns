# RAG over operator notes — semantic search + cited answers

Retrieval-augmented search over operator downtime/curtailment notes. A keyword
search can answer the easy "what bucket is this?" questions; semantic search
answers the ones a keyword match can't:

- *"find shutdowns that read like a slow ESP failure, not an instant trip"*
- *"what freeze-offs lasted more than three days last winter?"*
- *"have we seen this separator emulsion upset before?"*

## How it works

```
corpus.py   operator notes  → documents + metadata      (pure Python, no deps)
store.py    documents        → pgvector index            (Postgres + pgvector)
engine.py   query            → top-k retrieve + cited synthesis
                               (embeddings: fastembed/ONNX, local & free;
                                synthesis: Claude BYOK, extractive fallback)
```

The corpus is **synthetic**: `corpus.py` unions a 24-row vendored event file
(`rag/data/events.csv`) with a seeded generator of ~360 field notes. Three thin
entrypoints wrap the one `NoteSearchEngine`: the **CLI** (`rag/cli.py`), the
**FastAPI** service (`../api/main.py` + the `../web` Next.js UI), and the **MCP
server** (`../mcp_server.py`).

## Run it locally (≈2 min)

```bash
pip install -r requirements-rag.txt              # llama-index, fastembed, pgvector
docker compose -f docker-compose.rag.yml up -d   # pgvector on :5433
python -m rag.cli build                          # embed the corpus (~10s)
python -m rag.cli query "slow ESP failure, not an instant trip"
python -m rag.cli query "freeze-offs over three days" --cause weather --top-k 8
```

No API key needed: embeddings are local (fastembed ONNX), and without an Anthropic
key the answer is a deterministic extractive rollup. Set `ANTHROPIC_API_KEY` for a
narrated, [n]-cited answer.

## FastAPI + web UI

```bash
pip install -r requirements-rag.txt -r api/requirements-api.txt
uvicorn api.main:app --port 8000        # /health /search /answer
cd web && npm install && npm run dev    # Next.js UI → http://localhost:3000
```

## MCP server

```bash
pip install -r requirements-rag.txt -r requirements-mcp.txt
python mcp_server.py        # stdio; register in your MCP client (see the file header)
```

Tools: `search_operator_notes`, `answer_from_notes`, `index_status`.

## Tests

```bash
pytest tests/test_rag.py    # corpus tests always run; DB roundtrip runs when pgvector is up
```

## Going to the cloud / Kubernetes

The same code points at AWS RDS pgvector by changing only `OPS_PG_DSN`. See
[`../k8s/README.md`](../k8s/README.md) for the Kubernetes topology and
[`../docs/AWS_DEPLOY.md`](../docs/AWS_DEPLOY.md) for the AWS runbook (with a frank
take on whether the cloud step is worth it — short version: it's for the portfolio
line; the feature itself runs fine on a laptop).

## Design notes

- **fastembed, not torch** — ONNX runtime keeps the install light: no GPU, no key.
- **Optional everywhere** — RAG deps live in `requirements-rag.txt`; the modules
  degrade to a readable "extended install required" message when absent.
- **Synthetic corpus** — reproducible, seeded generation (tested); no real data.
- **BYOK + no-key fallback** — synthesis uses your Anthropic key if present, else a
  deterministic extractive rollup, so the pipeline never *requires* a key.
