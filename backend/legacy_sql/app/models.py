import uuid
from datetime import datetime, timezone
from sqlalchemy import String, Text, ForeignKey, JSON, DateTime, Integer, Boolean, Float, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column
from pgvector.sqlalchemy import Vector
from .db import Base
from .config import settings

def now(): return datetime.now(timezone.utc).replace(tzinfo=None)
def uid(): return str(uuid.uuid4())

class Entity:
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=uid)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=now)

class User(Entity, Base):
    __tablename__ = 'users'
    name: Mapped[str] = mapped_column(String(100))
    email: Mapped[str] = mapped_column(String(254), unique=True, index=True)
    password_hash: Mapped[str] = mapped_column(Text)
    role: Mapped[str] = mapped_column(String(20), default='user')
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    preferences: Mapped[dict] = mapped_column(JSON, default=dict)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=now, onupdate=now)

class Session(Entity, Base):
    __tablename__ = 'sessions'
    owner_id: Mapped[str] = mapped_column(ForeignKey('users.id', ondelete='CASCADE'), index=True)
    token_hash: Mapped[str] = mapped_column(String(64), unique=True)
    expires_at: Mapped[datetime] = mapped_column(DateTime)

class KnowledgeBase(Entity, Base):
    __tablename__ = 'knowledge_bases'
    owner_id: Mapped[str] = mapped_column(ForeignKey('users.id', ondelete='CASCADE'), index=True)
    name: Mapped[str] = mapped_column(String(120))
    description: Mapped[str] = mapped_column(Text, default='')
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=now, onupdate=now)

class Document(Entity, Base):
    __tablename__ = 'documents'
    __table_args__ = (UniqueConstraint('knowledge_base_id', 'checksum'),)
    knowledge_base_id: Mapped[str] = mapped_column(ForeignKey('knowledge_bases.id', ondelete='CASCADE'), index=True)
    owner_id: Mapped[str] = mapped_column(ForeignKey('users.id', ondelete='CASCADE'), index=True)
    original_filename: Mapped[str] = mapped_column(String(255))
    storage_key: Mapped[str] = mapped_column(Text)
    content_type: Mapped[str] = mapped_column(String(100))
    file_size: Mapped[int] = mapped_column(Integer)
    checksum: Mapped[str] = mapped_column(String(64))
    processing_status: Mapped[str] = mapped_column(String(40), default='QUEUED', index=True)
    processing_error: Mapped[str | None] = mapped_column(Text)
    chunk_count: Mapped[int] = mapped_column(Integer, default=0)
    extracted_text: Mapped[str] = mapped_column(Text, default='')
    indexed_at: Mapped[datetime | None] = mapped_column(DateTime)
    started_at: Mapped[datetime | None] = mapped_column(DateTime)

class Chunk(Entity, Base):
    __tablename__ = 'document_chunks'
    document_id: Mapped[str] = mapped_column(ForeignKey('documents.id', ondelete='CASCADE'), index=True)
    knowledge_base_id: Mapped[str] = mapped_column(ForeignKey('knowledge_bases.id', ondelete='CASCADE'), index=True)
    owner_id: Mapped[str] = mapped_column(ForeignKey('users.id', ondelete='CASCADE'), index=True)
    chunk_index: Mapped[int] = mapped_column(Integer)
    text_content: Mapped[str] = mapped_column(Text)
    embedding: Mapped[list] = mapped_column(Vector(settings.embedding_dimension).with_variant(JSON(), 'sqlite'))
    embedding_model: Mapped[str] = mapped_column(Text)
    source_metadata: Mapped[dict] = mapped_column(JSON, default=dict)

class Generation(Entity, Base):
    __tablename__ = 'generation_jobs'
    owner_id: Mapped[str] = mapped_column(ForeignKey('users.id', ondelete='CASCADE'), index=True)
    knowledge_base_id: Mapped[str | None] = mapped_column(ForeignKey('knowledge_bases.id', ondelete='SET NULL'))
    status: Mapped[str] = mapped_column(String(40), default='QUEUED', index=True)
    original_prompt: Mapped[str] = mapped_column(Text)
    enhanced_prompt: Mapped[str | None] = mapped_column(Text)
    transcribed_text: Mapped[str | None] = mapped_column(Text)
    generation_mode: Mapped[str] = mapped_column(String(20))
    selected_provider: Mapped[str] = mapped_column(String(40))
    model_name: Mapped[str] = mapped_column(Text)
    configuration: Mapped[dict] = mapped_column(JSON, default=dict)
    error_message: Mapped[str | None] = mapped_column(Text)
    started_at: Mapped[datetime | None] = mapped_column(DateTime)
    completed_at: Mapped[datetime | None] = mapped_column(DateTime)
    timings: Mapped[dict] = mapped_column(JSON, default=dict)

class Image(Entity, Base):
    __tablename__ = 'generated_images'
    generation_job_id: Mapped[str] = mapped_column(ForeignKey('generation_jobs.id', ondelete='CASCADE'), index=True)
    owner_id: Mapped[str] = mapped_column(ForeignKey('users.id', ondelete='CASCADE'), index=True)
    storage_key: Mapped[str] = mapped_column(Text)
    mime_type: Mapped[str] = mapped_column(String(50), default='image/png')
    width: Mapped[int] = mapped_column(Integer)
    height: Mapped[int] = mapped_column(Integer)
    file_size: Mapped[int] = mapped_column(Integer)

class Source(Entity, Base):
    __tablename__ = 'retrieved_sources'
    generation_job_id: Mapped[str] = mapped_column(ForeignKey('generation_jobs.id', ondelete='CASCADE'), index=True)
    document_id: Mapped[str | None] = mapped_column(ForeignKey('documents.id', ondelete='SET NULL'))
    chunk_id: Mapped[str | None] = mapped_column(ForeignKey('document_chunks.id', ondelete='SET NULL'))
    similarity_score: Mapped[float] = mapped_column(Float)
    source_snapshot: Mapped[dict] = mapped_column(JSON)
    rank: Mapped[int] = mapped_column(Integer)

class Favorite(Entity, Base):
    __tablename__ = 'favorites'
    __table_args__ = (UniqueConstraint('owner_id', 'generated_image_id'),)
    owner_id: Mapped[str] = mapped_column(ForeignKey('users.id', ondelete='CASCADE'), index=True)
    generated_image_id: Mapped[str] = mapped_column(ForeignKey('generated_images.id', ondelete='CASCADE'))

class AuditEvent(Entity, Base):
    __tablename__ = 'audit_events'
    actor_id: Mapped[str | None] = mapped_column(ForeignKey('users.id', ondelete='SET NULL'))
    event_type: Mapped[str] = mapped_column(String(100))
    resource_id: Mapped[str | None] = mapped_column(String(36))

class Evaluation(Entity, Base):
    __tablename__ = 'evaluation_runs'
    owner_id: Mapped[str] = mapped_column(ForeignKey('users.id', ondelete='CASCADE'), index=True)
    prompt: Mapped[str] = mapped_column(Text)
    knowledge_base_id: Mapped[str | None] = mapped_column(ForeignKey('knowledge_bases.id', ondelete='SET NULL'))
    direct_job_id: Mapped[str | None] = mapped_column(ForeignKey('generation_jobs.id', ondelete='SET NULL'))
    rag_job_id: Mapped[str | None] = mapped_column(ForeignKey('generation_jobs.id', ondelete='SET NULL'))
    ratings: Mapped[dict] = mapped_column(JSON, default=dict)

class StorageDeletion(Entity, Base):
    __tablename__ = 'storage_deletions'
    storage_key: Mapped[str] = mapped_column(Text)
    attempts: Mapped[int] = mapped_column(Integer, default=0)
    error_message: Mapped[str | None] = mapped_column(Text)
    next_attempt_at: Mapped[datetime] = mapped_column(DateTime, default=now, index=True)

class PromptPreview(Entity, Base):
    __tablename__ = 'prompt_previews'
    owner_id: Mapped[str] = mapped_column(ForeignKey('users.id', ondelete='CASCADE'), index=True)
    knowledge_base_id: Mapped[str | None] = mapped_column(ForeignKey('knowledge_bases.id', ondelete='SET NULL'))
    original_prompt: Mapped[str] = mapped_column(Text)
    rag: Mapped[bool] = mapped_column(Boolean)
    enhanced_data: Mapped[dict] = mapped_column(JSON)
    sources_snapshot: Mapped[list] = mapped_column(JSON)
    expires_at: Mapped[datetime] = mapped_column(DateTime, index=True)
