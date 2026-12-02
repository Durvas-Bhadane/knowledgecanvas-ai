# Historical PostgreSQL status — superseded

Do not treat these results as MongoDB or Google-provider verification. The user replaced the PostgreSQL/Docker requirements with local MongoDB and no Docker.

# KnowledgeCanvas AI — project status and audit report

Audit date: **2026-10-13, Asia/Calcutta**. Overall state: **working local application foundation; complete AI workflow not yet operational or verified**.

The original attached workspace was empty. After the user supplied the [master specification](../MASTER_SPECIFICATION.md), implementation began from scratch. There were no working modules to preserve or redesign. The detailed [requirement audit](../REQUIREMENT_AUDIT.md) classifies each requirement group and all 26 definition-of-done items using the five requested status categories. File existence is never treated as runtime evidence.

## What is implemented and what has been verified

| Area | Status | Evidence and limits |
|---|---|---|
| React frontend and FastAPI backend startup/build | Implemented and verified | Production build, real HTTP checks and two Chromium journeys passed. |
| Authentication, session revocation, CSRF/origin checks, resource ownership | Implemented and verified | Backend tests and two-user real HTTP denials; browser logout/protected-route check. Not a comprehensive penetration test. |
| Database models, persistence and Alembic migrations | Partially implemented | Three frozen revisions and SQLite upgrade/repeat/downgrade verified; PostgreSQL SQL rendered, but live PostgreSQL not available. |
| Knowledge-base CRUD and uploads | Implemented and verified | Actual browser/HTTP create-upload-reload flow, duplicate and invalid upload tests, private storage. |
| Document parsing and chunking | Implemented and verified | TXT/MD, actual PDF/DOCX fixtures, scanned-PDF explanation, overlap tests; semantic heading preservation remains limited. |
| Real embedding inference | Implemented and verified | Offline cached MiniLM generated 3×384 real vectors. This is separate from application ingestion and the default BGE model. |
| pgvector indexing and semantic retrieval | Blocked by unavailable credentials, hardware, or external services | Real pgvector code and HNSW migration exist; SQLite refuses to simulate this. No running PostgreSQL/pgvector. |
| Structured enhancement and reviewed-source provenance | Partially implemented | Schema/source validation and expiring owner-bound preview snapshots tested with provider-boundary mocks. Actual LLM/pgvector integration unavailable. |
| Voice transcription and image generation | Blocked by unavailable credentials, hardware, or external services | Real OpenAI/faster-whisper/Diffusers adapters, validation and unavailable states exist. No authorized remote credentials or cached speech/diffusion weights. |
| Jobs, images, gallery/history/favorites | Partially implemented | Real database/file persistence tested with a boundary-generated PNG; browser empty/failure paths verified. No actual AI-produced image in this environment. |
| Local and S3 storage | Partially implemented | Local reads/writes/deletion tested. Private S3 API and durable deletion retries tested at mocked network boundary; live bucket unavailable. |
| Settings and administration | Partially implemented | Browser verifies persisted defaults/theme. Backend verifies admin activation and session revocation. Full admin UI workflows not browser-tested. |
| Paired direct/RAG evaluation | Implemented but not verified | Persistent paired jobs, rubric, timings and charts are wired; no actual paired AI experiment or fabricated scores. Optional Recall@k/MRR/CLIP are missing. |
| Docker/deployment | Blocked by unavailable credentials, hardware, or external services | Compose YAML parsed and configuration reviewed; no Docker/WSL on host, no live deployment. |
| Documentation | Implemented and verified | Required documents, seven Mermaid diagrams, actual route-derived OpenAPI, setup commands, test evidence and explicit limits recorded. |

## Actual test results

| Command / working directory | Result |
|---|---|
| `backend`: `.\.venv\Scripts\python.exe -m pytest -q --junitxml=../docs/evidence/backend-tests.xml` | **38 passed**, 1 Starlette/httpx deprecation warning, **22.73 s**. [JUnit evidence](../evidence/backend-tests.xml). |
| `frontend`: `npm run build` | **Passed**, 10.92 s. TypeScript + Vite production bundle; third-party comment warnings only. |
| `frontend`: `npm test` | **9 passed**, 3.59 s. [Frontend evidence](../evidence/frontend-tests.json). |
| `frontend`: `npm ci`, `npm audit` | Installation passed; **0 reported vulnerabilities** at time of check. |
| `frontend`: `$env:API_PROXY_TARGET='http://127.0.0.1:8001'; $env:E2E_PORT='5174'; npm run test:e2e` | **2 passed**, **13.7 s**, against actual backend/worker; desktop/mobile, persistence, defaults, theme, unavailable providers, logout/protection. [Browser evidence](../evidence/browser-tests.json). |
| Repository root: `.\backend\.venv\Scripts\python.exe scripts/smoke_api.py --url http://127.0.0.1:8001` | **37 checks passed, 0 failed** in final run. Count includes polling responses and can vary. [HTTP evidence](../evidence/api-smoke.json). |
| Offline `SentenceTransformer(..., local_files_only=True)` with cached MiniLM | **Passed**: 384 dimensions; related cosine 0.7857995 vs unrelated −0.0811154. [Model evidence](../evidence/embedding-check.json). Reusable command: `python scripts/verify_embeddings.py` with ML dependencies/cache. |
| `backend`: `alembic upgrade head`, repeated upgrade, `downgrade base`, upgrade again on disposable SQLite database | **Passed**, also covered by automated subprocess migration test. Local development DB at revision `0003`. |
| `backend`: `DATABASE_URL=postgresql+psycopg://canvas@localhost/canvas`, `python -m alembic upgrade head --sql` | **Passed SQL rendering**, not live execution. Output: `backend/migrations/postgresql-schema.sql`. |
| `python` + PyYAML parsing `compose.yaml` | **Passed YAML syntax**, not `docker compose config`, image builds or container startup. |
| `.\backend\.venv\Scripts\python.exe scripts/verify_live_stack.py` | **Blocked / exit 1**: requires real PostgreSQL/pgvector; deliberately rejects SQLite before creating an account or calling inference. [Live-check evidence](../evidence/live-stack.json). |

Earlier integration attempts found unrelated applications occupying ports 8000 and 5173. Those services were left intact; verification used 8001 and 5174. Screenshot inspection identified and fixed a mobile sidebar overlay; final browser tests assert no horizontal overflow and correct mobile navigation. The frontend test dependency was updated after the initial dependency audit; final audit reported zero findings.

The browser evidence JSON is an explicitly labeled transcription of the actual console result, not a native Playwright JSON report. The copied [native last-run status](../evidence/browser-last-run.json) independently records a passing run with no failed tests. Backend JUnit output is generated by pytest. Local Markdown links were checked and resolved successfully.

## Highest-priority fixes made during implementation/audit

1. Added persistent relational models, frozen migrations, ownership filtering and revocable HTTP-only sessions before connecting feature pages.
2. Corrected provider-status, image-setting and favorite-field mismatches between frontend and backend. Dashboard/gallery/history use actual records; no fabricated metrics or generated outputs are seeded.
3. Added bounded streaming upload enforcement before multipart parsing, content/signature validation, safe UUID storage keys and authenticated image delivery.
4. Prevented false indexing/retrieval success under SQLite. Provider errors remain explicit, and non-idempotent image requests are not automatically retried.
5. Added durable storage-deletion records so an S3 outage cannot silently discard the key needed to delete a private object; failed jobs persist before cleanup attempts.
6. Validated structured LLM output, rejected invented source IDs and truncated/refused output, and bound manually reviewed prompts to expiring server-side evidence snapshots.
7. Added provider capability checks, server-configured model enforcement, PostgreSQL per-user submission locking, safe unavailable states and responsive UI regression assertions.

Production-source searches found no fake API response path, hardcoded dashboard success metrics, placeholder image-success function or simulated vector retrieval. Mocks exist only at explicit test boundaries. A timer measures recording duration; job progress comes from actual server state.

## Remaining external blockers

- **PostgreSQL/pgvector and Docker:** no `docker`, `psql` or WSL available. Provision a database and execute migrations and real indexing/retrieval tests. Docker configuration has not been built or run.
- **LLM and image service:** no provider credentials or paid-call authorization supplied. Configure authorized services, or provision suitable local diffusion weights/hardware. The host has approximately 16 GB RAM and Intel Iris Xe graphics, without a CUDA device.
- **Speech:** configure a real transcription API or install/cache faster-whisper weights, then test actual speech, silence, malformed recordings and microphone permissions.
- **S3 deployment:** supply a private test bucket and restricted credentials to verify network round trips and deletion retries. Local storage is already usable.

No paid inference was invoked, no large model weights were downloaded, and no production deployment was published.

## Remaining implementation and verification limitations

- Local native model inference does not have a hard interrupt/cancellation boundary; a stalled inference can outlive its lease. Process isolation and lease heartbeats are needed before unattended production use.
- Rate limiting is per API process; multiple replicas need shared enforcement. Multi-worker concurrency and deletion/submission races require PostgreSQL stress tests.
- The UI selects among capabilities of one server-configured provider/model. Simultaneous multi-provider selection, image variations and active-job cancellation are not implemented.
- Optional OCR, hybrid/reranked retrieval, semantic section-aware chunking and automated Recall@k/MRR/CLIP metrics are not implemented. Scanned PDFs explicitly require OCR.
- Successful real-source rendering, speech accuracy, actual generated-image persistence and paired evaluation remain unverified until the external blockers are resolved. Admin/evaluation browser success coverage is limited.
- Source/model settings, storage provider/bucket/root and pending deletion records need an explicit data migration when changed. Vector dimension is fixed at 384 in the schema.

## Next actions in dependency order

1. Provision PostgreSQL/pgvector (or Docker), configure `DATABASE_URL`, apply all migrations and verify `/ready` on that database.
2. Install optional AI dependencies and explicitly provision one embedding model. Run `scripts/verify_live_stack.py` to test actual ingestion and retrieval before enabling generation.
3. Configure an authorized LLM, transcription and image provider. Run `scripts/verify_live_stack.py --generate --audio PATH` and add `--authorize-provider-costs` only when authorizing paid APIs.
4. Inspect the generated image and real source panel, revisit history/gallery, run a paired evaluation and record actual human ratings. Verify S3 separately if selected for deployment.
5. Complete local-inference isolation and concurrency hardening, then execute Docker and deployment checks with HTTPS, private storage and production session settings.

Exact local startup and test commands are in [README.md](../../README.md); every configuration variable is documented in [model-configuration.md](../model-configuration.md). Architecture and academic experiment guidance are in [architecture.md](../architecture.md) and [evaluation.md](../evaluation.md).

