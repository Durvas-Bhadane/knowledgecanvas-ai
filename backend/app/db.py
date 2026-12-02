"""Real local MongoDB persistence; no SQL compatibility layer or in-memory fallback."""
import threading
from pymongo import MongoClient, ASCENDING
from .config import settings

client=MongoClient(settings.mongodb_uri,serverSelectionTimeoutMS=5000,connectTimeoutMS=5000,tz_aware=False)
write_lock=threading.RLock()

def database():return client[settings.mongodb_database]

def get_db():yield database()

def initialize(db=None):
    db=database() if db is None else db
    db.command('ping')
    db.users.create_index('email',unique=True,name='email_unique')
    db.sessions.create_index('token_hash',unique=True,name='token_hash_unique')
    db.sessions.create_index('expires_at',expireAfterSeconds=0,name='sessions_ttl')
    db.prompt_previews.create_index('expires_at',expireAfterSeconds=0,name='previews_ttl')
    for name in ('knowledge_bases','documents','document_chunks','generation_jobs','generated_images','evaluation_runs','prompt_previews','sessions'):
        db[name].create_index([('owner_id',ASCENDING),('created_at',-1)],name='owner_created')
    db.documents.create_index([('knowledge_base_id',1),('checksum',1)],unique=True,name='document_checksum_unique')
    db.documents.create_index([('processing_status',1),('created_at',1)],name='document_queue')
    db.document_chunks.create_index([('owner_id',1),('knowledge_base_id',1),('embedding_model',1)],name='semantic_candidates')
    db.document_chunks.create_index([('document_id',1),('index_version',1),('chunk_index',1)],unique=True,name='chunk_version_unique')
    db.generation_jobs.create_index([('status',1),('created_at',1)],name='generation_queue')
    db.generated_images.create_index('generation_job_id',name='image_job')
    db.retrieved_sources.create_index([('generation_job_id',1),('rank',1)],name='job_sources')
    db.favorites.create_index([('owner_id',1),('generated_image_id',1)],unique=True,name='favorite_unique')
    db.storage_deletions.create_index('next_attempt_at',name='cleanup_queue')
    db.deletion_tasks.create_index([('resource_type',1),('resource_id',1)],unique=True,name='delete_resource_unique')
    db.audit_events.create_index([('actor_id',1),('created_at',-1)],name='audit_actor_created')
    db.schema_versions.update_one({'_id':'mongodb_v1'},{'$setOnInsert':{'version':1,'database':'MongoDB','retrieval_strategy':'exact_cosine'}},upsert=True)
    return db
