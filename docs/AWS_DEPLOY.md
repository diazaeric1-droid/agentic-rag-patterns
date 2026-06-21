# AWS deployment runbook — RAG note search in the cloud

**Is the cloud step actually required?** No — not to *build*, *use*, or *demo*
this. Everything runs locally: pgvector in Docker, the API via uvicorn, the MCP
server on stdio. The corpus is small; nothing here needs a GPU.

What the cloud step **does** demonstrate is operating the system on managed
infrastructure: a vector-backed RAG service on AWS (RDS Postgres/pgvector + EKS),
managed via Kubernetes — the difference between "runs on my laptop" and "runs as a
managed service." Do it once, confirm the running service and the RDS console,
then tear it down; the demo can go back to running locally to save money.

Two paths below. **ECS Fargate is cheaper and simpler; EKS is the one that lets
you say "Kubernetes."** Pick by what you're optimizing for.

Rough cost (us-east-1, left running): RDS `db.t4g.micro` ~$13/mo, ECS Fargate task
~$10–15/mo, EKS control plane alone $0.10/hr ≈ $73/mo. **Tear it down when you're
done** — the skill is in having done it, not in paying rent.

---

## 0. The only app change needed: the DSN

The code already reads `OPS_PG_DSN`. Cloud = point it at RDS. Nothing else.
RDS Postgres supports pgvector — you just enable the extension once:

```sql
-- after the RDS instance is up, connect and run:
CREATE EXTENSION IF NOT EXISTS vector;
```

---

## Path A — ECS Fargate + RDS (simplest, no Kubernetes)

1. **RDS**: create a PostgreSQL 16 instance (`db.t4g.micro`), note the endpoint.
   Connect once and `CREATE EXTENSION vector;`.
2. **ECR**: `aws ecr create-repository --repository-name agentic-rag`, then
   ```bash
   docker build -t agentic-rag .
   aws ecr get-login-password | docker login --username AWS --password-stdin <acct>.dkr.ecr.<region>.amazonaws.com
   docker tag agentic-rag:latest <acct>.dkr.ecr.<region>.amazonaws.com/agentic-rag:latest
   docker push <acct>.dkr.ecr.<region>.amazonaws.com/agentic-rag:latest
   ```
3. **ECS service** (Fargate): one task, container port **8000**, an ALB in front.
   Set env `OPS_PG_DSN=postgresql://<user>:<pw>@<rds-endpoint>:5432/ragdb`
   (pull the password from Secrets Manager, not plaintext). Health check path
   **`/health`**.
4. Build the index once into RDS — run `python -m rag.cli build` against the
   cloud DSN (from the task, or locally with `OPS_PG_DSN` pointed at RDS), then
   hit the ALB URL: `POST /answer {"query": "...", "top_k": 5}`.

## Path B — EKS (managed Kubernetes on AWS)

1. **Cluster**: `eksctl create cluster --name rag-demo --nodes 2 --node-type t3.large`
2. **Image**: push to ECR as in A.2; set `image:` in `k8s/30-app.yaml` to the ECR URI.
3. **Database**: two options —
   - *In-cluster pgvector*: keep `k8s/10-pgvector.yaml` as-is (cheapest; the PVC
     lands on an EBS volume via the default StorageClass). Or
   - *RDS*: delete `10-pgvector.yaml`, set `OPS_PG_DSN` in `k8s/20-secret.yaml`
     to the RDS endpoint. Production-shaped (managed backups, failover).
4. **Deploy**:
   ```bash
   kubectl apply -f k8s/
   kubectl -n rag-demo rollout status deploy/rag-api
   ```
5. **Expose**: install the AWS Load Balancer Controller and switch the
   `rag-api` Service to `type: LoadBalancer` (or add an Ingress). Then build the
   index once: `kubectl -n rag-demo exec deploy/rag-api -- python -m rag.cli build`.

---

## Make it reproducible (optional, strong signal)

Wrap Path A or B in Terraform (`aws_db_instance`, `aws_ecs_service` /
`aws_eks_cluster`, `aws_ecr_repository`) so the whole stack is `terraform apply` /
`terraform destroy`. That's the Infrastructure-as-Code bullet, and it makes the
tear-down (cost control) a one-liner.

## Tear down

- ECS: delete the service + ALB; `aws rds delete-db-instance`.
- EKS: `eksctl delete cluster --name rag-demo` (also removes node EBS).
- Always confirm in the console that RDS + any EBS volumes are gone — those are
  what quietly bill you.
