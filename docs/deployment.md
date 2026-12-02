# Local Windows operation

The current supported path is **local MongoDB + Python API/worker + Vite frontend**. The user explicitly removed Docker from the requirement. Do not install containers, PostgreSQL or Atlas to follow these instructions. Any older container/relational configuration is historical, not a required startup path.

## Startup order

1. Confirm the MongoDB Windows service is running (`Get-Service MongoDB`). Compass connects to `mongodb://127.0.0.1:27017` to inspect the configured `knowledgecanvas` database; closing Compass does not stop MongoDB.
2. Preserve/configure `backend/.env` with the exact MongoDB, frontend-origin and provider settings. API and worker must read the same database and private storage settings.
3. Start the API at `127.0.0.1:8001`, then the worker, then Vite at `localhost:5174` using the [README commands](../README.md).
4. Check `/health` and `/ready`, then test registration, uploads, real indexing/retrieval and the selected Google operations. Database readiness is not proof of provider quota.
5. Keep all windows running during generation. The worker performs indexing and image jobs; starting the frontend/API alone does not process the queue.

No Alembic command is part of MongoDB startup. Index/schema initialization follows the current MongoDB application setup. Existing SQLite/PostgreSQL data is not silently imported; migrate deliberately if old data is needed.

## Stop and restart

Use Ctrl+C in the three application terminals to stop Vite, API and worker. Keep the MongoDB database and private storage directory intact. Restart using the same environment. Interrupted image jobs must not be blindly retried, because a remote provider may have processed or charged for a request before the interruption.

Do not delete the MongoDB database or storage folder as a routine restart step. A durable storage-cleanup queue retries object deletion after temporary failures. Keep provider/bucket/root settings stable until existing objects and pending deletions have been migrated.

## Before exposing the application remotely

The verified target is local development, not a published production deployment. A remote deployment additionally needs HTTPS, secure cookies, an exact permitted frontend origin, authenticated/restricted MongoDB access, bounded upload/request limits, shared rate limiting for multiple API instances, monitoring and backups. MongoDB standalone multi-document operations and worker/deletion concurrency need explicit recovery testing. A static frontend host does not run the Python worker or provide a GPU.

Back up the MongoDB database and private files together. Monitor failed jobs, Google errors/quota, disk space and pending storage deletions. Local exact vector search scans eligible chunks; measure latency and corpus limits before serving a larger workload.

[PROJECT_STATUS](PROJECT_STATUS.md) lists actual current checks. No cloud deployment is claimed live.
