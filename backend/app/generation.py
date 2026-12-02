import time
from fastapi import HTTPException
from . import models as m,providers,ingestion,storage,cleanup
from .config import settings
from .security import owned,live_user
from .db import write_lock

ACTIVE=m.ACTIVE

def prepare(db,user,data,extra_active=0):
    live_user(db,user)
    if data.rag and not data.knowledge_base_id:raise HTTPException(422,'RAG requires a knowledge base.')
    if data.knowledge_base_id:owned(db,'knowledge_bases',data.knowledge_base_id,user)
    preview=None
    if data.preview_id:
        preview=owned(db,'prompt_previews',data.preview_id,user)
        if preview['expires_at']<=m.now():raise HTTPException(409,'Prompt preview expired. Enhance the prompt again.')
        if preview['original_prompt']!=data.prompt or preview['knowledge_base_id']!=data.knowledge_base_id or preview['rag']!=data.rag:raise HTTPException(409,'Prompt, knowledge base or RAG mode changed after preview. Enhance the prompt again.')
    if data.rag and data.enhanced_prompt and not preview:raise HTTPException(422,'A reviewed RAG prompt requires a matching preview_id. Enhance the prompt first.')
    if db.generation_jobs.count_documents({'owner_id':user['id'],'status':{'$in':ACTIVE}})+extra_active>=4:raise HTTPException(429,'At most four active generation jobs are allowed.')
    provider=data.provider or settings.image_provider;model=data.model or settings.image_model
    if provider!=settings.image_provider or model!=settings.image_model:raise HTTPException(422,'Choose the configured image provider and model.')
    providers.check('image',provider);providers.validate_configuration(provider,data.configuration)
    if (data.enhance or data.rag) and not data.enhanced_prompt and not preview:providers.check('llm')
    internal={'_enhance':data.enhance,'_rag':data.rag}
    if preview:internal.update(_preview_sources=preview['sources_snapshot'],_preview_id=preview['id'],_source_origin='reviewed_preview')
    enhanced=data.enhanced_prompt or (preview['enhanced_data']['enhanced_prompt'] if preview else None)
    return m.entity(owner_id=user['id'],knowledge_base_id=data.knowledge_base_id,original_prompt=data.prompt,enhanced_prompt=enhanced,transcribed_text=data.transcribed_text,generation_mode='manual' if enhanced else ('rag' if data.rag else 'direct'),selected_provider=provider,model_name=model,configuration={**data.configuration,**internal},status='QUEUED',error_message=None,started_at=None,completed_at=None,timings={})

def create(db,user,data):
    with write_lock:
        job=prepare(db,user,data);db.generation_jobs.insert_one(job)
    return job

def process(db,job):
    begin=time.monotonic();timings={};keys=[];image_ids=[];current_stage='VALIDATING'
    predicate={'_id':job['id'],'lease_token':job['lease_token'],'status':{'$in':ACTIVE}}
    def stage(name):
        nonlocal current_stage
        current_stage=name
        result=db.generation_jobs.update_one(predicate,{'$set':{'status':name}})
        if not result.matched_count:raise providers.Unavailable('Generation lease expired or job no longer active.')
    try:
        sources=[]
        if job['configuration'].get('_rag',job['generation_mode']=='rag'):
            stage('RETRIEVING_CONTEXT');start=time.monotonic()
            sources=job['configuration']['_preview_sources'] if '_preview_sources' in job['configuration'] else ingestion.retrieve(db,job['owner_id'],job['knowledge_base_id'],job['original_prompt'])
            if not sources:raise providers.Unavailable('No relevant indexed evidence found. Add documents or use direct generation.')
            for source in sources:
                document=db.documents.find_one({'_id':source['document_id'],'owner_id':job['owner_id']})
                chunk=db.document_chunks.find_one({'_id':source['chunk_id'],'owner_id':job['owner_id']})
                db.retrieved_sources.insert_one(m.entity(generation_job_id=job['id'],document_id=document['id'] if document else None,chunk_id=chunk['id'] if chunk else None,similarity_score=source['similarity_score'],source_snapshot=source,rank=source['rank']))
            timings['retrieval_seconds']=time.monotonic()-start
        prompt=job['enhanced_prompt'] or job['original_prompt']
        if (job['configuration'].get('_enhance') or job['generation_mode']=='rag') and not job['enhanced_prompt']:
            stage('ENHANCING_PROMPT');start=time.monotonic();prompt=providers.enhance(job['original_prompt'],sources)
            db.generation_jobs.update_one(predicate,{'$set':{'enhanced_prompt':prompt}});timings['enhancement_seconds']=time.monotonic()-start
        stage('GENERATING_IMAGE');start=time.monotonic()
        results=providers.generate(prompt,job['selected_provider'],job['model_name'],{k:v for k,v in job['configuration'].items() if not k.startswith('_')})
        timings['image_generation_seconds']=time.monotonic()-start
        if not results:raise providers.Unavailable('Image provider returned no image data.')
        stage('STORING_RESULT')
        for raw in results:
            data,width,height=providers.validate_image(raw);key=storage.save(data,'.png');keys.append(key)
            image=m.entity(owner_id=job['owner_id'],generation_job_id=job['id'],storage_key=key,mime_type='image/png',width=width,height=height,file_size=len(data))
            db.generated_images.insert_one(image);image_ids.append(image['id'])
        timings['total_seconds']=time.monotonic()-begin
        result=db.generation_jobs.update_one(predicate,{'$set':{'status':'COMPLETED','completed_at':m.now(),'timings':timings}})
        if not result.matched_count:raise providers.Unavailable('Generation lease expired before final save.')
    except Exception as exc:
        # Persist terminal error before attempting cleanup; never retry paid inference.
        if isinstance(exc, (providers.Unavailable, ValueError)):
            error = str(exc)
        else:
            msg = getattr(exc, 'message', None) or str(exc)
            error = f'{msg}' if msg else 'Provider or storage operation failed. Check configuration; this request will not be automatically retried.'
        label={'VALIDATING':'Validation','RETRIEVING_CONTEXT':'Knowledge retrieval','ENHANCING_PROMPT':'Prompt enhancement','GENERATING_IMAGE':'Image generation','STORING_RESULT':'Result storage'}[current_stage]
        error=f'{label} failed: {error}'
        db.generation_jobs.update_one({'_id':job['id'],'lease_token':job['lease_token']},{'$set':{'status':'FAILED','failed_stage':current_stage,'completed_at':m.now(),'error_message':error,'timings':{**timings,'total_seconds':time.monotonic()-begin}}})
        cleanup.queue(db,keys);db.generated_images.delete_many({'_id':{'$in':image_ids}});cleanup.process(db)
