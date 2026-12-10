# Recovery provenance

Recovered from commit `5909bde8a044149a89f39f31c4bd33e7929c0b2c` (`hybrid_search`, 2026-10-17) of the former mini-rag project. All 102 historical files were verified byte for byte before any preparation changes. The manifest records original Git blob IDs and SHA-256 hashes; these are provenance records, not a dependency on the old repository.

This project has a fresh Git repository with no shared object store, worktree, submodule, or remote. Its recovery commit does not include the old project's Git history.

One credential-looking value in `docker/env/.env.example.app` was replaced with an empty placeholder before the recovery commit. Subsequent changes prepare the original backend for standalone deployment and are separately committed.
