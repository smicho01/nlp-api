# Embeddings & Vector Search with PostgreSQL Vector

NLP API for text validation, toxicity detection, and semantic search using embeddings. Supports English text only.

## Features

- **Text Embeddings** — Generate vector embeddings using SentenceTransformer (768 dimensions)
- **Language Detection** — Validate text is English with configurable confidence threshold
- **Toxicity Classification** — Detect toxic/offensive content with configurable thresholds
- **Semantic Search** — Find similar questions using vector similarity in PostgreSQL
- **Configurable ML** — Toggle toxicity checks on/off, adjust confidence thresholds via environment variables

---

## Quick Start

### Prerequisites

- Python 3.11+
- PostgreSQL 13+ with pgvector extension
- Docker & Docker Compose (for containerized setup)

---

## Local Development

### Option 1: Run with Python (localhost PostgreSQL)

**1. Set up Python environment**

```bash
python3.11 -m venv .venv
source .venv/bin/activate  # Mac/Linux
# or
.venv\Scripts\activate  # Windows
```

**2. Install dependencies**

```bash
pip install --upgrade pip
pip install -r requirements.txt
```

**3. Configure .env for local development**

Create `.env` in project root:

```
POSTGRES_HOST=localhost
POSTGRES_USER=student
POSTGRES_PASSWORD=password
POSTGRES_DB=mscstudents
POSTGRES_PORT=5432
API_PORT=9050

API_TOKEN=my_secure_api_token
SEARCH_LIMITS_COUNT=5
LANG_CONFIDENCE_THRESHOLD=0.5
TOXICITY_SCORE_THRESHOLD=0.8
CHECK_TOXICITY_DEFAULT=true
```

**4. Start PostgreSQL (using Docker)**

```bash
docker-compose up -d postgres
```

Verify PostgreSQL is ready:

```bash
docker-compose logs postgres
```

Wait for: `database system is ready to accept connections`

**5. Run the app**

```bash
python app.py
```

API available at `http://localhost:9050/healthcheck`

---

### Option 2: Run with Docker Compose (full stack)

**1. Configure .env for Docker**

```
POSTGRES_HOST=postgres
POSTGRES_USER=student
POSTGRES_PASSWORD=password
POSTGRES_DB=mscstudents
POSTGRES_PORT=5432
API_PORT=9050

API_TOKEN=my_secure_api_token
SEARCH_LIMITS_COUNT=5
LANG_CONFIDENCE_THRESHOLD=0.5
TOXICITY_SCORE_THRESHOLD=0.8
CHECK_TOXICITY_DEFAULT=true
```

**2. Build and start containers**

```bash
docker-compose up -d --build
```

Check status:

```bash
docker-compose ps
```

View logs:

```bash
docker-compose logs -f embedding-api
```

API available at `http://localhost:9050/healthcheck`

**3. Stop containers**

```bash
docker-compose down
```

Remove volumes (data loss):

```bash
docker-compose down -v
```

---

## Environment Configuration

### Database Variables

| Variable            | Default       | Description                                                                                             |
| ------------------- | ------------- | ------------------------------------------------------------------------------------------------------- |
| `POSTGRES_HOST`     | `localhost`   | PostgreSQL hostname. Use `localhost` for local dev, `postgres` for Docker Compose, or your RDS endpoint |
| `POSTGRES_USER`     | `student`     | PostgreSQL username                                                                                     |
| `POSTGRES_PASSWORD` | `password`    | PostgreSQL password                                                                                     |
| `POSTGRES_DB`       | `mscstudents` | Database name                                                                                           |
| `POSTGRES_PORT`     | `5432`        | PostgreSQL port                                                                                         |

### API Variables

| Variable              | Default               | Description                                                      |
| --------------------- | --------------------- | ---------------------------------------------------------------- |
| `API_PORT`            | `9050`                | Port to expose API                                               |
| `API_TOKEN`           | `my_secure_api_token` | Bearer token for all endpoints (use in `x-access-tokens` header) |
| `SEARCH_LIMITS_COUNT` | `5`                   | Default limit for `/embedding/search` results                    |

### ML Model Variables

| Variable                    | Default | Description                                                                    |
| --------------------------- | ------- | ------------------------------------------------------------------------------ |
| `LANG_CONFIDENCE_THRESHOLD` | `0.5`   | Language detection confidence (0-1). Lower = more permissive                   |
| `TOXICITY_SCORE_THRESHOLD`  | `0.8`   | Toxicity threshold (0-1). Higher = only flagging high-confidence toxic content |
| `CHECK_TOXICITY_DEFAULT`    | `true`  | Enable toxicity check by default. Override per-request in `/validatetext`      |

### Changing Configuration

**For local Python development:**
Edit `.env` and restart the app:

```bash
# Edit .env
nano .env

# Restart app
python app.py
```

**For Docker Compose:**
Edit `.env` and rebuild:

```bash
# Edit .env
nano .env

# Rebuild and restart
docker-compose down
docker-compose up -d --build
```

**For Kubernetes:**
Update ConfigMap and redeploy:

```bash
kubectl set env deployment/embedding-api LANG_CONFIDENCE_THRESHOLD=0.7
```

---

## Docker

### Build Docker Image

```bash
docker build -t embedding-api:latest .
```

Or with tag:

```bash
docker build -t embedding-api:v1.0.0 .
```

### Push to Docker Hub

**1. Log in to Docker Hub**

```bash
docker login
```

Enter your Docker Hub username and password.

**2. Tag image for Docker Hub**

```bash
docker tag embedding-api:latest <your-dockerhub-user>/embedding-api:latest
docker tag embedding-api:latest <your-dockerhub-user>/embedding-api:v1.0.0
```

Example:

```bash
docker tag embedding-api:latest sever3d/embedding-api:latest
docker tag embedding-api:latest sever3d/embedding-api:v1.0.0
```

**3. Push to Docker Hub**

```bash
docker push <your-dockerhub-user>/embedding-api:latest
docker push <your-dockerhub-user>/embedding-api:v1.0.0
```

Example:

```bash
docker push sever3d/embedding-api:latest
docker push sever3d/embedding-api:v1.0.0
```

**4. Verify on Docker Hub**

Go to `https://hub.docker.com/r/<your-dockerhub-user>/embedding-api`

### Run Docker Image Standalone

**From Docker Hub:**

```bash
docker run -d \
  -p 9050:9050 \
  -e POSTGRES_HOST=host.docker.internal \
  -e POSTGRES_USER=student \
  -e POSTGRES_PASSWORD=password \
  -e POSTGRES_DB=mscstudents \
  -e POSTGRES_PORT=5432 \
  -e API_TOKEN=my_secure_api_token \
  --name embedding-api \
  sever3d/embedding-api:latest
```

---

## GitHub Actions CI/CD

Two workflows included:

### 1. build-push-branch.yml

Automatically builds and pushes image on any branch push.

**Branch naming format:** `XXX-<description>` where XXX is the tag number

Example: `001-add-embeddings` → pushes as `sever3d/embedding-api:001` and `latest-branch`

**Required secrets in GitHub:**

- `DOCKER_USER_NAME` — Docker Hub username
- `DOCKER_PASSWORD` — Docker Hub access token

### 2. build-push-semver-pr-close.yml

Automatically tags and pushes on merged pull request to `master`.

**PR labels trigger semver bumps:**

- `major` — Bumps X.0.0
- `minor` — Bumps 0.X.0 (default)
- `patch` — Bumps 0.0.X
- `skip-release` — Skips release

**Example:**

1. Create PR from feature branch
2. Add `minor` label
3. Merge to master
4. Automatically tags version (e.g., `0.1.0`) and pushes `sever3d/embedding-api:0.1.0` and `latest`

---

## API Endpoints

All endpoints require `x-access-tokens` header.

### GET `/healthcheck`

Health check.

```bash
curl -H "x-access-tokens: my_secure_api_token" \
  http://localhost:9050/healthcheck
```

Response:

```json
{ "status": "OK" }
```

---

### POST `/embedding`

Generate embedding for text (768 dimensions).

```bash
curl -X POST -H "x-access-tokens: my_secure_api_token" \
  -H "Content-Type: application/json" \
  -d '{"text": "Hello world"}' \
  http://localhost:9050/embedding
```

Response:

```json
{"embedding": [0.123, -0.456, ...]}
```

---

### POST `/validatetext`

Check if text is valid English. Optionally check toxicity.

```bash
curl -X POST -H "x-access-tokens: my_secure_api_token" \
  -H "Content-Type: application/json" \
  -d '{"text": "This is good text", "check_toxicity": true}' \
  http://localhost:9050/validatetext
```

Response:

```json
{ "valid": true }
```

**Parameters:**

- `text` (required) — Text to validate
- `check_toxicity` (optional) — Boolean. Override `CHECK_TOXICITY_DEFAULT` env var for this request

---

### POST `/toxicity`

Get toxicity score (0-1).

```bash
curl -X POST -H "x-access-tokens: my_secure_api_token" \
  -H "Content-Type: application/json" \
  -d '{"text": "Some text"}' \
  http://localhost:9050/toxicity
```

Response:

```json
{ "score": 0.123 }
```

---

### POST `/embedding/mongostore`

Generate embedding and store in PostgreSQL.

```bash
curl -X POST -H "x-access-tokens: my_secure_api_token" \
  -H "Content-Type: application/json" \
  -d '{"questionId": "q1", "question": "What is AI?"}' \
  http://localhost:9050/embedding/mongostore
```

Response:

```json
{
  "questionId": "q1",
  "question": "What is AI?",
  "question_embedding": [0.123, ...]
}
```

---

### POST `/embedding/search`

Semantic search for similar questions.

```bash
curl -X POST -H "x-access-tokens: my_secure_api_token" \
  -H "Content-Type: application/json" \
  -d '{"question": "artificial intelligence"}' \
  http://localhost:9050/embedding/search?limit=5
```

Response:

```json
[
  { "questionId": "q1", "question": "What is AI?" },
  { "questionId": "q2", "question": "How does machine learning work?" }
]
```

**Query parameters:**

- `limit` (optional) — Number of results (default: `SEARCH_LIMITS_COUNT`)

---

### POST `/validate/question`

Validate title and body together (language + toxicity).

```bash
curl -X POST -H "x-access-tokens: my_secure_api_token" \
  -H "Content-Type: application/json" \
  -d '{"title": "How to learn?", "body": "I want to learn programming."}' \
  http://localhost:9050/validate/question
```

Response:

```json
{
  "valid_english_title": true,
  "valid_english_body": true,
  "toxicity_score_title": 0.01,
  "toxicity_score_body": 0.02
}
```

---

## Kubernetes Deployment

See `k8s-deployment.yaml` for complete manifests (ConfigMap, Secret, PVC, Deployment, Service).

Key points:

- Uses `PersistentVolumeClaim` for model caching (2Gi)
- Configurable via ConfigMap and Secret
- Liveness/readiness probes on `/healthcheck`
- Requests 512Mi memory, limits 2Gi

Deploy:

```bash
kubectl apply -f k8s-deployment.yaml
kubectl get pods -l app=embedding-api
kubectl logs -f deployment/embedding-api
```

---

## Database Setup

PostgreSQL initialization scripts in `postgres/init/`:

**001_pgvector.sql** — Enables pgvector and uuid extensions

**002_create_table_question_embedings.sql** — Creates table with HNSW index for fast similarity search

The schema:

```sql
CREATE TABLE question_embeddings (
    question_id text PRIMARY KEY,
    question text NOT NULL,
    embedding vector(768) NOT NULL
);

CREATE INDEX question_embeddings_embedding_hnsw_idx
ON question_embeddings
USING hnsw (embedding vector_cosine_ops);
```

---

## Performance Notes

- **First request**: ~30-60 seconds (models download from HuggingFace, ~1.5GB)
- **Subsequent requests**: ~100-500ms (models cached in memory and volume)
- **Embeddings**: 768 dimensions, cosine similarity search
- **Models**:
  - `sentence-transformers/all-mpnet-base-v2` — Embeddings
  - `papluca/xlm-roberta-base-language-detection` — Language detection
  - `unitary/toxic-bert` — Toxicity classification

---

## Troubleshooting

**Models re-downloading on container restart?**

Ensure `hf_models` volume is mounted and persists. Check Docker Compose volume configuration.

**PostgreSQL connection timeout?**

Verify `POSTGRES_HOST` matches your setup:

- Local: `localhost`
- Docker Compose: `postgres`
- AWS RDS: Your endpoint

**High memory usage?**

Models are cached in memory. This is expected. Allocate 2GB+ for containers.

**Language detection too strict/permissive?**

Adjust `LANG_CONFIDENCE_THRESHOLD` (lower = more permissive, 0-1).

**Toxicity false positives/negatives?**

Adjust `TOXICITY_SCORE_THRESHOLD` (lower = more aggressive, 0-1) or set `CHECK_TOXICITY_DEFAULT=false`.

---

## Architecture

```
Client
  ↓
Flask API (9050)
  ├── /embedding → SentenceTransformer (768-dim vectors)
  ├── /validatetext → Language Detection + Toxicity Classification
  ├── /embedding/search → Semantic search via PostgreSQL pgvector
  └── /toxicity → Toxicity scoring
  ↓
PostgreSQL (pgvector)
  └── question_embeddings (768-dim HNSW index)
```

---

## Notes

- **English only** — Non-English text is rejected at language detection stage
- **Models persist** — After first download, models cache in volume/container
- **Configurable ML** — All thresholds and checks tunable via environment variables
- **No Ollama** — Uses HuggingFace transformers directly; lighter footprint than previous versions
