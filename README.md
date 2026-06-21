# agentic-rag-patterns

A working reference of the patterns an **AI / LLM engineer** is expected to know —
RAG over a vector DB, agentic LangGraph flows, a provider-agnostic LLM layer,
evals, observability, an unsupervised deep-learning detector, an MCP server, and a
FastAPI + Next.js front end — each as a small, runnable, tested module rather than a
slide.

Everything runs **without an API key** (a deterministic stub / extractive fallback
stands in for the LLM) and **without a GPU**. Heavier integrations (a real LLM,
pgvector, torch) are opt-in and degrade cleanly when their extras aren't installed.

> **Honest context.** These modules were extracted from a private oil-&-gas
> operations product I built, then de-coupled to stand alone. The domain framing
> (operator downtime notes, ESP/SCADA wells) is real, but **all data here is
> synthetic and generated in-process** — no real or proprietary data ships in this
> repo. The point is the engineering patterns, demonstrated on a realistic domain.

## The patterns

| Area | Where | Pattern | Skill it demonstrates |
|------|-------|---------|-----------------------|
| **RAG** | [`rag/`](rag/) | Semantic search over a **pgvector** index with local ONNX embeddings + cited synthesis (BYOK Claude, extractive fallback) | RAG, vector DBs, LlamaIndex, embeddings |
| **MCP** | [`mcp_server.py`](mcp_server.py) | The same retriever exposed as **Model Context Protocol** tools for any MCP client | MCP, tool-use surfaces |
| **Agentic RAG** | [`langgraph_rag/graph.py`](langgraph_rag/graph.py) | Self-correcting **retrieve → grade → rewrite → retrieve** cycle (LangGraph `StateGraph`, checkpointed) | LangGraph, self-correcting agents |
| **Agent capabilities** | [`langgraph_rag/approval_agent.py`](langgraph_rag/approval_agent.py) | Conditional **branch**, capped **cycle**, durable **persistence** (survives a process restart), and **human-in-the-loop** (`interrupt()` / resume) | LangGraph state machines, HITL |
| **Provider-agnostic LLM** | [`langgraph_rag/providers.py`](langgraph_rag/providers.py) | One `chat()` across **6 providers** (Claude, Gemini, Groq, GitHub GPT-4o, OpenRouter, OpenAI) with retry + backoff on transient errors | Provider abstraction, resilience |
| **Model routing** | [`examples/model_routing.py`](examples/model_routing.py) | Cheap model for grunt steps, premium model for the final answer | Cost-aware orchestration |
| **Multi-agent** | [`examples/supervisor.py`](examples/supervisor.py) | A supervisor that routes each question to the right specialist agent | Multi-agent design |
| **Evals** | [`examples/eval_harness.py`](examples/eval_harness.py) | Assertion checks + **LLM-as-judge** + multi-sample pass-rate, with infra-errors (429/5xx) separated from quality failures | Evaluation, LLM-as-judge |
| **Observability** | [`langgraph_rag/tracing.py`](langgraph_rag/tracing.py) | Per-call token / latency / cost tracing with honesty markers for unknown prices & estimated tokens | Observability, cost tracking |
| **Deep learning** | [`dl/`](dl/) | A PyTorch **LSTM autoencoder** for unsupervised multivariate anomaly detection, benchmarked against a robust-z baseline | PyTorch, unsupervised ML, honest benchmarking |
| **API + UI** | [`api/`](api/) + [`web/`](web/) | **FastAPI** service + **Next.js 14 / TypeScript-strict / Tailwind** front end over the RAG engine | FastAPI, TypeScript/React |
| **Deploy** | [`Dockerfile`](Dockerfile) + [`k8s/`](k8s/) | Container + a pgvector **StatefulSet** topology (proven on minikube) + an [AWS runbook](docs/AWS_DEPLOY.md) | Docker, Kubernetes, cloud |

## Quickstart (no API key, ~1 minute)

```bash
git clone <this-repo> && cd agentic-rag-patterns
python -m venv .venv && source .venv/bin/activate

# the agentic / multi-provider patterns (light deps)
pip install -r requirements-langgraph.txt -r requirements-providers.txt

# a self-correcting RAG-style loop — runs on a deterministic stub, no key needed
python examples/prompt_vs_graph.py graph stub

# branch + cycle + durable persistence + human-in-the-loop, proven across a restart
python -m langgraph_rag.approval_agent

# assertion + LLM-judge evals on the stub
python examples/eval_harness.py stub
```

Set a real key (e.g. `export GROQ_API_KEY=...` — Groq and Gemini have free tiers)
and pass that provider instead of `stub` to run any example on a live model.

## The deep-learning benchmark (`dl/`)

```bash
pip install -r requirements-dl.txt     # torch (CPU is fine), scikit-learn
python -m dl.train                     # ~26s on CPU; writes dl/artifacts/
python -m dl.evaluate
```

LSTM autoencoder vs. a single-channel robust-z baseline on injected ESP drift:

| Detector | ROC-AUC | PR-AUC |
|---|---:|---:|
| **LSTM autoencoder** | **1.000** | **1.000** |
| robust-z baseline | 0.554 | 0.186 |

The headline isn't the 1.000 (synthetic, cleanly separable — a ceiling, not a brag);
it's the **baseline's 0.55**: a point z-score is *structurally* blind to gradual
multivariate drift, which is the whole thesis. See [`dl/README.md`](dl/README.md) for
the honest read and what transfers to real data.

## The RAG stack (`rag/`)

```bash
pip install -r requirements-rag.txt              # llama-index, fastembed, pgvector
docker compose -f docker-compose.rag.yml up -d   # pgvector on :5433
python -m rag.cli build                          # embed the synthetic corpus
python -m rag.cli query "slow ESP failure, not an instant trip"
```

Embeddings are local (fastembed ONNX, no key); synthesis uses your Anthropic key if
present, else a deterministic extractive rollup. The same engine is wrapped by the
[FastAPI service](api/) (+ the [Next.js UI](web/)) and the [MCP server](mcp_server.py).
See [`rag/README.md`](rag/README.md).

## Tests

~60 tests, **key-free and deterministic** — they need no API key, no database, and no
GPU. Integrations that need those (a live pgvector roundtrip, torch model forward)
skip cleanly when absent.

```bash
pip install pytest -r requirements-langgraph.txt -r requirements-providers.txt
pytest                       # everything that doesn't need torch/pgvector
```

CI ([`.github/workflows/ci.yml`](.github/workflows/ci.yml)) runs this on every push.

## Design conventions

- **Optional extras, clean degradation.** Each capability's heavy deps live in their
  own `requirements-*.txt`; importing a module never forces torch/llama-index/a DB.
- **No-key fallbacks everywhere.** A deterministic stub (agents) or extractive rollup
  (RAG) stands in for the LLM, so every path is runnable and testable offline.
- **Honest by construction.** Evals separate infra errors from quality failures;
  tracing flags unknown prices instead of printing `$0`; the DL benchmark reports the
  baseline next to the model rather than the model alone.

## Limitations / notes

- **Synthetic data only.** The corpus and SCADA fleet are generated in-process for
  reproducibility; numbers are illustrative of method, not production benchmarks.
- **AWS deploy is a runbook, not a live service** ([`docs/AWS_DEPLOY.md`](docs/AWS_DEPLOY.md)) —
  the k8s topology is proven on minikube; the cloud step is documented to run once and
  tear down.

## License

MIT — see [`LICENSE`](LICENSE).
