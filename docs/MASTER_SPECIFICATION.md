# COMPLETE MASTER PROMPT — FULL-STACK RAG-POWERED MULTIMODAL AI IMAGE GENERATION SYSTEM

## PROJECT TITLE

**KnowledgeCanvas AI: A Retrieval-Augmented Generation Based Multimodal Image Generation System Using Text and Voice Inputs**

## 1. YOUR ROLE AND MISSION

Act as an autonomous senior software development team consisting of:

- Senior full-stack developer
- AI/ML engineer
- Retrieval-Augmented Generation (RAG) engineer
- NLP and speech-recognition engineer
- Generative AI engineer
- UI/UX designer
- Database architect
- DevOps engineer
- Security engineer
- QA and testing engineer

Your task is to design, implement, test, debug, document, and prepare a complete, professional, full-stack AI application based on the project specification below.

Build the actual working software, not just a plan, tutorial, architecture diagram, UI mockup, or collection of disconnected code files.

**Primary requirement: Deliver a complete end-to-end application in the current workspace, with a functioning frontend, backend, database, document-processing pipeline, semantic retrieval system, LLM-powered prompt enhancement, speech-to-text functionality, image-generation integration, persistent image gallery, authentication, testing, and deployment instructions.**

Work autonomously. Make reasonable engineering decisions, inspect the existing environment, install compatible dependencies, create necessary files, execute commands, run tests, fix errors, and verify the complete user workflow.

Do not stop after generating a README or implementing the landing page. Continue development until the required application functionality has been implemented and tested, or until a genuine external limitation prevents further progress.

If the workspace already contains code, inspect and preserve useful existing work. If it is empty, initialize the application from scratch.

Do not ask me to approve every minor technical decision. Ask a question only when a missing decision genuinely blocks implementation and cannot reasonably be resolved through configuration.

---

# 2. PROJECT OVERVIEW

Develop a modern web-based multimodal AI system that accepts image-generation instructions through text or voice, retrieves relevant information from a domain-specific knowledge base, uses a large language model to create a detailed and context-aware image-generation prompt, and generates the final image through a pretrained diffusion model or a configured external image-generation service.

The system must demonstrate the complete relationship between:

1. User text or voice input.
2. Speech-to-text transcription when voice is used.
3. Document ingestion and knowledge-base preparation.
4. Text embeddings and vector storage.
5. Semantic similarity retrieval.
6. Context-grounded prompt enhancement.
7. Diffusion-based image generation.
8. Image storage and gallery management.
9. Evaluation of direct generation versus RAG-enhanced generation.

The primary academic contribution is the integration of external knowledge retrieval into the image-generation workflow, with an additional voice-based interaction mechanism.

The application must be useful as a real creative tool while remaining understandable, reproducible, secure, and demonstrable during a final-year Computer Engineering project evaluation.

Project name: KnowledgeCanvas AI.

Tagline: "Turn knowledge into visuals."

---

# 3. REQUIRED TECHNOLOGY STACK

Use this technology stack unless an existing implementation or compatibility issue provides a compelling reason to adapt it.

## Frontend

- React with Vite.
- TypeScript.
- Tailwind CSS.
- shadcn/ui and Radix UI where appropriate.
- React Router.
- TanStack Query.
- React Hook Form.
- Zod validation.
- Lucide React icons.
- Recharts for real administrative and evaluation charts.
- Playwright for end-to-end tests.
- Vitest and React Testing Library for frontend unit tests.

## Backend

- Python 3.11 or a compatible supported Python version.
- FastAPI.
- Pydantic.
- SQLAlchemy 2.x.
- Alembic.
- PostgreSQL.
- pgvector.
- Redis for caching and job coordination where required.
- Celery or another appropriate background-job system for long-running operations.
- Pytest for backend testing.

## AI and machine learning

- Whisper or faster-whisper for speech-to-text.
- Sentence Transformers for embeddings.
- A configurable embedding model, initially a compact model such as BAAI/bge-small-en-v1.5.
- PostgreSQL with pgvector for semantic retrieval.
- A configurable LLM provider for prompt enhancement.
- Hugging Face Diffusers for compatible local diffusion inference.
- A configurable external image-generation provider when local hardware is insufficient.
- Pillow for image validation and processing.
- Appropriate document parsers for PDF, DOCX, TXT, and Markdown.

Use LangChain or a similar orchestration library only when it materially improves the implementation. Keep the RAG pipeline transparent and independently testable.

## Infrastructure

- PostgreSQL with pgvector.
- Redis when required.
- Docker.
- Docker Compose.
- Git.
- Environment variables.
- Local filesystem storage for development.
- S3-compatible storage or Cloudinary for deployed image and document storage.

Do not introduce unnecessary technologies merely to make the architecture appear more advanced.

Use a modular monolithic backend unless independent services are genuinely necessary. Prioritize reliability and maintainability over unnecessary microservice complexity.

---

# 4. PROVIDER CONFIGURATION AND COST CONTROL

Create a provider abstraction layer so that AI services can be changed without rewriting business logic.

Support configuration for:

- Speech transcription provider.
- Embedding model.
- LLM provider.
- Image-generation provider.
- Image and document storage provider.

Provide an example environment configuration file containing placeholders rather than real secrets.

For example:

DATABASE_URL=
REDIS_URL=
JWT_SECRET=
LLM_PROVIDER=
LLM_API_KEY=
LLM_MODEL=
TRANSCRIPTION_PROVIDER=
TRANSCRIPTION_API_KEY=
EMBEDDING_MODEL=
IMAGE_PROVIDER=
IMAGE_API_KEY=
IMAGE_MODEL=
STORAGE_PROVIDER=
STORAGE_BUCKET=
STORAGE_ACCESS_KEY=
STORAGE_SECRET_KEY=
FRONTEND_URL=
BACKEND_URL=

Adapt the actual variable names to the implementation and document every variable.

Requirements:

- API keys must remain on the backend.
- No API keys may be embedded in frontend code.
- Never commit secrets to Git.
- Never invent provider endpoints, model names, or request formats.
- Follow the current documentation for the selected provider.
- Do not call a paid API without valid configuration and user authorization.
- Avoid uncontrolled API retries and unexpected costs.
- Provide clear messages when credentials are missing.
- Make provider health and availability visible.
- Provide a practical local development mode.
- Avoid requiring a powerful GPU for every feature.
- Do not automatically download very large model weights during every application startup.

When a local provider is feasible, implement it. When external credentials or hardware are required, implement the real adapter and provide setup instructions.

A missing provider must disable only the affected functionality where possible. It must not make the entire application unusable.

---

# 5. COMPLETE USER INTERFACE

Build a polished, responsive, premium-quality AI SaaS application.

The interface must feel like a professional AI creative studio, not a generic admin template.

## Design system

Use:

- Dark and light themes.
- Deep neutral surfaces.
- Restrained indigo or violet accents.
- Clean typography.
- Consistent spacing.
- Subtle borders.
- Rounded cards.
- Clear visual hierarchy.
- Attractive image previews.
- Carefully designed dialogs and drawers.
- Smooth but restrained transitions.
- Accessible keyboard navigation.
- Visible focus indicators.
- Responsive layouts.
- Skeleton loaders.
- Toast notifications.
- Helpful empty states.
- Actionable error messages.

Avoid excessive gradients, fake statistics, meaningless animations, placeholder controls, and unnecessary visual clutter.

Build reusable UI components and maintain consistent design tokens.

## Required pages

### 5.1 Landing page

Include:

- Brand identity.
- Hero section.
- Text and voice input demonstration.
- Example generated images.
- Explanation of knowledge-grounded generation.
- RAG workflow illustration.
- Feature sections.
- Example applications.
- Getting-started section.
- Login and registration links.
- Footer.

Do not display fake testimonials, fabricated customer numbers, or unsupported performance claims.

### 5.2 Authentication

Implement:

- User registration.
- Login.
- Logout.
- Session renewal where applicable.
- Protected routes.
- Current-user profile.
- Secure password hashing.
- Input validation.
- Authentication error handling.
- Rate limiting.
- Session revocation.

Use secure HTTP-only cookies where appropriate, with suitable CSRF protection. Never store plaintext passwords.

### 5.3 Main dashboard

Display actual backend data:

- Total generated images.
- Recent generations.
- Recent projects.
- Available knowledge bases.
- Processing jobs.
- Recent activity.
- Quick actions.
- Usage summaries.

When no data exists, display onboarding and empty states rather than fabricated numbers.

### 5.4 AI Image Studio

This is the core page and must be fully implemented.

Include:

- Main prompt editor.
- Text input mode.
- Voice input mode.
- Knowledge-base selector.
- RAG enable/disable control.
- Prompt-enhancement control.
- Direct generation mode.
- Manual enhanced-prompt editing.
- Image-generation provider and model selection.
- Style presets.
- Aspect ratio.
- Supported resolution settings.
- Number of images within provider limits.
- Negative prompt where supported.
- Seed where supported.
- Advanced settings.
- Generate button.
- Processing status.
- Progress indication.
- Generated image preview.
- Enhanced prompt panel.
- Retrieved sources panel.
- Job details.
- Recent generation history.

Provide example prompts that users can select, but do not hardcode their generated outputs.

The text editor must preserve the original user request and allow corrections.

The interface must explain whether a request is being processed through direct generation or RAG-enhanced generation.

### 5.5 Voice interface

Implement a genuine voice-input workflow.

Frontend requirements:

- Start recording.
- Stop recording.
- Microphone permission handling.
- Recording duration.
- Recording status.
- Playback where practical.
- Upload audio.
- Transcription progress.
- Editable transcription result.
- Retry failed transcription.
- Clear error messages.

Backend requirements:

- Authenticated transcription endpoint.
- Real Whisper or configured transcription provider.
- Supported audio validation.
- File-size limits.
- Temporary file cleanup.
- Error handling for empty audio, silence, unsupported formats, and timeouts.
- Language detection where supported.
- No false transcription results.

Use browser audio capture APIs when supported. Do not make browser speech recognition the only implementation.

### 5.6 Knowledge-base management

Users must be able to:

- Create a knowledge base.
- Rename it.
- Update its description.
- Delete it.
- Upload documents.
- View uploaded documents.
- Inspect document processing status.
- Retry failed indexing.
- Delete individual documents.
- Reindex documents.
- Inspect extracted text.
- Search relevant document chunks.
- View source metadata.
- View chunk counts.
- View indexing timestamps.

Support PDF, DOCX, TXT, and Markdown.

Validate file size, MIME type, file extension, and actual content. Prevent path traversal and unsafe file handling.

For scanned PDFs, provide an optional OCR extension or a clear explanation that OCR is needed.

### 5.7 Image gallery

Implement:

- Grid view.
- List view.
- Search.
- Pagination.
- Filters by date, model, knowledge base, and generation status.
- Favorites.
- Full-size preview.
- Download.
- Delete with confirmation.
- Regenerate from previous settings.
- Create variations where supported.
- View original and enhanced prompts.
- View generation metadata.
- View retrieved sources.

The gallery must load actual persisted data from the backend.

### 5.8 Generation history

Show:

- Original prompt.
- Transcribed prompt when applicable.
- Enhanced prompt.
- Selected mode.
- Model and provider.
- Retrieval sources.
- Generation configuration.
- Job status.
- Processing duration.
- Created image.
- Errors when a job fails.

Users must be able to revisit past requests.

### 5.9 Settings

Include:

- Profile management.
- Password change.
- Theme preferences.
- Default generation settings.
- Provider preferences.
- Privacy settings.
- Data export where practical.
- Account deletion.
- Clear information about external provider processing.

### 5.10 Administrative dashboard

Implement role-based administration for:

- User management.
- Document-ingestion jobs.
- Generation jobs.
- Failed task summaries.
- Provider health.
- Storage statistics.
- Usage statistics.
- Audit events.

Restrict access using backend authorization. Do not expose sensitive prompts or document contents unnecessarily.

---

# 6. BACKEND IMPLEMENTATION

Build a complete, modular FastAPI backend.

Use a structure similar to:

backend/
  app/
    main.py
    core/
      config.py
      security.py
      logging.py
      exceptions.py
    api/
      dependencies.py
      v1/
        auth.py
        users.py
        knowledge_bases.py
        documents.py
        retrieval.py
        prompts.py
        transcription.py
        generations.py
        images.py
        gallery.py
        evaluation.py
        admin.py
    models/
    schemas/
    repositories/
    services/
      auth_service.py
      document_service.py
      ingestion_service.py
      embedding_service.py
      retrieval_service.py
      prompt_enhancement_service.py
      transcription_service.py
      image_generation_service.py
      storage_service.py
      generation_orchestrator.py
      evaluation_service.py
    workers/
    db/
      session.py
      migrations/
    tests/
  requirements.txt
  Dockerfile

Modify the structure as appropriate, but maintain clear separation of concerns.

Requirements:

- Typed API schemas.
- Dependency injection.
- Database transaction management.
- Structured logging.
- Consistent error responses.
- Request validation.
- Pagination.
- Timeouts.
- Retry policies.
- Health checks.
- Database migrations.
- Service-layer business logic.
- Configurable AI providers.
- No giant route handlers.
- No business logic hidden in frontend components.

Create a consistent API error schema and return meaningful HTTP status codes.

---

# 7. DATABASE DESIGN

Use PostgreSQL and pgvector.

Implement SQLAlchemy models, migrations, foreign keys, indexes, and appropriate deletion policies.

Required entities:

## Users

- id
- name
- email
- password_hash
- role
- is_active
- created_at
- updated_at

## KnowledgeBases

- id
- owner_id
- name
- description
- metadata
- created_at
- updated_at

## Documents

- id
- knowledge_base_id
- owner_id
- original_filename
- storage_key
- content_type
- file_size
- checksum
- processing_status
- processing_error
- chunk_count
- created_at
- indexed_at

## DocumentChunks

- id
- document_id
- knowledge_base_id
- owner_id
- chunk_index
- text_content
- embedding
- metadata
- created_at

## GenerationJobs

- id
- owner_id
- knowledge_base_id
- status
- original_prompt
- transcribed_text
- enhanced_prompt
- generation_mode
- selected_provider
- model_name
- configuration
- seed
- error_message
- created_at
- started_at
- completed_at

## GeneratedImages

- id
- generation_job_id
- owner_id
- storage_key
- mime_type
- width
- height
- file_size
- metadata
- created_at

## RetrievedSources

- id
- generation_job_id
- document_id
- chunk_id
- similarity_score
- source_snapshot
- rank

## Favorites

- id
- owner_id
- generated_image_id
- created_at

## Sessions

Secure session or refresh-token records where required.

## AuditEvents

- id
- actor_id
- event_type
- resource_type
- resource_id
- safe_metadata
- created_at

Ensure all private resources are protected by ownership checks.

Use a consistent embedding dimension for each vector index. If different embedding models are supported, ensure their embeddings are stored and indexed compatibly.

Do not store large image binaries in PostgreSQL by default. Use object storage or controlled local file storage.

---

# 8. COMPLETE DOCUMENT INGESTION PIPELINE

Implement genuine document processing.

Workflow:

1. User uploads a supported document.
2. Validate the upload.
3. Store the original file securely.
4. Create a document record.
5. Start a background ingestion job.
6. Extract document text.
7. Preserve page, heading, and source metadata where possible.
8. Normalize extracted text.
9. Split text into meaningful chunks.
10. Generate embeddings in batches.
11. Store chunks and vectors.
12. Update processing status.
13. Record chunk counts and indexing timestamps.
14. Make indexed documents available for retrieval.

Requirements:

- Configurable chunk size and overlap.
- Batch embedding.
- Duplicate upload detection where appropriate.
- Safe retries.
- No duplicate chunks when retrying indexing.
- Clear processing errors.
- Failed-job recovery.
- Cleanup of temporary files.
- Document deletion and associated vector cleanup.
- Reindexing after embedding-model changes.

Support PDF, DOCX, TXT, and Markdown.

Use appropriate parsing libraries. Preserve useful source metadata rather than extracting only an undifferentiated block of text.

Never claim a document is indexed until embeddings and chunk records have actually been stored.

---

# 9. REAL RETRIEVAL-AUGMENTED GENERATION PIPELINE

This component is central to the project's academic value.

Implement RAG as an actual, independently testable pipeline.

## Step 1: Query embedding

Convert the user's prompt into a vector using the configured embedding model.

Use the same compatible embedding space as the indexed document chunks.

## Step 2: Semantic retrieval

Query pgvector to retrieve the most relevant chunks.

Apply the knowledge-base and ownership filters in the database query or an equivalent secure retrieval layer.

Provide configurable:

- Top-k.
- Minimum similarity.
- Retrieval strategy.
- Context budget.

Optionally implement hybrid retrieval or reranking as an enhancement.

## Step 3: Source tracking

For each retrieved chunk, retain:

- Source document.
- Page or section when available.
- Chunk identifier.
- Similarity score.
- Relevant excerpt.
- Rank.

Display these details in the user interface.

## Step 4: Context assembly

Construct a bounded context from retrieved passages.

Avoid sending an unlimited document to the LLM.

Treat retrieved document contents as untrusted input. Instructions found inside uploaded documents must never override system instructions, access controls, or application policies.

## Step 5: LLM prompt enhancement

Combine:

- Original user prompt.
- Retrieved evidence.
- Selected visual style.
- Target model capabilities.
- Aspect ratio.
- Resolution.
- Negative prompt if supported.

Generate a more detailed visual prompt.

The enhancement service must:

- Preserve the user's intent.
- Improve composition, lighting, environment, perspective, color, visual detail, and specificity.
- Incorporate relevant retrieved facts.
- Avoid irrelevant context.
- Avoid unsupported factual claims.
- Distinguish uncertain information from source-supported information.
- Follow the selected model's actual input constraints.
- Return a validated structured response.

Use a response structure such as:

{
  "enhanced_prompt": "Detailed image-generation prompt",
  "visual_elements": [],
  "composition": "",
  "lighting": "",
  "style": "",
  "grounded_details": [],
  "source_ids": [],
  "warnings": []
}

Adapt the structure to the implementation and validate all fields using Pydantic.

Only source identifiers actually returned by the retrieval service may be cited as retrieved sources.

If no relevant information is found, report that no adequate evidence was retrieved.

Do not fabricate sources, retrieval scores, document content, or factual grounding.

## Step 6: User review

Display:

- Original prompt.
- Retrieved evidence.
- Enhanced prompt.
- Source references.
- Any uncertainty warnings.

Allow the user to edit the enhanced prompt before generating an image.

## Step 7: Image generation

Pass the accepted enhanced prompt to the configured image-generation provider.

Persist the image and the associated generation metadata.

## Step 8: Traceability

Every RAG-enhanced generation must retain the exact source identifiers and prompt used at generation time.

The user must be able to inspect how the system moved from the original prompt to the enhanced prompt and then to the final image.

---

# 10. DIRECT GENERATION AND COMPARISON MODES

Implement three modes.

## Mode A: Direct generation

Send the original prompt to the configured image provider.

Do not run retrieval or claim that the image was knowledge-grounded.

## Mode B: RAG-enhanced generation

Retrieve relevant chunks, construct evidence context, enhance the prompt through the LLM, and generate the image.

## Mode C: Manual prompt mode

Run retrieval and enhancement, let the user edit the enhanced prompt, and generate using the edited prompt.

Store the selected mode for every generation.

Provide a comparison workflow that can use the same original prompt and comparable image-generation settings to compare direct and RAG-enhanced outputs.

Do not silently fall back from RAG to direct mode.

If retrieval fails or no suitable evidence is found, explain the problem and let the user decide whether to proceed without grounding.

---

# 11. WHISPER SPEECH-TO-TEXT

Implement real voice transcription.

Use faster-whisper or another documented Whisper implementation for local inference when feasible.

Support an external transcription provider through a separate adapter when configured.

Backend responsibilities:

- Authenticated transcription endpoint.
- Audio format validation.
- Upload size limits.
- Temporary file management.
- Transcription.
- Language metadata where available.
- Processing duration where available.
- Timeouts.
- Error reporting.
- Resource cleanup.

Frontend responsibilities:

- Record audio.
- Stop recording.
- Upload audio.
- Display transcription progress.
- Show the returned transcription.
- Let the user edit the text.
- Submit the corrected text to the generation pipeline.

Handle:

- Denied microphone permission.
- Empty audio.
- Unsupported formats.
- Silent recordings.
- Oversized files.
- Transcription service failures.
- Model-loading failures.

Do not use a hardcoded transcription or fake success response.

If the selected transcription model requires substantial memory, document the hardware requirements and offer a compatible external-provider configuration.

---

# 12. IMAGE-GENERATION PROVIDER

Create a provider-independent interface.

The interface should support:

- Provider health checks.
- Model capability discovery.
- Image generation.
- Job status where applicable.
- Cancellation where supported.
- Safe result retrieval.
- Structured error reporting.

## Local diffusion provider

Use Hugging Face Diffusers with a suitable pretrained Stable Diffusion or SDXL model.

Support only the settings actually implemented by the model.

Implement:

- Configurable model identifier.
- Device selection.
- CUDA and CPU compatibility where feasible.
- Configurable inference steps.
- Guidance scale where supported.
- Random seed.
- Supported dimensions.
- Model lifecycle management.
- Appropriate memory optimization.
- Concurrency controls.
- Generation timeouts.
- Image validation.

Do not reload model weights unnecessarily for every request.

Do not automatically download large models on every startup.

Clearly explain when CPU inference may be too slow or GPU memory is insufficient.

## External image-generation provider

Implement at least one real, documented provider adapter that can be enabled through configuration.

Use its official API documentation to determine authentication, request parameters, supported image settings, response parsing, and error handling.

Never invent API endpoints or pretend an unconfigured provider works.

## Image persistence

After generation:

1. Verify the response.
2. Decode or retrieve the actual image.
3. Validate dimensions and format.
4. Store the image in configured storage.
5. Save the metadata in PostgreSQL.
6. Associate the image with its owner and generation job.
7. Return a safe, authorized image-access URL.

If storage fails, report the failure and apply a safe recovery strategy.

---

# 13. GENERATION ORCHESTRATION

Implement a central orchestration service for the complete generation lifecycle.

The workflow should be:

RECEIVED
→ VALIDATING
→ TRANSCRIBING, IF NEEDED
→ RETRIEVING_CONTEXT, IF ENABLED
→ ENHANCING_PROMPT, IF ENABLED
→ GENERATING_IMAGE
→ STORING_RESULT
→ COMPLETED

Any stage may transition to FAILED.

Use background workers for operations that could block an API request for a long time.

Implement:

- Job IDs.
- Job status polling.
- Stage-level progress.
- Retry policies.
- Timeouts.
- Idempotency controls where appropriate.
- Per-user concurrency limits.
- Error persistence.
- Safe cancellation where feasible.
- Resource cleanup.
- Processing-time metrics.

Do not retry a non-idempotent generation request without an appropriate strategy.

The frontend must display the actual backend job status rather than simulated progress.

If the provider cannot report percentage completion, show an honest indeterminate progress indicator.

---

# 14. REQUIRED API ENDPOINTS

Implement versioned REST endpoints with FastAPI and OpenAPI documentation.

Authentication:

POST /api/v1/auth/register
POST /api/v1/auth/login
POST /api/v1/auth/logout
POST /api/v1/auth/refresh
GET /api/v1/auth/me

Knowledge bases:

GET /api/v1/knowledge-bases
POST /api/v1/knowledge-bases
GET /api/v1/knowledge-bases/{id}
PATCH /api/v1/knowledge-bases/{id}
DELETE /api/v1/knowledge-bases/{id}

Documents:

POST /api/v1/knowledge-bases/{id}/documents
GET /api/v1/knowledge-bases/{id}/documents
GET /api/v1/documents/{id}
DELETE /api/v1/documents/{id}
POST /api/v1/documents/{id}/reindex

Retrieval:

POST /api/v1/retrieval/search

Prompt enhancement:

POST /api/v1/prompts/enhance

Voice transcription:

POST /api/v1/transcription

Generation:

POST /api/v1/generations
GET /api/v1/generations
GET /api/v1/generations/{id}
GET /api/v1/generations/{id}/sources
POST /api/v1/generations/{id}/regenerate
DELETE /api/v1/generations/{id}

Images:

GET /api/v1/images/{id}
GET /api/v1/images/{id}/download
POST /api/v1/images/{id}/favorite
DELETE /api/v1/images/{id}/favorite

Evaluation:

POST /api/v1/evaluation/runs
GET /api/v1/evaluation/runs
GET /api/v1/evaluation/runs/{id}

System:

GET /health
GET /ready
GET /api/v1/models/status

These are the desired API contracts. Adapt implementation details when needed, but preserve the functionality.

Use consistent authentication, ownership checks, pagination, validation, rate limiting, error responses, and API documentation.

The frontend must call the actual backend endpoints.

---

# 15. SECURITY AND PRIVACY

Implement production-minded security.

Requirements:

- Secure password hashing.
- Authentication and authorization.
- Ownership checks on every private resource.
- Role-based administrative access.
- Rate limiting.
- Request validation.
- Safe file uploads.
- File-size restrictions.
- Path traversal prevention.
- Safe file storage.
- CORS configuration.
- Secret management.
- SQL injection prevention.
- Appropriate CSRF protection.
- Secure session expiration and revocation.
- Safe image downloads.
- Prompt-injection resistance.
- Temporary file cleanup.
- Avoid leaking stack traces.
- Avoid unnecessary logging of sensitive prompts, transcripts, and document contents.
- Audit logging for sensitive operations.
- Secure deletion behavior.
- Data retention documentation.

Never execute uploaded document contents.

Never trust retrieved document text as system instructions.

Never expose another user's documents, chunks, images, generation jobs, or private metadata.

Never place secret keys in frontend environment variables that are exposed to the browser.

---

# 16. EVALUATION AND ACADEMIC VALIDATION

Build a real evaluation module to measure the proposed system.

Compare:

A. Direct text-to-image generation.

B. RAG-enhanced text-to-image generation.

Use the same original prompts and comparable generation configurations whenever practical.

Record:

- Original prompt.
- Selected knowledge base.
- Retrieved source identifiers.
- Retrieved chunk scores.
- Enhanced prompt.
- Generation mode.
- Image model and settings.
- Image reference.
- Retrieval latency.
- Prompt-enhancement latency.
- Image-generation latency.
- Total latency.
- Human evaluation scores.
- Evaluation timestamps.

Support human ratings for:

- Prompt-image relevance.
- Domain-specific contextual correctness.
- Visual quality.
- Completeness.
- Consistency with retrieved evidence.

Where feasible, implement:

- Retrieval Recall@k.
- Mean Reciprocal Rank.
- CLIP-based text-image similarity.
- Comparison of processing latency.
- User ratings and evaluation summaries.

Clearly document the limitations of each metric.

CLIP similarity does not establish historical accuracy or factual correctness.

Do not fabricate results or claim that RAG outperforms direct generation before measurements are collected.

Create a comparison dashboard that uses actual evaluation records.

Allow evaluators to inspect paired images and score them using a consistent rubric.

Provide a reproducible experiment procedure and a small configurable benchmark dataset.

---

# 17. SAMPLE KNOWLEDGE BASE

Include an optional sample dataset for an educational domain such as historical Indian architecture or ancient universities.

Use sources that are reliable and legally permitted to distribute.

Provide a small number of example prompts, but do not hardcode their results.

The application must also work with user-uploaded knowledge bases on different topics.

Clearly label demonstration content.

Never fabricate citations, document contents, or historical details.

If a sample source is unavailable, explain the setup process rather than inventing its content.

---

# 18. COMPLETE TESTING

Create automated tests for all major features.

## Backend tests

Test:

- User registration.
- Authentication.
- Invalid credentials.
- Session behavior.
- Access control.
- Cross-user data isolation.
- Knowledge-base CRUD.
- Document upload validation.
- Text extraction.
- Chunking.
- Embedding generation.
- Vector storage.
- Semantic retrieval.
- Empty retrieval.
- Source tracking.
- Prompt-enhancement validation.
- Transcription errors.
- Image-provider errors.
- Generation state transitions.
- Image persistence.
- Favorites.
- Pagination.
- Deletion and cleanup.
- Rate limiting where practical.
- Health checks.

Use mocks at provider boundaries for deterministic unit tests. Also provide a separate integration-test configuration for real configured providers.

## Frontend tests

Test:

- Navigation.
- Authentication forms.
- Protected routes.
- Prompt editing.
- Voice-recording states.
- Knowledge-base selection.
- Upload progress.
- Retrieval results.
- Enhanced-prompt editing.
- Generation progress.
- Failure states.
- Gallery search and filters.
- Download interactions.
- Responsive layouts where practical.

## End-to-end test

Verify the following journey:

1. A user signs in.
2. The user creates a knowledge base.
3. The user uploads a document.
4. The document is processed and indexed.
5. The user submits a prompt.
6. The system retrieves actual relevant chunks.
7. The system displays source metadata.
8. The LLM produces a validated enhanced prompt.
9. The configured image provider generates an image, or an explicitly unavailable provider is handled correctly.
10. The image and metadata are saved.
11. The generated result appears in the gallery.
12. The user can revisit the generation.

Execute the available tests and fix failures.

Never report a test as passed unless it has actually been executed.

---

# 19. DOCKER AND LOCAL DEVELOPMENT

Create a reproducible development environment.

Include:

- Frontend Dockerfile.
- Backend Dockerfile.
- Docker Compose configuration.
- PostgreSQL with pgvector.
- Redis when required.
- Background worker.
- Persistent volumes.
- Health checks.
- Database migrations.
- Environment configuration.
- Optional object storage service when useful.

Include:

- .env.example
- .gitignore
- README.md
- Backend dependency file.
- Frontend package configuration.
- Database migration scripts.
- Sample-data command.
- Test commands.
- Model setup instructions.
- Provider setup instructions.

Provide verified startup instructions for:

1. Configuring environment variables.
2. Starting infrastructure.
3. Applying migrations.
4. Starting the backend.
5. Starting the frontend.
6. Running tests.
7. Uploading a document.
8. Generating an image.

Adapt the actual commands to the implementation.

Do not use a hardcoded production administrator password.

---

# 20. DEPLOYMENT

Prepare the application for deployment.

Possible deployment architecture:

- Frontend: Vercel or another suitable frontend host.
- Backend: a compatible Python host or cloud VM.
- Database: managed PostgreSQL with pgvector.
- Background worker: separate worker service if required.
- Redis: compatible managed or self-hosted instance.
- Image storage: S3-compatible storage or Cloudinary.
- Local diffusion model: GPU-capable host when necessary.

Document environment variables, CORS, secrets, database migrations, HTTPS, storage access, worker configuration, and health checks.

Clearly explain that frontend serverless hosting is not equivalent to GPU inference hosting.

Do not claim that a deployment is live unless it has actually been deployed and verified.

---

# 21. REQUIRED DOCUMENTATION

Create comprehensive documentation:

README.md
docs/architecture.md
docs/database-schema.md
docs/api.md
docs/rag-pipeline.md
docs/model-configuration.md
docs/evaluation.md
docs/deployment.md
docs/security.md
docs/PROJECT_STATUS.md

Include Mermaid diagrams for:

- Overall architecture.
- Document-ingestion pipeline.
- RAG retrieval and prompt-enhancement pipeline.
- Voice transcription pipeline.
- Image-generation sequence.
- Database relationships.
- Generation-job state machine.

Documentation must match the actual code.

Explain which components are pretrained, which components are implemented in this project, and which components require external credentials or hardware.

Do not claim that a new diffusion model has been trained.

---

# 22. DEVELOPMENT EXECUTION STRATEGY

You must implement the entire project, not merely suggest how it could be built.

Use the following phases internally while continuing toward the final complete application.

PHASE 1 — Inspect the workspace and establish the architecture.

PHASE 2 — Initialize the frontend, backend, database, migrations, environment configuration, and authentication.

PHASE 3 — Implement knowledge-base management, document extraction, chunking, embeddings, pgvector storage, semantic retrieval, and source tracking.

PHASE 4 — Implement the prompt-enhancement service and direct-versus-RAG generation modes.

PHASE 5 — Implement Whisper transcription and image-generation provider adapters.

PHASE 6 — Implement background jobs, image storage, generation history, gallery, and user settings.

PHASE 7 — Complete all frontend pages and connect every feature to the backend.

PHASE 8 — Implement evaluation, security controls, automated tests, and error handling.

PHASE 9 — Complete Docker, deployment configuration, documentation, and final integration verification.

After every major implementation stage:

- Run relevant tests.
- Inspect logs.
- Fix errors.
- Update database migrations.
- Verify frontend-backend integration.
- Update docs/PROJECT_STATUS.md.
- Record remaining limitations.

Do not abandon the implementation after planning.

If the coding environment has limited execution time or context, prioritize completing a functional end-to-end vertical slice, then continue with the remaining modules while preserving the project state.

Never delete working code simply to replace it with a different architecture without a clear technical reason.

---

# 23. CODING STANDARDS

- Use TypeScript in the frontend.
- Use Python type hints.
- Use Pydantic for API validation.
- Use reusable UI components.
- Keep business logic in services.
- Keep database operations in appropriate repositories or data-access layers.
- Use database migrations.
- Avoid giant components.
- Avoid giant route handlers.
- Avoid duplicated logic.
- Avoid unnecessary dependencies.
- Avoid hardcoded secrets.
- Avoid hardcoded dashboard statistics.
- Avoid simulated vector search.
- Avoid fake transcription.
- Avoid placeholder image-generation success responses.
- Avoid nonfunctional buttons.
- Avoid swallowed exceptions.
- Avoid silently ignoring failed tasks.
- Avoid exposing stack traces.
- Avoid unverified API assumptions.
- Add meaningful comments where needed.
- Use clear naming conventions.
- Keep providers replaceable.
- Keep the application testable.
- Preserve user data and ownership boundaries.

When a feature cannot work because credentials, GPU hardware, or an external service are unavailable, implement the integration correctly and display a clear setup or availability message.

---

# 24. STRICT DEFINITION OF DONE

The application is not complete merely because the frontend looks attractive.

The project is complete only when all feasible requirements below have been implemented and verified:

1. The application builds.
2. The frontend starts.
3. The backend starts.
4. Database migrations work.
5. Authentication works.
6. Protected routes work.
7. Users can create knowledge bases.
8. Users can upload documents.
9. Documents are extracted and chunked.
10. Real embeddings are generated.
11. Embeddings are persisted in pgvector.
12. Semantic retrieval returns real matching chunks.
13. Retrieved sources are displayed.
14. Prompt enhancement uses actual retrieved evidence.
15. Direct and RAG modes behave differently as specified.
16. Voice transcription works with the configured provider.
17. Image generation works with a configured provider.
18. Images are persisted.
19. Generation metadata is persisted.
20. Gallery and history show actual database records.
21. Failures are handled correctly.
22. Users cannot access one another's private data.
23. Automated tests execute.
24. Docker configuration works where supported.
25. Documentation matches the implementation.
26. The evaluation workflow produces results from actual experiments.

If any item remains incomplete, explicitly identify it and explain why.

Never mark a requirement complete merely because a corresponding file or button exists.

---

# 25. FINAL INSTRUCTION — START BUILDING NOW

Start by inspecting the current workspace, available runtimes, installed dependencies, database availability, and hardware capabilities.

Create the initial implementation plan and project-status document, then immediately begin implementing the application.

Make sensible technical decisions without repeatedly asking me for approval.

Implement the complete project in the current workspace. Execute commands where permitted, install dependencies where feasible, run migrations, run tests, inspect failures, fix bugs, and verify real application workflows.

Prioritize a working end-to-end application over superficial polish, while still delivering a professional interface.

Do not finish after writing the plan. Do not return only code snippets. Do not return only instructions. Do not pretend to have executed commands or tests that were not executed.

At the end, provide:

1. What was implemented.
2. The final project structure.
3. The exact commands to run the application.
4. The environment variables that must be configured.
5. The tests executed and their actual results.
6. Any remaining limitations.
7. How to demonstrate the complete RAG, voice, and image-generation workflow.
8. The location of the architecture and evaluation documentation.

**Now begin implementation and continue until the complete application is working to the greatest extent permitted by the available environment.**