# KnowledgeCanvas AI — current project status

Audit updated **2026-10-13** against [the original specification](MASTER_SPECIFICATION.md), with the user's explicit change to **local MongoDB + Google AI, no Docker**. The full [requirement matrix](REQUIREMENT_AUDIT.md) distinguishes verified behavior, unverified implementation, partial features, missing features and external blockers.

**The local app is running. Registration, knowledge storage, real embeddings/retrieval, Google transcription and Google prompt enhancement work. Google image generation is blocked by quota/rate limits; the complete image workflow is not marked complete.**

## Working local setup

- Frontend: http://localhost:5174
- API: http://127.0.0.1:8001; API explorer: http://127.0.0.1:8001/docs
- MongoDB Server: **8.2.5**, `mongodb://127.0.0.1:27017`, database **knowledgecanvas**. Connect MongoDB Compass to this URI to inspect application collections. Compass is a client; the Windows MongoDB service stores the data.
- API and worker share MongoDB and private local `backend/storage`. No PostgreSQL, pgvector, Atlas or Docker is required.
- Backend-only Google credential is in ignored `backend/.env`. The selected text/audio model is `gemini-3.8-flash`; image model is `gemini-3.1-flash-image`.
- The API/worker environment uses the cached `sentence-transformers/all-MiniLM-L6-v2` model (384 dimensions). Actual vectors are stored in MongoDB and queried with owner/knowledge-base/model/version-filtered exact cosine similarity. This is real local retrieval, not simulated vector search.

## Actual verification results

| Check | Actual result | Evidence and limits |
|---|---|---|
| Mongo backend tests | **44 passed**, 4.84 seconds | [JUnit](evidence/mongodb-backend.xml). Real isolated Mongo database. External AI/storage boundary mocks are explicitly labeled; these do not prove real Google image output. |
| Frontend unit tests | **11 passed**, 5.87 seconds | Includes Google aspect-ratio payload, one-image cap, unsupported settings stripped, prompt/source and error controls. |
| Production frontend build | **Passed**, Vite build 11.58 seconds | TypeScript/build succeeded. Two third-party Zod annotation warnings were non-fatal. |
| Playwright | **2 passed**, 24.2 seconds | [Browser report](evidence/mongodb-browser.json). Real API registration, knowledge persistence, upload/indexing, semantic sources, provider-aware controls, logout and mobile navigation. Paid AI calls are deliberately not made by this browser suite. |
| HTTP smoke | **34 checks passed; 0 failed** | [HTTP report](evidence/mongodb-api-smoke.json). Authentication, ownership denial, CSRF, CRUD, worker indexing, session renewal and deletion. |
| Actual local RAG integration | **Passed** | [Live retrieval](evidence/mongodb-retrieval.json), rerun after worker fixes. Real document extraction, cached embedding inference, Mongo vector storage and matching source retrieval. |
| Actual Google transcription | **Passed within live integration** | [Google report](evidence/mongodb-google-live.json). Uploaded an offline synthesized spoken WAV, received nonempty real transcript. Physical microphone, browser audio codec coverage and measured recognition accuracy remain unverified. |
| Actual Google enhancement | **Passed within live integration** | Real retrieved context sent to Google; schema and source IDs validated; preview persisted and used for generation submission. |
| Actual Google image generation | **Blocked: quota/rate limit (429)** | Same live run failed at image stage. Failure was persisted; no placeholder or fabricated image was returned. Overall live image run correctly exits **1** and records `passed: false`. |
| OpenAPI export | **Passed: 34 paths** | [Current contract](openapi.json), exported from active FastAPI routes. |

Historical SQL results in `docs/history` are not current Mongo verification. The current 43-test count comes from the fresh Mongo/provider suite.

## Changes made, in dependency order

1. Replaced active relational persistence with PyMongo collections and unique/TTL/index initialization. Preserved working API/UI contracts. Atomic worker claims, owner filtering, hashed sessions and durable deletion remain active.
2. Replaced unavailable pgvector dependency with real cached embeddings persisted in MongoDB and exact cosine retrieval. Active index versions prevent partial reindex results from appearing; stale versions no longer incorrectly consume the search limit.
3. Added official Google SDK adapters for structured enhancement, speech and image bytes, safe errors, deadlines and one attempt per request. Fixed SDK JSON-schema compatibility. Google's older 2.5 text model rejected new accounts; current configuration uses the model that actually passed text/audio requests.
4. Connected Google capabilities to existing Studio controls: supported aspect ratios, one image, and no unsupported seed/negative settings. Actual image dimensions remain authoritative.
5. Fixed interrupted evaluation setup and staged-image cleanup. A crashed image request is not automatically replayed or charged again.
6. Moved superseded SQL modules/migrations/tests to `backend/legacy_sql` and container files to `legacy/deployment`. Active requirements and environment examples use Mongo/Google. Existing SQLite files were preserved, not silently migrated.
7. Updated current setup, model, architecture, security, API and audit documentation. The user-provided master specification remains intact.

## Commands used

From `backend`:

```powershell
.\.venv\Scripts\python.exe -m app.manage init-db
.\.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8001
# Separate terminal:
.\.venv\Scripts\python.exe -m app.worker
# Tests use an isolated knowledgecanvas_test_<uuid> Mongo database:
.\.venv\Scripts\python.exe -m pytest -q --junitxml=../docs/evidence/mongodb-backend.xml
```

From `frontend`:

```powershell
npm.cmd run build
npm.cmd test
# Browser test launches its own Vite process; port 5174 must be free first.
$env:E2E_PORT='5174'
$env:API_PROXY_TARGET='http://127.0.0.1:8001'
$env:E2E_VERIFY_LOCAL_RETRIEVAL='true'
$env:E2E_JSON_REPORT='../docs/evidence/mongodb-browser.json'
npm.cmd run test:e2e
# Interactive local server after tests:
.\start-dev.ps1
```

From the project root:

```powershell
.\backend\.venv\Scripts\python.exe scripts/export_openapi.py
.\backend\.venv\Scripts\python.exe scripts/smoke_api.py --url http://127.0.0.1:8001 --output docs/evidence/mongodb-api-smoke.json
.\backend\.venv\Scripts\python.exe scripts/verify_live_stack.py --output docs/evidence/mongodb-retrieval.json
# Explicitly authorized real-service check (can incur provider charges):
.\backend\.venv\Scripts\python.exe scripts/verify_live_stack.py --generate --audio .run/transcription-check.wav --authorize-provider-costs --output docs/evidence/mongodb-google-live.json
```

The audio fixture was created locally with Windows `System.Speech.Synthesis.SpeechSynthesizer` speaking “A blue cube has six square faces.” into `.run/transcription-check.wav`. This fixture is ignored and can be replaced with a short user-owned speech WAV for later checks. Test accounts/data are disposable and removed by verification scripts; successful empty Compass collections after cleanup are expected.

## Remaining blockers and next actions

1. **Google image quota:** check Google AI Studio quota/billing for the project behind the supplied key and the configured image model. Ensure image generation is permitted and has available quota. The response did not distinguish exhausted quota from a temporary rate limit; do not infer that paying alone resolves it. Do not repeatedly retry or manufacture a fallback image.
2. Once quota is available, rerun the explicit live command above. Require an actual decoded image, private storage, authorized download, revisitable gallery/history and source provenance before marking image generation complete. Then perform the same successful image journey in the browser and run paired direct/RAG experiments with human ratings.
3. Verify a physical microphone recording and relevant browser audio formats. Current proof covers a real uploaded speech file only.
4. Remaining specification gaps include optional image variations, full accessibility/admin/UI coverage, arbitrary metadata fields, broader structured audit logs, automated Recall@k/MRR/CLIP, and real comparative quality evidence. These are classified individually in the requirement matrix.
5. Local operation uses one API process and worker. Standalone Mongo does not provide cross-collection transactions; exact vector scans have a configured cap. There is a residual crash window between filesystem write and metadata insertion, plus untested high-load/concurrent deletion cases. Production deployment, HTTPS, backup/restore and distributed quotas are deferred as requested.
6. Optional S3, OpenAI, local Whisper and Diffusers paths remain unverified or require separate credentials/weights. They are unnecessary for the selected local-Mongo/Google workflow. Rotate the key exposed in chat before sharing or deploying this project, updating only the private backend file.

## Follow-up: courtyard job failure

The job created at 2026-10-13 16:28:39 UTC completed retrieval but failed before enhancement completed; it had no image-generation timing. Its original generic error discarded the underlying status, so its exact cause cannot be reconstructed. One bounded diagnostic enhancement call returned Google HTTP 503 UNAVAILABLE. This is distinct from the earlier image quota failure.

Google errors now distinguish HTTP 502/503/504, explicit timeouts, transport failures and other HTTP statuses. Logs retain only numeric status/exception category, not raw SDK content or keys. New failed jobs persist failed_stage and show the stage in the user-facing error. Existing job history remains unchanged. Updated suite: 43 passed (3.66 seconds); API and worker restarted with the fix, without replaying failed jobs. No successful image request is claimed.

## New credential verification

The replacement key was saved only in ignored backend/.env. Two bounded direct image requests returned HTTP 429. Google's diagnostic explicitly reported free-tier request and input-token quota limits of **0** for gemini-3.1-flash-image. This narrows the previously ambiguous image error to unavailable model quota for the key/project; no image was generated. See [redacted evidence](evidence/google-new-key.json).

The adapter now identifies zero-limit quota errors with an actionable message, without returning raw provider details. Current backend tests: 44 passed in 4.84 seconds. API/worker reload the replacement key on restart. No repeated retry loop or automatic provider substitution was added. Enable eligible quota/billing on the associated Google project and then rerun the existing authorized live integration. Full image operation remains blocked; the other core workflows were verified earlier, not re-certified with this replacement key.
