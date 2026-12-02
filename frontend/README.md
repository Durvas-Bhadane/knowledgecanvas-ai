# KnowledgeCanvas frontend

The existing React studio connects to the backend API and reads image settings from `/api/v1/models/status`. Google AI credentials are configured exclusively in the backend; never put credentials in a `VITE_` variable.

## Local development on Windows

Start the local MongoDB service and the KnowledgeCanvas backend using the root README. Then run:

```powershell
cd frontend
npm ci
.\start-dev.ps1 -Port 5174 -ApiUrl http://127.0.0.1:8001
```

The backend `FRONTEND_URL` must match `http://localhost:5174`. The launcher uses a strict port and never stops existing processes. `API_PROXY_TARGET` overrides the Vite development proxy; `VITE_API_URL` is an optional public API URL and must contain no credentials.

## Verification

```powershell
npm run build
npm test
$env:API_PROXY_TARGET='http://127.0.0.1:8001'
$env:E2E_PORT='5174'
$env:E2E_VERIFY_LOCAL_RETRIEVAL='true' # Requires the worker and cached local embeddings
$env:E2E_JSON_REPORT='../docs/evidence/browser-tests-mongodb.json'
npx playwright test
```

Browser tests use actual application endpoints for account, knowledge-base, upload and preference persistence. They inspect provider availability but never submit generation, enhancement, transcription or evaluation requests. Set `E2E_VERIFY_LOCAL_RETRIEVAL=true` to require successful document indexing and semantic retrieval with real local embeddings. If embeddings use a remote provider, document upload is skipped unless `E2E_ALLOW_AI_INGESTION=true` explicitly authorizes that ingestion, or `E2E_WORKER_STOPPED=true` confirms the worker is stopped. These flags do not authorize image or audio provider calls.

Playwright starts its own Vite process and fails if the port is occupied. Stop your own development frontend first or choose another test port and update the backend allowed origin. Backend unit and live-provider tests are documented separately.
