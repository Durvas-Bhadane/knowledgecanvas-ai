import tempfile,re
from datetime import date,datetime,time,timedelta
from pathlib import Path
from fastapi import APIRouter,Depends,HTTPException,UploadFile,File,Query,Request
from fastapi.responses import Response
from pymongo.errors import DuplicateKeyError
from . import models as m,schemas as s,serialization as out,generation,providers,storage,cleanup
from .db import get_db,write_lock
from .security import current_user,owned,audit
from .config import settings

router=APIRouter(prefix='/api/v1')

def date_filter(query,date_from,date_to):
    bounds={}
    if date_from:bounds['$gte']=datetime.combine(date_from,time.min)
    if date_to:bounds['$lt']=datetime.combine(date_to+timedelta(days=1),time.min)
    if bounds:query['created_at']=bounds

@router.post('/transcription')
async def transcribe(file:UploadFile=File(...),user=Depends(current_user)):
    ext=Path(file.filename or '').suffix.lower()
    if ext not in ('.wav','.mp3','.webm','.m4a','.ogg','.flac','.mp4','.mpeg','.mpga'):raise HTTPException(415,'Unsupported audio format.')
    if file.content_type and not file.content_type.startswith(('audio/','video/')) and file.content_type!='application/octet-stream':raise HTTPException(415,'Unsupported audio MIME type.')
    data=await file.read(min(settings.max_upload_mb,25)*1024*1024+1);await file.close()
    if not data:raise HTTPException(422,'Audio is empty.')
    if len(data)>min(settings.max_upload_mb,25)*1024*1024:raise HTTPException(413,'Audio exceeds size limit.')
    providers.validate_audio(data,ext);providers.check('transcription');filename=None
    try:
        with tempfile.NamedTemporaryFile(suffix=ext,delete=False) as temp:temp.write(data);filename=temp.name
        from starlette.concurrency import run_in_threadpool
        return await run_in_threadpool(providers.transcribe,filename)
    finally:
        if filename:Path(filename).unlink(missing_ok=True)

@router.post('/generations',status_code=202)
def create(data:s.Generate,user=Depends(current_user),db=Depends(get_db)):
    job=generation.create(db,user,data);audit(db,user,'generation.create',job['id']);return out.generation(db,job)

@router.get('/generations')
def history(page:int=Query(1,ge=1),page_size:int=Query(20,ge=1,le=100),status:str|None=None,search:str='',model:str|None=None,date_from:date|None=None,date_to:date|None=None,user=Depends(current_user),db=Depends(get_db)):
    query={'owner_id':user['id']}
    if status:query['status']=status
    if search:query['original_prompt']={'$regex':re.escape(search),'$options':'i'}
    if model:query['model_name']=model
    date_filter(query,date_from,date_to)
    return out.page(db.generation_jobs,query,page,page_size,lambda job:out.generation(db,job))

@router.get('/generations/{id}')
def get(id:str,user=Depends(current_user),db=Depends(get_db)):return out.generation(db,owned(db,'generation_jobs',id,user))

@router.get('/generations/{id}/sources')
def sources(id:str,user=Depends(current_user),db=Depends(get_db)):
    job=owned(db,'generation_jobs',id,user);return {'items':out.generation(db,job)['sources']}

@router.post('/generations/{id}/regenerate',status_code=202)
def regenerate(id:str,user=Depends(current_user),db=Depends(get_db)):
    original=owned(db,'generation_jobs',id,user);rag=original['configuration'].get('_rag',original['generation_mode']=='rag');preview_id=None
    if original['generation_mode']=='manual' and rag:
        snapshots=original['configuration'].get('_preview_sources')
        if snapshots is None:snapshots=[source['source_snapshot'] for source in db.retrieved_sources.find({'generation_job_id':id}).sort('rank',1)]
        preview=m.entity(owner_id=user['id'],knowledge_base_id=original['knowledge_base_id'],original_prompt=original['original_prompt'],rag=True,enhanced_data={'enhanced_prompt':original['enhanced_prompt']},sources_snapshot=snapshots,expires_at=m.now()+timedelta(hours=1))
        db.prompt_previews.insert_one(preview);preview_id=preview['id']
    data=s.Generate(prompt=original['original_prompt'],knowledge_base_id=original['knowledge_base_id'],rag=rag,enhance=original['configuration'].get('_enhance',False),enhanced_prompt=original['enhanced_prompt'] if original['generation_mode']=='manual' else None,preview_id=preview_id,provider=original['selected_provider'],model=original['model_name'],configuration={k:v for k,v in original['configuration'].items() if not k.startswith('_')})
    return out.generation(db,generation.create(db,user,data))

@router.delete('/generations/{id}',status_code=204)
def delete_generation(id:str,user=Depends(current_user),db=Depends(get_db)):
    with write_lock:
        job=owned(db,'generation_jobs',id,user)
        if job['status'] in m.ACTIVE:raise HTTPException(409,'Wait for the job to finish before deleting it.')
        cleanup.request_delete(db,'generation_jobs',id)

@router.get('/images/{id}')
@router.get('/images/{id}/download')
def image(id:str,request:Request,user=Depends(current_user),db=Depends(get_db)):
    obj=owned(db,'generated_images',id,user)
    try:data=storage.read(obj['storage_key'])
    except FileNotFoundError:raise HTTPException(410,'Stored image is unavailable.')
    disposition='attachment' if request.url.path.endswith('/download') else 'inline'
    return Response(data,media_type=obj['mime_type'],headers={'Content-Disposition':f'{disposition}; filename="knowledgecanvas-{id}.png"','Cache-Control':'private, no-store','X-Content-Type-Options':'nosniff'})

@router.post('/images/{id}/favorite')
def favorite(id:str,user=Depends(current_user),db=Depends(get_db)):
    obj=owned(db,'generated_images',id,user)
    try:db.favorites.update_one({'owner_id':user['id'],'generated_image_id':id},{'$setOnInsert':m.entity(owner_id=user['id'],generated_image_id=id)},upsert=True)
    except DuplicateKeyError:pass
    return out.image(db,obj)

@router.delete('/images/{id}/favorite',status_code=204)
def unfavorite(id:str,user=Depends(current_user),db=Depends(get_db)):
    owned(db,'generated_images',id,user);db.favorites.delete_one({'owner_id':user['id'],'generated_image_id':id})

@router.get('/gallery')
def gallery(page:int=Query(1,ge=1),page_size:int=Query(20,ge=1,le=100),search:str='',favorite:bool=False,model:str|None=None,knowledge_base_id:str|None=None,date_from:date|None=None,date_to:date|None=None,user=Depends(current_user),db=Depends(get_db)):
    jobs={'owner_id':user['id'],'status':'COMPLETED','deleting':{'$ne':True}}
    if search:jobs['original_prompt']={'$regex':re.escape(search),'$options':'i'}
    if model:jobs['model_name']=model
    if knowledge_base_id:jobs['knowledge_base_id']=knowledge_base_id
    records={j['id']:j for j in db.generation_jobs.find(jobs)}
    query={'owner_id':user['id'],'generation_job_id':{'$in':list(records)}}
    if favorite:query['_id']={'$in':[f['generated_image_id'] for f in db.favorites.find({'owner_id':user['id']})]}
    date_filter(query,date_from,date_to)
    def serialize(image):
        job=records[image['generation_job_id']]
        return {**out.image(db,image),'original_prompt':job['original_prompt'],'enhanced_prompt':job['enhanced_prompt'],'model_name':job['model_name']}
    return out.page(db.generated_images,query,page,page_size,serialize)

@router.get('/dashboard')
def dashboard(user=Depends(current_user),db=Depends(get_db)):
    query={'owner_id':user['id'],'deleting':{'$ne':True}}
    return {'total_images':db.generated_images.count_documents(query),'total_generations':db.generation_jobs.count_documents(query),'total_knowledge_bases':db.knowledge_bases.count_documents(query),'processing_jobs':db.generation_jobs.count_documents({**query,'status':{'$in':m.ACTIVE}}),'recent_generations':[out.generation(db,j) for j in db.generation_jobs.find(query).sort('created_at',-1).limit(5)],'recent_activity':[out.record(e) for e in db.audit_events.find({'actor_id':user['id']}).sort('created_at',-1).limit(10)]}
