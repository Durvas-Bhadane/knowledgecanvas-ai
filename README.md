# KnowledgeCanvas AI

**Turn knowledge into visuals.** A local React/FastAPI application with MongoDB persistence, knowledge-grounded prompts, voice input and configurable Google image generation.

The current setup follows the user's updated requirement: **local MongoDB, inspected through MongoDB Compass; no Docker**. PostgreSQL, pgvector and Atlas are not needed. Compass is only a client—the MongoDB Windows service runs the database. Current verification and any Google account/quota limits are recorded in [PROJECT_STATUS](docs/PROJECT_STATUS.md).

## Start on Windows

Use three PowerShell terminals from the project folder. Python 3.11+ and Node 22 are supported. Ports **8001** and **5174** avoid unrelated services already using 8000 and 5173.

First, confirm the MongoDB Windows service is running:

```powershell
Get-Service MongoDB
```

The current local MongoDB endpoint is `mongodb://127.0.0.1:27017`; the application database is `knowledgecanvas`. You can connect to that URI in Compass. No container or cloud database is involved.

Preserve the existing private `backend/.env`. If configuring a fresh checkout, copy the template only when that file does not exist, then edit the backend values privately:

```powershell
if (-not (Test-Path backend/.env)) { Copy-Item .env.example backend/.env }
```

Initialize MongoDB collections/indexes once (also checked at application startup), then start the API in terminal 1:

```powershell
cd backend
.\.venv\Scripts\python.exe -m app.manage init-db
.\.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8001
```

Start the worker in terminal 2:

```powershell
cd backend
.\.venv\Scripts\python.exe -m app.worker
```

Start the frontend in terminal 3:

```powershell
cd frontend
$env:API_PROXY_TARGET='http://127.0.0.1:8001'
npm.cmd run dev -- --port 5174 --strictPort
```

Open [KnowledgeCanvas](http://localhost:5174). The API explorer is [localhost:8001/docs](http://localhost:8001/docs). Use `npm.cmd` in Windows PowerShell so forwarded port arguments reach Vite correctly. There is no default administrator or password: register your own account.

For a fresh checkout, create the backend virtual environment with `python -m venv backend/.venv`, install `backend/requirements.txt` into it, and run `npm.cmd ci` in `frontend`. Model dependencies and explicit cache setup are covered in [model configuration](docs/model-configuration.md). Startup must not repeatedly download weights.

## Local configuration

The non-secret settings are:

```dotenv
MONGODB_URI=mongodb://127.0.0.1:27017
MONGODB_DATABASE=knowledgecanvas
FRONTEND_URL=http://localhost:5174
LLM_PROVIDER=google
LLM_MODEL=gemini-3.8-flash
IMAGE_PROVIDER=google
IMAGE_MODEL=gemini-3.1-flash-image
TRANSCRIPTION_PROVIDER=google
TRANSCRIPTION_MODEL=gemini-3.8-flash
EMBEDDING_MODEL=sentence-transformers/all-MiniLM-L6-v2
EMBEDDING_DIMENSION=384
LOCAL_MODELS_ONLY=true
STORAGE_PROVIDER=local
```

Keep `GOOGLE_API_KEY` only in the ignored backend environment file. Remote inference also requires explicit cost authorization through `ALLOW_PAID_PROVIDERS`. A valid key or successful model-list request does not prove image-generation quota or billing availability; see the actual provider test results before assuming it works.

## Demonstrate the workflow

1. Create a knowledge base and upload [the geometry sample](docs/sample-knowledge.md) or your own PDF/DOCX/TXT/Markdown.
2. Wait for `INDEXED`. Search a relevant phrase and inspect actual chunks and source metadata.
3. In Studio, enable knowledge grounding, select the knowledge base and preview the enhanced prompt. Edit it if needed; reviewed sources remain bound to that prompt.
4. Generate with the configured provider. A provider quota, permission or network error must remain visible; the application must not create a fake image.
5. Revisit a successful result in Gallery/History. For voice, record or upload audio and review the returned transcript before generating.
6. Run paired direct/RAG evaluation only when generation works, then record honest human scores. [Evaluation procedure](docs/evaluation.md).

Embeddings are real cached Sentence Transformers vectors persisted in MongoDB. Retrieval applies owner/KB/model filters and calculates exact cosine similarity locally. It does not simulate search and does not depend on an Atlas vector index.

## Tests and evidence

Current commands and actual outcomes are in [PROJECT_STATUS](docs/PROJECT_STATUS.md). Historical PostgreSQL/SQLite evidence is explicitly separated in [the historical audit](docs/history/2026-10-13-postgresql-audit.md); it does not verify the MongoDB rewrite.

```powershell
cd backend
.\.venv\Scripts\python.exe -m pytest -q
cd ../frontend
npm.cmd run build
npm.cmd test
$env:API_PROXY_TARGET='http://127.0.0.1:8001'
$env:E2E_PORT='5174'
npm.cmd run test:e2e
```

## Project files

- `backend/app/`: API, MongoDB persistence, authentication, providers, ingestion, worker and storage.
- `backend/tests/`: current backend and provider-boundary tests.
- `frontend/src/`: studio, voice, knowledge library, gallery, settings and evaluation.
- `frontend/e2e/`: browser integration tests against the actual API.
- `scripts/`: setup and verification helpers.
- `docs/`: specification, current audit, setup, diagrams and evidence.

Read [architecture](docs/architecture.md), [MongoDB data model](docs/database-schema.md), [RAG pipeline](docs/rag-pipeline.md), [API](docs/api.md), [local operation](docs/deployment.md) and [security](docs/security.md). This project uses pretrained models and external APIs; it does not train a new diffusion model.

## Capstone materials

- [Final report (PDF)](output/pdf/KnowledgeCanvas_AI_Final_Capstone_Report_Grp_cap_57.pdf) and [editable Word report](output/doc/KnowledgeCanvas_AI_Final_Capstone_Report_Grp_cap_57.docx)
- [A2 project poster](output/pdf/KnowledgeCanvas_AI_A2_Final_Poster.pdf) and [project synopsis](output/pdf/KnowledgeCanvas_AI_Final_Synopsis_Grp_cap_57.pdf)
- [Illustrated system architecture](output/diagrams/KnowledgeCanvas_AI_Illustrated_Architecture.pdf)


