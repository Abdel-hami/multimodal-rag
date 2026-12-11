# Multimodal RAG

An independent FastAPI backend for uploading documents, extracting their contents, indexing embeddings, and answering questions with retrieved context. Recovered from historical commit `5909bde8a044149a89f39f31c4bd33e7929c0b2c`; see [recovery notes](docs/RECOVERY.md) and the [original file manifest](docs/recovery-manifest.json).

## Capabilities

- Text, PDF, images, CSV, TSV, XLS and XLSX ingestion.
- PDF text and table extraction with PyMuPDF; OCR of embedded PDF images and uploaded images with Tesseract.
- LangChain text splitting with source/page/table metadata.
- PostgreSQL metadata and pgvector embeddings, full-text search, and reciprocal rank fusion.
- Embedded Qdrant as an alternative for semantic retrieval. Keyword/hybrid search is PostgreSQL-specific; Qdrant uses semantic retrieval.
- OpenAI and Cohere generation/embedding providers, including an optional OpenAI-compatible endpoint.
- RAG answers, retrieval evaluation, optional RAGAS scoring, and Prometheus metrics.

The original controller/model/provider architecture remains in `src/`. There is no shopping functionality or frontend. The answer endpoint handles individual questions; durable conversation history and conversation-session management remain future work.

## Docker quick start

Prerequisites: Docker Engine with Compose 2.24 or newer, and credentials for your selected LLM/embedding provider.

Run from this repository root:

```powershell
Copy-Item .env.example .env
# Edit .env: set OPENAI_API_KEY and replace POSTGRES_PASSWORD.
docker compose --env-file .env -f docker/docker-compose.yml up --build -d
```

On Linux/macOS, use `cp .env.example .env`. The included local `.env`, if present, is only a starter copy with no real API key. It is ignored by Git and excluded from Docker images.

Open:

- Swagger UI: <http://localhost:8100/docs>
- OpenAPI schema: <http://localhost:8100/openapi.json>
- Readiness: <http://localhost:8100/api/v1/health>
- Metrics: <http://localhost:8100/metrics>

The API defaults to port **8100**, PostgreSQL to **5544**, and the Compose project is `multimodal-rag`. Containers and named volumes are scoped to that project; no existing project directory, database, or container is reused. Compose connects to its own PostgreSQL service at `pgvector:5432` and automatically runs the original Alembic migration before starting FastAPI.

The Docker image installs Tesseract with English and Arabic language data. The current OCR calls use Tesseract's default English language; changing OCR language selection requires an application change.

## Configuration

`.env.example` is the configuration reference. The application reads `.env` from this repository root, independent of the shell's working directory. Process environment variables take precedence.

| Setting | Purpose |
| --- | --- |
| `POSTGRES_USERNAME`, `POSTGRES_PASSWORD`, `POSTGRES_MAIN_DATABASE` | Credentials/database belonging to this project |
| `POSTGRES_HOST`, `POSTGRES_PORT` | Local Python connection; Docker overrides with its own service address |
| `API_BIND_HOST`, `API_PORT`, `DATABASE_PORT` | Published Docker addresses/ports |
| `GENERATION_BACKEND`, `EMBEDDING_BACKEND` | `openai` or `cohere`; independently selectable |
| `OPENAI_API_KEY`, `COHERE_API_KEY` | Selected provider credentials |
| `OPENAI_API_URL` | Optional OpenAI-compatible base URL including `/v1` |
| `GENERATION_MODEL_ID`, `EMBEDDING_MODEL_ID`, `EMBEDDING_MODEL_SIZE` | Models and actual embedding dimension |
| `VECTOR_DB_BACKEND` | `pgvector` or embedded `qdrant` |
| `DATA_DIR` | Upload and local vector storage root; relative paths resolve against this project |
| `CORS_ORIGINS` | JSON list of allowed frontend origins |
| `FILE_MAX_SIZE` | Upload size limit in MiB |

Default models are `gpt-4o-mini` and `text-embedding-3-small` (1536 dimensions). For Cohere, set the provider(s), key, compatible model IDs and dimension together; the historical embedding choice was `embed-multilingual-v3.0` (1024 dimensions). Model access depends on your account. Reprocess/reindex documents after changing embedding models; existing vector spaces are not interchangeable.

Provider keys and upload/database contents are independent of other applications. Do not copy another project's `.env` or database volume.

## Local Python development

Use Python **3.12** and a private virtual environment. Install the Tesseract executable separately and ensure `tesseract --version` works on your PATH; the Python package alone does not provide it.

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.lock
Copy-Item .env.example .env
# Set provider credentials and database password in .env.
docker compose --env-file .env -f docker/docker-compose.yml up -d pgvector
.\.venv\Scripts\alembic.exe -c alembic.ini upgrade head
.\.venv\Scripts\python.exe -m uvicorn main:app --app-dir src --host 127.0.0.1 --port 8100
```

On Linux/macOS the virtual environment executables are `.venv/bin/python` and `.venv/bin/alembic`. `src/requirements.txt` records direct dependencies; `requirements.lock` records the resolved runtime environment used for Docker verification. `requirements-dev.lock` and `requirements-eval.lock` lock the test and optional evaluation environments against the same core versions.

## API workflow

The Swagger UI can perform each step without a frontend. Use a positive integer project ID to keep document collections separate.

1. `POST /api/v1/data/upload/{project_id}` with multipart field `file`. Save the returned `file_id`.
2. `POST /api/v1/data/process/{project_id}` with the JSON below. Omit `file_id` to process all project assets.
3. `POST /api/v1/nlp/index/push/{project_id}` with `{"do_reset": true}`.
4. `POST /api/v1/nlp/index/search/{project_id}` with `{"text": "your question", "limit": 5}`.
5. `POST /api/v1/nlp/index/answer/{project_id}` with the same JSON shape.

```json
{
  "file_id": "returned_file_id.pdf",
  "chunk_size": 500,
  "overlap_size": 100,
  "do_reset": false
}
```

`do_reset` on processing deletes that project's existing chunks and vector collection before processing. `do_reset` on indexing rebuilds its vector collection. Use these deliberately when replacing indexed content.

Other endpoints:

| Method | Route | Purpose |
| --- | --- | --- |
| GET | `/api/v1/` | Application identity |
| GET | `/api/v1/health` | Database readiness |
| GET | `/api/v1/nlp/index/info/{project_id}` | Vector collection information |
| GET | `/api/v1/nlp/index/search/{project_id}` | Historical JSON-body endpoint, retained and deprecated; frontend clients should use POST |
| GET | `/api/v1/ragas/` | Evaluation API status |
| GET | `/api/v1/ragas/eval/rag_answers/{project_id}` | Generate answers for `DATA_DIR/eval/eval_dataset.json` |
| GET | `/api/v1/ragas/eval/evaluate` | Score generated answers using optional RAGAS packages and provider keys |
| POST | `/api/v1/ragas/eval/evaluate_retrieval/{project_id}` | Retrieval metrics from questions and relevant chunk IDs |

Empty retrieval returns the existing failure message rather than a server error. Corrupt documents return a processing error with failed filenames. Validation errors use HTTP 422; unsupported files use HTTP 400.

## Persistent storage and deployment

Compose creates its own `uploads` and `postgres` named volumes. Uploads live under `/app/assets/files/<project_id>`; embedded Qdrant uses `/app/assets/database`. PostgreSQL stores projects, assets, chunks, and pgvector collections. Normal container rebuilds, restarts and `docker compose down` retain these volumes. Deleting volumes destroys their contents.

For a server, configure real credentials, a strong database password, and the actual frontend origins. Put the API behind an HTTPS reverse proxy and authentication appropriate to your users: the recovered backend has no user authentication or document-access authorization. CORS does not provide authentication. Keep the database bound to localhost; expose the API through your proxy (change `API_BIND_HOST` only when needed).

```powershell
docker compose --env-file .env -f docker/docker-compose.yml ps
docker compose --env-file .env -f docker/docker-compose.yml logs --tail 100 fastapi
docker compose --env-file .env -f docker/docker-compose.yml down
```

Back up both PostgreSQL and the upload volume before migrating or replacing a deployment. The old SSH deployment workflows are archived under `docs/legacy-workflows/` and are not active. The original nginx/Prometheus files remain available for reference; the default deployment only starts the API and PostgreSQL. Qdrant runs embedded and needs no separate Qdrant server.

Optional RAGAS scoring:

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements-eval.lock
# Or include evaluation dependencies in the Docker runtime:
docker compose --env-file .env -f docker/docker-compose.yml build --build-arg INSTALL_EVAL=true fastapi
docker compose --env-file .env -f docker/docker-compose.yml up -d fastapi
```

The setup-only smoke check is `python scripts/check-optional-eval.py` after installing the evaluation lockfile; it initializes clients and loads a sample dataset without inference.

RAGAS evaluation may call OpenAI/Mistral/Groq according to the original evaluation controller and needs corresponding credentials. Without the optional packages, the scoring route returns HTTP 503 with installation instructions. Retrieval evaluation remains available without them. Historical evaluation fixtures are examples, not a benchmark for your newly uploaded documents.

## Tests

The Docker tests use a dedicated Compose project/database, real PostgreSQL/pgvector, real Tesseract OCR, and a **deterministic test-only OpenAI HTTP service**. They do not use real provider credentials or assess a real model's answer quality.

On Windows, run the complete test and persistence check with `powershell -ExecutionPolicy Bypass -File scripts/test-docker.ps1`. It recreates only the test stack, checks uploaded file hashes and retrieval after recreation, and stops the test containers afterward. JUnit results are saved under the ignored `.test-artifacts/` directory.

Or run the tests directly:

```powershell
docker compose --env-file .env -p multimodal-rag-test -f docker/docker-compose.yml -f docker/compose.test.yml up --build -d pgvector mock-llm fastapi
docker compose --env-file .env -p multimodal-rag-test -f docker/docker-compose.yml -f docker/compose.test.yml run --build --rm tests
docker compose --env-file .env -p multimodal-rag-test -f docker/docker-compose.yml -f docker/compose.test.yml down
```

Test services publish no host ports. Their database and upload volumes are separate from the normal deployment. For local unit tests, install `requirements-dev.lock` and run `pytest -q -m "not integration"` with Tesseract available.

See [verification results](docs/VERIFICATION.md) for the checks performed during extraction and their limitations.

## Remaining work

- Build the dedicated frontend.
- Implement durable conversation sessions if multi-turn chat is required.
- Configure and smoke-test your real provider credentials/models before a public deployment.
- Add user authentication and document authorization before exposing private uploads to multiple users.
- Choose a license before publishing; the recovered `LICENSE` file was empty.

The private source repository is [Abdel-hami/multimodal-rag](https://github.com/Abdel-hami/multimodal-rag). The default branch is `main`. Commit identity is Abdelhamid El Bouni <elbouni2003@gmail.com>.
