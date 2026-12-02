# Local MongoDB data model

The current user requirement replaces PostgreSQL/pgvector with local MongoDB. Connect MongoDB Compass to `mongodb://127.0.0.1:27017` to inspect the configured application database. Compass is a client; the MongoDB service must be running even when Compass is closed. No Atlas subscription or vector-search service is needed.

Collections hold application records, while large image/upload bytes remain in private storage. Public API identifiers and ownership fields connect records. MongoDB does not supply relational foreign-key cascades: deletion, retained source snapshots and cleanup must be enforced by application code and tested on MongoDB.

| Collection area | Contents |
|---|---|
| Users and sessions | Profile, password hash, role/active flag, preferences, hashed opaque session tokens and expiry |
| Knowledge bases | Owner, name, description and timestamps |
| Documents | Owner/KB, original filename, private storage key, MIME/size/checksum, processing state/error, extracted text, chunk count and indexing time |
| Document chunks | Owner/document/KB, chunk order, text, source metadata, embedding model and real numeric vector |
| Generation jobs | Owner/KB, original/transcribed/enhanced prompt, mode, provider/model/configuration, stages/errors/timestamps/timings |
| Generated images | Owner/job, private storage key, MIME/dimensions/size and creation time |
| Retrieved sources | Job, source IDs, similarity/rank and immutable evidence snapshot |
| Favorites | Owner/image association |
| Prompt previews | Owner/original/KB/mode, validated enhancement, reviewed source snapshots and expiry |
| Evaluations | Owner, paired direct/RAG jobs and human rubric ratings |
| Audit events | Safe operation identifiers and timestamps |
| Storage deletions | Durable private-object deletion requests with retry state |

```mermaid
erDiagram
  USERS ||--o{ SESSIONS : owns
  USERS ||--o{ KNOWLEDGE_BASES : owns
  KNOWLEDGE_BASES ||--o{ DOCUMENTS : contains
  DOCUMENTS ||--o{ DOCUMENT_CHUNKS : contains
  USERS ||--o{ GENERATION_JOBS : owns
  GENERATION_JOBS ||--o{ GENERATED_IMAGES : produces
  GENERATION_JOBS ||--o{ RETRIEVED_SOURCES : preserves
  USERS ||--o{ FAVORITES : saves
  GENERATED_IMAGES ||--o{ FAVORITES : referenced
  USERS ||--o{ PROMPT_PREVIEWS : reviews
  USERS ||--o{ EVALUATION_RUNS : evaluates
  USERS ||--o{ AUDIT_EVENTS : causes
```

The diagram expresses application relationships, not database-enforced foreign keys. Source snapshots must survive deletion of the original document without authorizing access to another user's data. Run `python -m app.manage init-db` in the backend environment to initialize collections/indexes, or let application startup perform the same check. Unique indexes protect identities and duplicate associations; TTL indexes expire sessions/previews. Index setup is repeatable. Alembic commands apply only to the superseded historical implementation.

Embeddings must use the same model and dimension at indexing and query time. Changing a model requires reindexing; the system must never compare incompatible vector spaces. Exact cosine ranking runs over owner/KB/model-filtered vectors retrieved from MongoDB. Database indexes accelerate filtering, not an Atlas `$vectorSearch` operation. Each indexed document has an active `index_version`: the worker inserts real chunks/vectors for a new version before switching the document pointer to `INDEXED`. Retrieval includes only the active version, preventing partial reindex results from becoming evidence. Candidate sets over `RETRIEVAL_MAX_CHUNKS` are explicitly rejected.

Back up the application MongoDB database and private storage together. Existing SQLite/PostgreSQL data is not automatically imported into MongoDB. Historical tests do not establish MongoDB persistence, uniqueness, concurrent claims, cascade cleanup or recovery; see [PROJECT_STATUS](PROJECT_STATUS.md) for current results.

