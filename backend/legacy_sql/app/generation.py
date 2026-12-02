import time
from sqlalchemy import select, func
from fastapi import HTTPException
from . import models as m, providers, ingestion, storage, cleanup
from .config import settings
from .security import owned

ACTIVE = ('QUEUED', 'VALIDATING', 'RETRIEVING_CONTEXT', 'ENHANCING_PROMPT', 'GENERATING_IMAGE', 'STORING_RESULT')

def create(db, user, data):
    # Serialize the quota check for this account on PostgreSQL.
    db.scalar(select(m.User).where(m.User.id==user.id).with_for_update())
    if data.rag and not data.knowledge_base_id: raise HTTPException(422, 'RAG requires a knowledge base.')
    if data.knowledge_base_id: owned(db, m.KnowledgeBase, data.knowledge_base_id, user)
    preview=None
    if data.preview_id:
        preview=owned(db,m.PromptPreview,data.preview_id,user)
        if preview.expires_at<=m.now():raise HTTPException(409,'Prompt preview expired. Enhance the prompt again.')
        if preview.original_prompt!=data.prompt or preview.knowledge_base_id!=data.knowledge_base_id or preview.rag!=data.rag:
            raise HTTPException(409,'Prompt, knowledge base or RAG mode changed after preview. Enhance the prompt again.')
    if data.rag and data.enhanced_prompt and not preview:
        raise HTTPException(422,'A reviewed RAG prompt requires a matching preview_id. Enhance the prompt first.')
    if db.scalar(select(func.count()).select_from(m.Generation).where(m.Generation.owner_id == user.id, m.Generation.status.in_(ACTIVE))) >= 4: raise HTTPException(429, 'At most four active generation jobs are allowed.')
    provider = data.provider or settings.image_provider
    model = data.model or settings.image_model
    if provider != settings.image_provider or model != settings.image_model: raise HTTPException(422, 'Choose the configured image provider and model.')
    providers.check('image', provider)
    providers.validate_configuration(provider, data.configuration)
    if (data.enhance or data.rag) and not data.enhanced_prompt and not preview: providers.check('llm')
    if data.rag and not preview and db.bind.dialect.name != 'postgresql': raise providers.Unavailable('RAG generation requires PostgreSQL with pgvector.')
    internal={'_enhance':data.enhance,'_rag':data.rag}
    if preview:internal.update(_preview_sources=preview.sources_snapshot,_preview_id=preview.id,_source_origin='reviewed_preview')
    enhanced=data.enhanced_prompt or (preview.enhanced_data['enhanced_prompt'] if preview else None)
    job = m.Generation(owner_id=user.id, knowledge_base_id=data.knowledge_base_id, original_prompt=data.prompt, enhanced_prompt=enhanced, transcribed_text=data.transcribed_text, generation_mode='manual' if enhanced else ('rag' if data.rag else 'direct'), selected_provider=provider, model_name=model, configuration={**data.configuration, **internal})
    db.add(job); db.flush()
    return job

def process(db, job):
    begin = time.monotonic(); timings = {}; keys = []
    def stage(name):
        job.status = name; db.commit()
    try:
        sources = []
        if job.configuration.get('_rag',job.generation_mode=='rag'):
            stage('RETRIEVING_CONTEXT'); start = time.monotonic()
            sources = job.configuration['_preview_sources'] if '_preview_sources' in job.configuration else ingestion.retrieve(db, job.owner_id, job.knowledge_base_id, job.original_prompt)
            if not sources: raise providers.Unavailable('No relevant indexed evidence found. Add or reindex documents, or use direct generation.')
            for source in sources:
                document=db.get(m.Document,source['document_id'])
                chunk=db.get(m.Chunk,source['chunk_id'])
                db.add(m.Source(generation_job_id=job.id, document_id=document.id if document and document.owner_id==job.owner_id else None, chunk_id=chunk.id if chunk and chunk.owner_id==job.owner_id else None, similarity_score=source['similarity_score'], source_snapshot=source, rank=source['rank']))
            timings['retrieval_seconds'] = time.monotonic() - start
        prompt = job.enhanced_prompt or job.original_prompt
        if (job.configuration.get('_enhance') or job.generation_mode == 'rag') and not job.enhanced_prompt:
            stage('ENHANCING_PROMPT'); start = time.monotonic()
            prompt = providers.enhance(job.original_prompt, sources)
            job.enhanced_prompt = prompt
            timings['enhancement_seconds'] = time.monotonic() - start
        stage('GENERATING_IMAGE'); start = time.monotonic()
        results = providers.generate(prompt, job.selected_provider, job.model_name, {k:v for k,v in job.configuration.items() if not k.startswith('_')})
        timings['image_generation_seconds'] = time.monotonic() - start
        if not results: raise providers.Unavailable('Image provider returned no image data.')
        stage('STORING_RESULT')
        for raw in results:
            data, width, height = providers.validate_image(raw)
            key = storage.save(data, '.png'); keys.append(key)
            db.add(m.Image(owner_id=job.owner_id, generation_job_id=job.id, storage_key=key, width=width, height=height, file_size=len(data)))
        job.status = 'COMPLETED'; job.completed_at = m.now()
        timings['total_seconds'] = time.monotonic() - begin; job.timings = timings
        db.commit()
    except Exception as exc:
        db.rollback()
        cleanup.queue(db,keys)
        job.status = 'FAILED'; job.completed_at = m.now()
        job.error_message = str(exc) if isinstance(exc, (providers.Unavailable, ValueError)) else 'Provider or storage operation failed. Check configuration and operator logs; the request will not be automatically retried.'
        job.timings = {**timings, 'total_seconds': time.monotonic() - begin}
        db.commit()
        cleanup.process(db)
