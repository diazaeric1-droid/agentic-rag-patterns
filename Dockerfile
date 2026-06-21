# Container image for the Kubernetes / cloud path (k8s/ + AWS ECS/EKS).
# Runs the FastAPI RAG service (api/main.py) against the in-cluster pgvector
# Service. The fastembed ONNX embedding model downloads on first use.
FROM python:3.12-slim

ENV PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1

WORKDIR /app

# psycopg2-binary ships wheels, so a slim base is enough.
# Install Python deps first (layer-cached across code changes).
COPY requirements-rag.txt api/requirements-api.txt ./
RUN pip install -r requirements-rag.txt -r requirements-api.txt

COPY . .

EXPOSE 8000

# Liveness/readiness hit the API's /health endpoint (see k8s probes).
HEALTHCHECK --interval=30s --timeout=5s --start-period=40s --retries=3 \
  CMD python -c "import urllib.request,sys; sys.exit(0 if urllib.request.urlopen('http://localhost:8000/health',timeout=3).status==200 else 1)"

CMD ["uvicorn", "api.main:app", "--host", "0.0.0.0", "--port", "8000"]
