# Extraction verification

## Recovery and Git independence

- Source: historical commit `5909bde8a044149a89f39f31c4bd33e7929c0b2c`.
- All 102 historical files were verified byte for byte before edits; [manifest](recovery-manifest.json).
- Fresh recovery commit: `382cb13d694eb4539750df649edc20b25b590c69`. Preparation changes are committed separately.
- The new `.git` is an ordinary directory with no shared object-store alternates or common-directory file. The original source commit is absent from its object store.
- At the extraction checkpoint, no remote had been created and nothing had been pushed. Subsequent publication is authorized separately; the source repository is [Abdel-hami/multimodal-rag](https://github.com/Abdel-hami/multimodal-rag), on `main`.

## Backend tests

**18 passed, 0 failed, 0 errors, 0 skipped** in the final complete Docker run: 11 unit/API-contract tests and 7 integration cases. One inherited SQLAlchemy declarative-base deprecation warning remains.

The tests exercised:

- Real PDF text and table extraction, and real Tesseract OCR of an embedded PDF image and uploaded image.
- CSV/TSV and Excel parsing, chunk sizes, and source metadata.
- Embedded Qdrant insertion, retrieval, reset, close and reopen.
- Rank-fusion deduplication, empty retrieval, result limits, and semantic fallback for Qdrant.
- OpenAI endpoint configuration, isolated prompt histories and Cohere system-prompt handling.
- OpenAPI/Swagger, CORS preflight, POST and historical GET search, input validation, metrics and evaluation status.
- Complete HTTP upload → process → index → search → answer flow against a fresh, dedicated PostgreSQL/pgvector service.
- PostgreSQL full-text/vector retrieval, HNSW indexing, dot-product scores, index reset and collection listing.
- Retrieval evaluation, corrupt documents, missing files, empty collections and reset/reindex operations.

The test LLM/embedding service implements deterministic OpenAI HTTP responses locally. PostgreSQL, pgvector, document parsing and OCR are real. No real inference-provider credentials were used, and answer quality of a real model was not assessed.

## Persistence

The test containers and network were removed and recreated without deleting their dedicated volumes. After recreation:

- Readiness passed.
- All **15 uploaded files** retained the same aggregate SHA-256:
  `a2d3db6925d369452558bf15a9e4102d4f8981f199c7eabb8cb9a0ff5dd3dfd5`.
- The sample collection retained **6 vectors**.
- Search returned the requested two results and the answer endpoint still used the persisted context.

The reproducible runner is [scripts/test-docker.ps1](../scripts/test-docker.ps1). Test containers were stopped afterward; test volumes were retained.

## Optional evaluation

The RAGAS-enabled image built successfully with its own hashed lockfile. Imports, provider-client initialization, dataset loading and the dataset-generator import passed without inference calls. Its dependency consistency check reported all installed packages compatible.

Two inherited compatibility problems were resolved: OpenAI 3.x conflicted with RAGAS/instructor constraints; LangChain Community 0.4.2 removed a module imported by RAGAS 0.4.3. The locks use OpenAI 2.54.0, jiter 0.18.0, RAGAS 0.4.3 and the original LangChain Community 0.4.1.

Paid RAGAS scoring still requires configured independent provider credentials and suitable evaluation documents/questions.

## StylePilote preservation

The before/after fingerprints match for working tracked and untracked non-ignored files, Git status, HEAD, index, configuration and references. The current branch remains `codex/react-frontend` at `2994c04f570dbe432650532a322922b4ff62ec66`.

Its existing 52 modified files, 19 deleted files and 36 untracked files were preserved. Its actual environment files, database and source were not copied into this project.

Machine-readable evidence: [verification.json](verification.json).

## Deployment limits

Runtime verification used Linux Docker containers. The native Windows setup is documented but was not installed into the user's global Python environment.

To start the normal deployment, supply this project's own provider credentials and database password in its private root `.env`, then follow [README](../README.md). The production API defaults to port 8100 and PostgreSQL to 5544. Tests use a separate Compose project/database and publish no host ports.

A dedicated frontend, durable conversation sessions, user authentication and document authorization remain unimplemented, matching the recovery scope. No license was invented for the historically empty LICENSE file.
