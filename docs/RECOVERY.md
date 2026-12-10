# Recovery provenance

Recovered from commit `5909bde8a044149a89f39f31c4bd33e7929c0b2c` (`hybrid_search`, 2026-10-17) of the former mini-rag project. All 102 historical files were verified byte for byte before any preparation changes. The manifest records original Git blob IDs and SHA-256 hashes; these are provenance records, not a dependency on the old repository.

This project has a fresh Git repository with no shared object store, worktree, submodule, or remote. Its recovery commit does not include the old project's Git history.

One credential-looking value in `docker/env/.env.example.app` was replaced with an empty placeholder before the recovery commit. Subsequent changes prepare the original backend for standalone deployment and are separately committed.


## Standalone preparation changes

- Preserved the original FastAPI/controllers/SQLAlchemy/provider layout and the initial Alembic schema. No shopping code or frontend was copied.
- Consolidated environment examples into root `.env.example`. Configuration has independent paths and database defaults; Compose overrides database addressing inside containers.
- Repaired Alembic configuration, URL quoting, the absent Docker COPY target, and async shutdown. Added the Tesseract executable/language data to the public Python 3.12/uv image.
- Added scoped API/database/upload resources, health checks, configurable frontend CORS, and a POST search endpoint while retaining the historical GET route.
- Repaired empty retrieval, fusion limits, Qdrant async calls/constructor, collection info, index reset and dot-product queries. Qdrant uses its existing semantic retrieval because it has no keyword implementation.
- Fixed failed/corrupt document processing responses, schema validation, and propagation of vector insertion failures. Preserved system prompts for Cohere and removed shared mutable prompt defaults for OpenAI.
- Removed unused MongoDB imports/requirements; PostgreSQL remains the original authoritative metadata store. Kept RAGAS as an explicitly installable extra with its existing routes.
- Resolved the inherited OpenAI 3.x/RAGAS instructor constraint conflict by selecting compatible OpenAI 2.x and jiter versions. Runtime, tests and evaluation each have hash-locked dependencies.
- Archived old SSH deployment workflows under `docs/legacy-workflows`; retained original nginx/monitoring files as reference. No old deployment automation is active.
- Removed generated parsing/evaluation output files from the runnable tree; they remain in the recovery commit. Kept the historical evaluation input dataset.
- Made the historical dataset-generation script use this project's storage and removed its unrelated second example. The remaining original generation flow is guarded by `main()`.
- Added unit, API, real OCR, embedded Qdrant, and real PostgreSQL/pgvector integration tests with a local test-only OpenAI HTTP service. Added container-recreation persistence checks.

## Deliberately unfinished functionality

The recovered snapshot does not implement a frontend, durable conversation sessions, user authentication, or per-user document authorization. These were not invented during extraction. Paid model/evaluation quality still needs verification using the owner's independent provider credentials. The historical LICENSE file is empty and no license has been chosen.
