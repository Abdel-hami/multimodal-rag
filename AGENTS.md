# Multimodal RAG agent instructions

This is an independent document RAG backend recovered from `5909bde`.
Keep its FastAPI route/controller/model/provider architecture. Do not add dependencies on the former shopping application or its repository.

- Configuration: root `.env.example`; private root `.env` is ignored. `src/helpers/config.py` resolves paths independently of the working directory.
- Entry point: `src/main.py`; routes: `src/routes`; controllers: `src/controllers`; SQLAlchemy models/Alembic: `src/models`.
- LLM providers: OpenAI/Cohere. Vector providers: PostgreSQL/pgvector hybrid retrieval or embedded Qdrant semantic retrieval.
- Direct runtime requirements: `src/requirements.txt`; resolved runtime pins: `requirements.lock`. Optional evaluation: `src/requirements-eval.txt`.
- Docker: `docker compose --env-file .env -f docker/docker-compose.yml up --build -d`.
- Local migration from root: `alembic -c alembic.ini upgrade head`.
- Local API: `uvicorn main:app --app-dir src --host 127.0.0.1 --port 8100`.
- Tests: `pytest -q -m "not integration"` (requires Tesseract). Full disposable Docker integration commands are in README.md. Use only the `multimodal-rag-test` Compose project for tests.
- Never run tests against another application's database or use its provider credentials.
- Repository: `https://github.com/Abdel-hami/multimodal-rag.git` (private), default branch `main`. Create remotes or push only when explicitly authorized by the user.

Read README.md and docs/RECOVERY.md for deployment details and known limits.
