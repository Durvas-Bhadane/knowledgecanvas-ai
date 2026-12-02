# Architecture

The user-selected runtime is a local Windows application: React/Vite → FastAPI → local MongoDB, with a separate Python worker. MongoDB Compass is the optional database inspection client; the MongoDB Windows service stores the data. Docker, PostgreSQL, pgvector, Redis and MongoDB Atlas are not required by this configuration.

This choice supersedes the corresponding stack requirements in the original master specification. See [current verification](PROJECT_STATUS.md), rather than historical PostgreSQL results, for evidence about this implementation.

```mermaid
flowchart LR
  Browser[React studio] --> API[FastAPI /api/v1]
  API --> DB[(Local MongoDB)]
  Compass[MongoDB Compass] --> DB
  Worker[Python database-polling worker] --> DB
  Worker --> Embed[Cached Sentence Transformers]
  Worker --> LLM[Configured Google LLM]
  Worker --> Images[Configured image provider]
  API --> Speech[Configured transcription provider]
  API --> Files[Private local files]
  Worker --> Files
```

MongoDB stores users, hashed sessions, knowledge bases, documents, real embedding vectors, jobs, image metadata, evidence snapshots and evaluation records. Images and original uploads are stored as private files; authenticated endpoints deliver image bytes. The worker claims queued records and updates real processing stages. Long-running image requests are not automatically replayed after a worker interruption.

```mermaid
flowchart TD
  Upload[Authenticated upload] --> Validate[Size and content validation]
  Validate --> Save[Private file and MongoDB document]
  Save --> Queue[Queued document]
  Queue --> Extract[Worker text extraction]
  Extract --> Chunk[Overlapping chunks and source metadata]
  Chunk --> Embed[Real cached embedding model]
  Embed --> Persist[MongoDB chunks and numeric vectors]
  Persist --> Indexed[Mark indexed after persistence]
  Extract --> Failed[Record actionable failure]
  Embed --> Failed
```

Retrieval filters chunks by owner, knowledge base and compatible embedding model, then calculates exact cosine similarity over the stored vectors. This is real semantic retrieval, not text matching or fabricated search results. It needs no Atlas vector index. The local exhaustive calculation is appropriate for a small project corpus; it is not an approximate-nearest-neighbor service or a claim of large-scale performance.

```mermaid
sequenceDiagram
  participant U as Browser
  participant A as API
  participant D as MongoDB
  participant W as Worker
  participant P as Image provider
  participant S as Private files
  U->>A: Submit authenticated prompt and settings
  A->>D: Persist queued job
  A-->>U: Job ID
  W->>D: Atomically claim queued job
  W->>W: Retrieve and enhance if enabled
  W->>P: Request real image
  P-->>W: Image bytes or provider error
  W->>S: Validate and save actual bytes
  W->>D: Save image metadata and terminal status
  U->>A: Poll job
  A->>D: Read owner-scoped records
  A-->>U: Actual stage or actionable failure
```

```mermaid
flowchart LR
  Mic[Microphone permission] --> Record[MediaRecorder start and stop]
  Record --> Playback[Local playback]
  Upload[Audio file upload] --> Validate[Authenticated size and format validation]
  Playback --> Validate
  Validate --> Temp[Temporary audio file]
  Temp --> Speech[Configured real speech provider]
  Speech --> Text[Editable transcription]
  Speech --> Cleanup[Temporary file cleanup]
  Text --> Studio[Prompt and retained transcription]
```

```mermaid
stateDiagram-v2
  [*] --> QUEUED
  QUEUED --> VALIDATING
  VALIDATING --> RETRIEVING_CONTEXT: RAG
  RETRIEVING_CONTEXT --> ENHANCING_PROMPT
  RETRIEVING_CONTEXT --> GENERATING_IMAGE: reviewed prompt
  VALIDATING --> ENHANCING_PROMPT: enhancement
  VALIDATING --> GENERATING_IMAGE: direct or manual
  ENHANCING_PROMPT --> GENERATING_IMAGE
  GENERATING_IMAGE --> STORING_RESULT
  STORING_RESULT --> COMPLETED
  VALIDATING --> FAILED
  RETRIEVING_CONTEXT --> FAILED
  ENHANCING_PROMPT --> FAILED
  GENERATING_IMAGE --> FAILED
  STORING_RESULT --> FAILED
  COMPLETED --> [*]
  FAILED --> [*]
```

Transcription happens before submission, not as a simulated image-job stage. Provider SDKs and pretrained models perform inference; this project does not train a diffusion model. A diagram describes the code boundary and is never treated as execution evidence.
