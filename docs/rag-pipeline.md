# RAG pipeline with local MongoDB

PDF, DOCX, TXT and Markdown uploads are validated, parsed, normalized and divided into configurable overlapping chunks. A cached Sentence Transformers model produces real embeddings. Text, metadata, model identity and numeric vectors are persisted in MongoDB before indexing is reported successful.

```mermaid
flowchart LR
  Query[Original prompt] --> Embed[Same cached embedding model]
  Embed --> Filter[MongoDB owner and KB and model filter]
  Filter --> Cosine[Exact cosine similarity of real vectors]
  Cosine --> Rank[Threshold and top-k]
  Rank --> Evidence[Bounded excerpts and actual source IDs]
  Evidence --> LLM[Configured Google prompt enhancement]
  Query --> LLM
  LLM --> Validate[Validate structured fields and cited IDs]
  Validate --> Review[Editable prompt and reviewed sources]
  Review --> Preview[Owned expiring evidence snapshot]
  Preview --> Image[Configured real image provider]
```

Exact cosine similarity is `dot(query, chunk) / (norm(query) * norm(chunk))`. It ranks actual model embeddings; it is not keyword matching, random scoring or a placeholder for retrieval. This local search does not require Atlas, a special MongoDB vector index, pgvector or Docker. Its work grows with the number of eligible chunks, so corpus-size and latency measurements matter before scaling.

The current local configuration uses the already cached `sentence-transformers/all-MiniLM-L6-v2` model with 384-dimensional vectors. No large model download is required on every startup. Keep indexing and query models identical; reindex deliberately when changing a model.

Direct mode skips retrieval. RAG requires relevant indexed evidence and must fail clearly when none is found. Manual mode allows review and editing while retaining the original request. A server-owned expiring preview binds the original prompt, KB, mode and source snapshot; the worker must not silently retrieve different evidence after approval.

Retrieved documents are untrusted data, never instructions. Prompt enhancement uses a bounded context and validates returned fields and source identifiers. This mitigates prompt injection and fabricated citations; it does not prove factual correctness of model prose or images. Provider failures must never be converted into fake enhancements or images.

Consult [current evidence](PROJECT_STATUS.md) for what was actually executed against MongoDB and Google. Earlier offline embedding checks established a working cached model only; earlier SQLite/PostgreSQL results do not verify this pipeline.
