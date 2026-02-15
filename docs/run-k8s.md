# Run on Kubernetes (kind / minikube)

## Prerequisites

- kind or minikube
- kubectl
- helm 3
- Docker (for building images)

## Steps

### 1. Create cluster

```bash
kind create cluster --name graphrag
```

### 2. Build and load images

```bash
docker build -t ingest-agent:latest -f apps/ingest_agent/Dockerfile .
docker build -t query-agent:latest -f apps/query_agent/Dockerfile .

kind load docker-image ingest-agent:latest --name graphrag
kind load docker-image query-agent:latest --name graphrag
```

### 3. Install Neo4j

```bash
helm repo add neo4j https://helm.neo4j.com/neo4j
helm install neo4j neo4j/neo4j-standalone -f deploy/neo4j-values.yaml
```

### 4. Install application charts

```bash
helm install ingest-agent deploy/helm/ingest-agent/
helm install query-agent deploy/helm/query-agent/
```

Or use the umbrella chart:

```bash
helm install graphrag deploy/helm/graphrag/
```

### 5. Verify

```bash
kubectl get pods
kubectl port-forward svc/query-agent 8002:8002
curl http://localhost:8002/healthz
```

### 6. Cleanup

```bash
kind delete cluster --name graphrag
```
