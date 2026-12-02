BEGIN;

CREATE TABLE alembic_version (
    version_num VARCHAR(32) NOT NULL, 
    CONSTRAINT alembic_version_pkc PRIMARY KEY (version_num)
);

-- Running upgrade  -> 0001

CREATE EXTENSION IF NOT EXISTS vector;

CREATE TABLE users (
    name VARCHAR(100) NOT NULL, 
    email VARCHAR(254) NOT NULL, 
    password_hash TEXT NOT NULL, 
    role VARCHAR(20) NOT NULL, 
    is_active BOOLEAN NOT NULL, 
    preferences JSON NOT NULL, 
    updated_at TIMESTAMP WITHOUT TIME ZONE NOT NULL, 
    id VARCHAR(36) NOT NULL, 
    created_at TIMESTAMP WITHOUT TIME ZONE NOT NULL, 
    PRIMARY KEY (id)
);

CREATE UNIQUE INDEX ix_users_email ON users (email);

CREATE TABLE sessions (
    owner_id VARCHAR(36) NOT NULL, 
    token_hash VARCHAR(64) NOT NULL, 
    expires_at TIMESTAMP WITHOUT TIME ZONE NOT NULL, 
    id VARCHAR(36) NOT NULL, 
    created_at TIMESTAMP WITHOUT TIME ZONE NOT NULL, 
    PRIMARY KEY (id), 
    FOREIGN KEY(owner_id) REFERENCES users (id) ON DELETE CASCADE, 
    UNIQUE (token_hash)
);

CREATE INDEX ix_sessions_owner_id ON sessions (owner_id);

CREATE TABLE knowledge_bases (
    owner_id VARCHAR(36) NOT NULL, 
    name VARCHAR(120) NOT NULL, 
    description TEXT NOT NULL, 
    updated_at TIMESTAMP WITHOUT TIME ZONE NOT NULL, 
    id VARCHAR(36) NOT NULL, 
    created_at TIMESTAMP WITHOUT TIME ZONE NOT NULL, 
    PRIMARY KEY (id), 
    FOREIGN KEY(owner_id) REFERENCES users (id) ON DELETE CASCADE
);

CREATE INDEX ix_knowledge_bases_owner_id ON knowledge_bases (owner_id);

CREATE TABLE audit_events (
    actor_id VARCHAR(36), 
    event_type VARCHAR(100) NOT NULL, 
    resource_id VARCHAR(36), 
    id VARCHAR(36) NOT NULL, 
    created_at TIMESTAMP WITHOUT TIME ZONE NOT NULL, 
    PRIMARY KEY (id), 
    FOREIGN KEY(actor_id) REFERENCES users (id) ON DELETE SET NULL
);

CREATE TABLE documents (
    knowledge_base_id VARCHAR(36) NOT NULL, 
    owner_id VARCHAR(36) NOT NULL, 
    original_filename VARCHAR(255) NOT NULL, 
    storage_key TEXT NOT NULL, 
    content_type VARCHAR(100) NOT NULL, 
    file_size INTEGER NOT NULL, 
    checksum VARCHAR(64) NOT NULL, 
    processing_status VARCHAR(40) NOT NULL, 
    processing_error TEXT, 
    chunk_count INTEGER NOT NULL, 
    extracted_text TEXT NOT NULL, 
    indexed_at TIMESTAMP WITHOUT TIME ZONE, 
    started_at TIMESTAMP WITHOUT TIME ZONE, 
    id VARCHAR(36) NOT NULL, 
    created_at TIMESTAMP WITHOUT TIME ZONE NOT NULL, 
    PRIMARY KEY (id), 
    UNIQUE (knowledge_base_id, checksum), 
    FOREIGN KEY(knowledge_base_id) REFERENCES knowledge_bases (id) ON DELETE CASCADE, 
    FOREIGN KEY(owner_id) REFERENCES users (id) ON DELETE CASCADE
);

CREATE INDEX ix_documents_processing_status ON documents (processing_status);

CREATE INDEX ix_documents_owner_id ON documents (owner_id);

CREATE INDEX ix_documents_knowledge_base_id ON documents (knowledge_base_id);

CREATE TABLE generation_jobs (
    owner_id VARCHAR(36) NOT NULL, 
    knowledge_base_id VARCHAR(36), 
    status VARCHAR(40) NOT NULL, 
    original_prompt TEXT NOT NULL, 
    enhanced_prompt TEXT, 
    transcribed_text TEXT, 
    generation_mode VARCHAR(20) NOT NULL, 
    selected_provider VARCHAR(40) NOT NULL, 
    model_name TEXT NOT NULL, 
    configuration JSON NOT NULL, 
    error_message TEXT, 
    started_at TIMESTAMP WITHOUT TIME ZONE, 
    completed_at TIMESTAMP WITHOUT TIME ZONE, 
    timings JSON NOT NULL, 
    id VARCHAR(36) NOT NULL, 
    created_at TIMESTAMP WITHOUT TIME ZONE NOT NULL, 
    PRIMARY KEY (id), 
    FOREIGN KEY(owner_id) REFERENCES users (id) ON DELETE CASCADE, 
    FOREIGN KEY(knowledge_base_id) REFERENCES knowledge_bases (id) ON DELETE SET NULL
);

CREATE INDEX ix_generation_jobs_status ON generation_jobs (status);

CREATE INDEX ix_generation_jobs_owner_id ON generation_jobs (owner_id);

CREATE TABLE document_chunks (
    document_id VARCHAR(36) NOT NULL, 
    knowledge_base_id VARCHAR(36) NOT NULL, 
    owner_id VARCHAR(36) NOT NULL, 
    chunk_index INTEGER NOT NULL, 
    text_content TEXT NOT NULL, 
    embedding VECTOR(384) NOT NULL, 
    embedding_model TEXT NOT NULL, 
    source_metadata JSON NOT NULL, 
    id VARCHAR(36) NOT NULL, 
    created_at TIMESTAMP WITHOUT TIME ZONE NOT NULL, 
    PRIMARY KEY (id), 
    FOREIGN KEY(document_id) REFERENCES documents (id) ON DELETE CASCADE, 
    FOREIGN KEY(knowledge_base_id) REFERENCES knowledge_bases (id) ON DELETE CASCADE, 
    FOREIGN KEY(owner_id) REFERENCES users (id) ON DELETE CASCADE
);

CREATE INDEX ix_document_chunks_owner_id ON document_chunks (owner_id);

CREATE INDEX ix_document_chunks_document_id ON document_chunks (document_id);

CREATE INDEX ix_document_chunks_knowledge_base_id ON document_chunks (knowledge_base_id);

CREATE TABLE generated_images (
    generation_job_id VARCHAR(36) NOT NULL, 
    owner_id VARCHAR(36) NOT NULL, 
    storage_key TEXT NOT NULL, 
    mime_type VARCHAR(50) NOT NULL, 
    width INTEGER NOT NULL, 
    height INTEGER NOT NULL, 
    file_size INTEGER NOT NULL, 
    id VARCHAR(36) NOT NULL, 
    created_at TIMESTAMP WITHOUT TIME ZONE NOT NULL, 
    PRIMARY KEY (id), 
    FOREIGN KEY(generation_job_id) REFERENCES generation_jobs (id) ON DELETE CASCADE, 
    FOREIGN KEY(owner_id) REFERENCES users (id) ON DELETE CASCADE
);

CREATE INDEX ix_generated_images_owner_id ON generated_images (owner_id);

CREATE INDEX ix_generated_images_generation_job_id ON generated_images (generation_job_id);

CREATE TABLE evaluation_runs (
    owner_id VARCHAR(36) NOT NULL, 
    prompt TEXT NOT NULL, 
    knowledge_base_id VARCHAR(36), 
    direct_job_id VARCHAR(36), 
    rag_job_id VARCHAR(36), 
    ratings JSON NOT NULL, 
    id VARCHAR(36) NOT NULL, 
    created_at TIMESTAMP WITHOUT TIME ZONE NOT NULL, 
    PRIMARY KEY (id), 
    FOREIGN KEY(owner_id) REFERENCES users (id) ON DELETE CASCADE, 
    FOREIGN KEY(knowledge_base_id) REFERENCES knowledge_bases (id) ON DELETE SET NULL, 
    FOREIGN KEY(direct_job_id) REFERENCES generation_jobs (id) ON DELETE SET NULL, 
    FOREIGN KEY(rag_job_id) REFERENCES generation_jobs (id) ON DELETE SET NULL
);

CREATE INDEX ix_evaluation_runs_owner_id ON evaluation_runs (owner_id);

CREATE TABLE retrieved_sources (
    generation_job_id VARCHAR(36) NOT NULL, 
    document_id VARCHAR(36), 
    chunk_id VARCHAR(36), 
    similarity_score FLOAT NOT NULL, 
    source_snapshot JSON NOT NULL, 
    rank INTEGER NOT NULL, 
    id VARCHAR(36) NOT NULL, 
    created_at TIMESTAMP WITHOUT TIME ZONE NOT NULL, 
    PRIMARY KEY (id), 
    FOREIGN KEY(generation_job_id) REFERENCES generation_jobs (id) ON DELETE CASCADE, 
    FOREIGN KEY(document_id) REFERENCES documents (id) ON DELETE SET NULL, 
    FOREIGN KEY(chunk_id) REFERENCES document_chunks (id) ON DELETE SET NULL
);

CREATE INDEX ix_retrieved_sources_generation_job_id ON retrieved_sources (generation_job_id);

CREATE TABLE favorites (
    owner_id VARCHAR(36) NOT NULL, 
    generated_image_id VARCHAR(36) NOT NULL, 
    id VARCHAR(36) NOT NULL, 
    created_at TIMESTAMP WITHOUT TIME ZONE NOT NULL, 
    PRIMARY KEY (id), 
    UNIQUE (owner_id, generated_image_id), 
    FOREIGN KEY(owner_id) REFERENCES users (id) ON DELETE CASCADE, 
    FOREIGN KEY(generated_image_id) REFERENCES generated_images (id) ON DELETE CASCADE
);

CREATE INDEX ix_favorites_owner_id ON favorites (owner_id);

CREATE INDEX ix_chunks_embedding_hnsw ON document_chunks USING hnsw (embedding vector_cosine_ops);

INSERT INTO alembic_version (version_num) VALUES ('0001') RETURNING alembic_version.version_num;

-- Running upgrade 0001 -> 0002

CREATE TABLE storage_deletions (
    id VARCHAR(36) NOT NULL, 
    created_at TIMESTAMP WITHOUT TIME ZONE NOT NULL, 
    storage_key TEXT NOT NULL, 
    attempts INTEGER NOT NULL, 
    error_message TEXT, 
    next_attempt_at TIMESTAMP WITHOUT TIME ZONE NOT NULL, 
    PRIMARY KEY (id)
);

CREATE INDEX ix_storage_deletions_next_attempt_at ON storage_deletions (next_attempt_at);

UPDATE alembic_version SET version_num='0002' WHERE alembic_version.version_num = '0001';

-- Running upgrade 0002 -> 0003

CREATE TABLE prompt_previews (
    id VARCHAR(36) NOT NULL, 
    created_at TIMESTAMP WITHOUT TIME ZONE NOT NULL, 
    owner_id VARCHAR(36) NOT NULL, 
    knowledge_base_id VARCHAR(36), 
    original_prompt TEXT NOT NULL, 
    rag BOOLEAN NOT NULL, 
    enhanced_data JSON NOT NULL, 
    sources_snapshot JSON NOT NULL, 
    expires_at TIMESTAMP WITHOUT TIME ZONE NOT NULL, 
    PRIMARY KEY (id), 
    FOREIGN KEY(owner_id) REFERENCES users (id) ON DELETE CASCADE, 
    FOREIGN KEY(knowledge_base_id) REFERENCES knowledge_bases (id) ON DELETE SET NULL
);

CREATE INDEX ix_prompt_previews_owner_id ON prompt_previews (owner_id);

CREATE INDEX ix_prompt_previews_expires_at ON prompt_previews (expires_at);

UPDATE alembic_version SET version_num='0003' WHERE alembic_version.version_num = '0002';

COMMIT;

