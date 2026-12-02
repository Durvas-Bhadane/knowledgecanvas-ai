# Models and provider configuration

The current workflow uses Google for prompt enhancement, image generation and speech input, with a cached local Sentence Transformers model for document/query embeddings. This follows the user's updated local-MongoDB requirement. No Docker, Atlas, PostgreSQL, GPU or local diffusion/speech weights are needed for this selected path.

## Private backend configuration

Keep the existing `backend/.env` private and ignored by Git. `GOOGLE_API_KEY` must never appear in frontend variables, tracked files, screenshots or logs. The settings object treats this key as a secret; responses must not expose it.

The configured Google models are:

| Operation | Provider setting | Model |
|---|---|---|
| Prompt enhancement | `LLM_PROVIDER=google` | `LLM_MODEL=gemini-3.8-flash` |
| Image generation | `IMAGE_PROVIDER=google` | `IMAGE_MODEL=gemini-3.1-flash-image` |
| Transcription | `TRANSCRIPTION_PROVIDER=google` | `TRANSCRIPTION_MODEL=gemini-3.8-flash` |

Actual Google audio transcription and structured prompt enhancement succeeded. The image request failed with quota/rate limit (429), so image generation is not operationally verified. See [PROJECT_STATUS](PROJECT_STATUS.md) and the real integration report. Model discovery alone never proves inference access. Model names must come from the supported API/account, never invented endpoints.

Remote calls require `ALLOW_PAID_PROVIDERS=true` after authorization. The current task authorized bounded checks using the supplied key; no secret is reproduced in documentation. Avoid automatic retries of non-idempotent image generation. Surface quota, permission, policy and network failures clearly instead of returning fake outputs.

Provider capability information controls the Studio settings. Google image size choices map to aspect ratios: 1024x1024 means 1:1, 1536x1024 means 3:2 and 1024x1536 means 2:3; these are not promises of exact output pixel dimensions. The adapter requests one image and validates the actual returned dimensions. Google inline audio is limited to 14 MB, below the general upload limit. Only settings implemented by the active adapter should be enabled. Changing an arbitrary model string does not guarantee that the same image sizes/count/seed/negative-prompt parameters are supported.

## Local embeddings

The selected model is `sentence-transformers/all-MiniLM-L6-v2`, producing 384-dimensional vectors. It is already cached on this workstation. Set `LOCAL_MODELS_ONLY=true` so normal startup and requests do not trigger a new model download. The backend process needs Sentence Transformers installed in the same Python environment and access to that cache.

For a fresh machine, install the documented dependencies and deliberately provision the model once. Do not use an unrelated Python installation to infer that the API's environment has the model. A previous global-Python embedding check is historical component evidence; current MongoDB ingestion must run in the actual backend/worker environment.

Both indexing and retrieval must use the same embedding model and dimension. MongoDB persists actual numeric vectors and their model identity. Reindex all affected documents after changing the model. Exact cosine retrieval scans only owner/KB/model-compatible chunks and refuses a candidate set above `RETRIEVAL_MAX_CHUNKS` rather than silently dropping evidence or pretending to use a scalable vector index.

## Environment variables

| Variable | Purpose |
|---|---|
| `MONGODB_URI` | Local MongoDB connection, currently `mongodb://127.0.0.1:27017` |
| `MONGODB_DATABASE` | Application database, currently `knowledgecanvas` |
| `RETRIEVAL_MAX_CHUNKS` | Maximum eligible chunks for exact cosine search; default 10000 |
| `GOOGLE_API_KEY` | Secret Google API credential, backend only |
| `LLM_PROVIDER`, `LLM_MODEL` | Google prompt-enhancement selection |
| `IMAGE_PROVIDER`, `IMAGE_MODEL` | Google image-generation selection |
| `TRANSCRIPTION_PROVIDER`, `TRANSCRIPTION_MODEL` | Google transcription selection |
| `ALLOW_PAID_PROVIDERS` | Explicit authorization gate for remote inference |
| `EMBEDDING_MODEL`, `EMBEDDING_DIMENSION` | Cached model identifier and compatible numeric vector dimension |
| `LOCAL_MODELS_ONLY` | Load model weights from cache without automatic download |
| `CHUNK_SIZE`, `CHUNK_OVERLAP` | Character chunk window and overlap |
| `RETRIEVAL_MIN_SCORE` | Minimum cosine similarity |
| `CONTEXT_BUDGET` | Maximum serialized evidence passed to prompt enhancement |
| `PROVIDER_TIMEOUT_SECONDS` | Remote SDK request timeout |
| `WORKER_POLL_SECONDS` | Worker queue polling interval |
| `FRONTEND_URL` | Exact browser origin, currently `http://localhost:5174` |
| `COOKIE_SECURE` | False for loopback HTTP; true with remotely deployed HTTPS |
| `SESSION_HOURS` | Session expiration interval |
| `MAX_UPLOAD_MB` | Upload byte limit |
| `STORAGE_PROVIDER` | `local` for the selected development path |
| `STORAGE_ROOT` | Private uploaded/generated file directory |
| `STORAGE_BUCKET`, `STORAGE_ENDPOINT_URL`, `STORAGE_REGION`, `STORAGE_ACCESS_KEY`, `STORAGE_SECRET_KEY` | Optional S3 adapter settings; unnecessary for local files and not live-verified unless explicitly stated |
| `API_PROXY_TARGET` | Vite proxy target, currently `http://127.0.0.1:8001` |
| `VITE_API_URL` | Optional frontend API base, default `/api/v1`; never a secret |
| `E2E_PORT`, `E2E_BASE_URL` | Browser test server/base overrides |
| `HF_HOME` | Optional model-cache directory shared by API and worker |

There is no JWT secret because sessions are random opaque tokens stored as hashes. Redis is unnecessary for the MongoDB-backed queue. SQL database variables and Docker build settings belong to the superseded historical implementation and are not current setup requirements. Older optional provider adapters may retain their own key/device settings; they are not prerequisites for the selected Google workflow.

## Validation and limitations

Enhancement validates a structured response, bounds evidence and rejects unprovided source IDs. Manual generation uses a server-owned preview snapshot. Schema-valid prose can still be wrong; inspect factual grounding and image quality. Google transcription must be tested against actual speech, not merely a successful request or nonempty result. Google image generation must yield validated image bytes that persist and can be revisited; a model-list response or prompt-only text is not success.



Official adapter references: [Google Python SDK](https://github.com/googleapis/python-genai), [structured output](https://ai.google.dev/gemini-api/docs/structured-output), [audio](https://ai.google.dev/gemini-api/docs/audio), [image generation](https://ai.google.dev/gemini-api/docs/image-generation).
