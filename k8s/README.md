# Kubernetes deployment — FastAPI RAG service + pgvector

A complete in-cluster topology for the RAG service:

```
            ┌────────────────────────────────────────────┐
            │  namespace: rag-demo                        │
            │                                             │
   Service  │   rag-api (Deployment, 2 replicas)          │
  :80 ──────┼──►  FastAPI app  ──OPS_PG_DSN──┐            │
            │                                ▼            │
            │   pgvector (StatefulSet, 1)   Service:5432  │
            │     └─ PersistentVolumeClaim (vectors)      │
            └────────────────────────────────────────────┘
```

Files (apply in order, or `kubectl apply -f k8s/`):

| file | what |
|------|------|
| `00-namespace.yaml`  | the `rag-demo` namespace |
| `10-pgvector.yaml`   | pgvector StatefulSet + headless Service + 5Gi PVC |
| `20-secret.yaml`     | `OPS_PG_DSN` (+ optional `ANTHROPIC_API_KEY`) |
| `30-app.yaml`        | the FastAPI Deployment + Service, liveness/readiness probes |

## Run it on a local cluster (proves the manifests)

```bash
# any local k8s: minikube / kind / k3d / Docker Desktop
minikube start
eval $(minikube docker-env)          # build into the cluster's docker
docker build -t agentic-rag:dev .
kubectl apply -f k8s/
kubectl -n rag-demo rollout status deploy/rag-api
kubectl -n rag-demo port-forward svc/rag-api 8000:80
# then build the index once and query:
#   curl -XPOST localhost:8000/answer -H 'content-type: application/json' \
#        -d '{"query":"slow ESP failure","top_k":5}'
```

(The index is built via the running pod — `kubectl -n rag-demo exec deploy/rag-api --
python -m rag.cli build` — or by any client that calls the engine's build path.)

## Validate without applying

```bash
kubectl apply --dry-run=client -f k8s/      # schema + structure check
```

## Cloud (EKS) is the same manifests

On EKS you change exactly two things and nothing else:
1. Push the image to ECR and set `image:` in `30-app.yaml` to the ECR URI.
2. Either keep pgvector in-cluster (as here) **or** drop `10-pgvector.yaml`
   and point `OPS_PG_DSN` in the Secret at an **AWS RDS Postgres** endpoint
   with the `vector` extension enabled. See `../docs/AWS_DEPLOY.md`.
