import tempfile
from datetime import date,datetime,time,timedelta
from pathlib import Path
from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, Query, Request
from fastapi.responses import Response
from sqlalchemy import select, delete, func
from . import models as m, schemas as s, serialization as out, generation, providers, storage, cleanup
from .db import get_db
from .security import current_user, owned, audit
from .config import settings

router=APIRouter(prefix='/api/v1')

@router.post('/transcription')
async def transcribe(file:UploadFile=File(...),user=Depends(current_user)):
    ext=Path(file.filename or '').suffix.lower()
    if ext not in ('.wav','.mp3','.webm','.m4a','.ogg','.flac','.mp4','.mpeg','.mpga'): raise HTTPException(415,'Unsupported audio format.')
    if file.content_type and not file.content_type.startswith(('audio/','video/')) and file.content_type!='application/octet-stream': raise HTTPException(415,'Unsupported audio MIME type.')
    data=await file.read(min(settings.max_upload_mb,25)*1024*1024+1); await file.close()
    if not data: raise HTTPException(422,'Audio is empty.')
    if len(data)>min(settings.max_upload_mb,25)*1024*1024: raise HTTPException(413,'Audio exceeds size limit.')
    providers.validate_audio(data,ext)
    providers.check('transcription')
    filename=None
    try:
        with tempfile.NamedTemporaryFile(suffix=ext,delete=False) as temp: temp.write(data); filename=temp.name
        from starlette.concurrency import run_in_threadpool
        return await run_in_threadpool(providers.transcribe,filename)
    finally:
        if filename: Path(filename).unlink(missing_ok=True)

@router.post('/generations',status_code=202)
def create(data:s.Generate,user=Depends(current_user),db=Depends(get_db)):
    job=generation.create(db,user,data); audit(db,user,'generation.create',job.id);db.commit();return out.generation(db,job)

@router.get('/generations')
def history(page:int=Query(1,ge=1),page_size:int=Query(20,ge=1,le=100),status:str|None=None,search:str='',model:str|None=None,date_from:date|None=None,date_to:date|None=None,user=Depends(current_user),db=Depends(get_db)):
    query=select(m.Generation).where(m.Generation.owner_id==user.id)
    if status:query=query.where(m.Generation.status==status)
    if search:query=query.where(m.Generation.original_prompt.ilike('%'+search+'%'))
    if model:query=query.where(m.Generation.model_name==model)
    if date_from:query=query.where(m.Generation.created_at>=datetime.combine(date_from,time.min))
    if date_to:query=query.where(m.Generation.created_at<datetime.combine(date_to+timedelta(days=1),time.min))
    return out.page(db,query.order_by(m.Generation.created_at.desc()),page,page_size,lambda job:out.generation(db,job))

@router.get('/generations/{id}')
def get(id:str,user=Depends(current_user),db=Depends(get_db)):return out.generation(db,owned(db,m.Generation,id,user))

@router.get('/generations/{id}/sources')
def sources(id:str,user=Depends(current_user),db=Depends(get_db)):
    job=owned(db,m.Generation,id,user);return {'items':out.generation(db,job)['sources']}

@router.post('/generations/{id}/regenerate',status_code=202)
def regenerate(id:str,user=Depends(current_user),db=Depends(get_db)):
    original=owned(db,m.Generation,id,user)
    rag=original.configuration.get('_rag',original.generation_mode=='rag')
    preview_id=None
    if original.generation_mode=='manual' and rag:
        snapshots=original.configuration.get('_preview_sources')
        if snapshots is None:snapshots=[source.source_snapshot for source in db.scalars(select(m.Source).where(m.Source.generation_job_id==original.id).order_by(m.Source.rank))]
        preview=m.PromptPreview(owner_id=user.id,knowledge_base_id=original.knowledge_base_id,original_prompt=original.original_prompt,rag=True,enhanced_data={'enhanced_prompt':original.enhanced_prompt},sources_snapshot=snapshots,expires_at=m.now()+timedelta(hours=1))
        db.add(preview);db.flush();preview_id=preview.id
    data=s.Generate(prompt=original.original_prompt,knowledge_base_id=original.knowledge_base_id,rag=rag,enhance=original.configuration.get('_enhance',False),enhanced_prompt=original.enhanced_prompt if original.generation_mode=='manual' else None,preview_id=preview_id,provider=original.selected_provider,model=original.model_name,configuration={k:v for k,v in original.configuration.items() if not k.startswith('_')})
    job=generation.create(db,user,data);db.commit();return out.generation(db,job)

@router.delete('/generations/{id}',status_code=204)
def delete_generation(id:str,user=Depends(current_user),db=Depends(get_db)):
    job=owned(db,m.Generation,id,user)
    if job.status in generation.ACTIVE:raise HTTPException(409,'Wait for the job to finish before deleting it.')
    keys=list(db.scalars(select(m.Image.storage_key).where(m.Image.generation_job_id==id)));cleanup.queue(db,keys);db.delete(job);db.commit();cleanup.process(db)

@router.get('/images/{id}')
@router.get('/images/{id}/download')
def image(id:str,request:Request,user=Depends(current_user),db=Depends(get_db)):
    obj=owned(db,m.Image,id,user)
    try:data=storage.read(obj.storage_key)
    except FileNotFoundError:raise HTTPException(410,'Stored image is unavailable.')
    disposition='attachment' if request.url.path.endswith('/download') else 'inline'
    return Response(data,media_type=obj.mime_type,headers={'Content-Disposition':f'{disposition}; filename="knowledgecanvas-{id}.png"','Cache-Control':'private, no-store','X-Content-Type-Options':'nosniff'})

@router.post('/images/{id}/favorite')
def favorite(id:str,user=Depends(current_user),db=Depends(get_db)):
    obj=owned(db,m.Image,id,user)
    if not db.scalar(select(m.Favorite.id).where(m.Favorite.owner_id==user.id,m.Favorite.generated_image_id==id)):db.add(m.Favorite(owner_id=user.id,generated_image_id=id));db.commit()
    return out.image(db,obj)

@router.delete('/images/{id}/favorite',status_code=204)
def unfavorite(id:str,user=Depends(current_user),db=Depends(get_db)):
    owned(db,m.Image,id,user);db.execute(delete(m.Favorite).where(m.Favorite.owner_id==user.id,m.Favorite.generated_image_id==id));db.commit()

@router.get('/gallery')
def gallery(page:int=Query(1,ge=1),page_size:int=Query(20,ge=1,le=100),search:str='',favorite:bool=False,model:str|None=None,knowledge_base_id:str|None=None,date_from:date|None=None,date_to:date|None=None,user=Depends(current_user),db=Depends(get_db)):
    query=select(m.Image).join(m.Generation).where(m.Image.owner_id==user.id)
    if search:query=query.where(m.Generation.original_prompt.ilike('%'+search+'%'))
    if model:query=query.where(m.Generation.model_name==model)
    if knowledge_base_id:query=query.where(m.Generation.knowledge_base_id==knowledge_base_id)
    if favorite:query=query.join(m.Favorite).where(m.Favorite.owner_id==user.id)
    if date_from:query=query.where(m.Image.created_at>=datetime.combine(date_from,time.min))
    if date_to:query=query.where(m.Image.created_at<datetime.combine(date_to+timedelta(days=1),time.min))
    def serialize(image):
        job=db.get(m.Generation,image.generation_job_id)
        return {**out.image(db,image),'original_prompt':job.original_prompt,'enhanced_prompt':job.enhanced_prompt,'model_name':job.model_name}
    return out.page(db,query.order_by(m.Image.created_at.desc()),page,page_size,serialize)

@router.get('/dashboard')
def dashboard(user=Depends(current_user),db=Depends(get_db)):
    def count(model):return db.scalar(select(func.count()).select_from(model).where(model.owner_id==user.id))
    recent=list(db.scalars(select(m.Generation).where(m.Generation.owner_id==user.id).order_by(m.Generation.created_at.desc()).limit(5)))
    return {'total_images':count(m.Image),'total_generations':count(m.Generation),'total_knowledge_bases':count(m.KnowledgeBase),'processing_jobs':db.scalar(select(func.count()).select_from(m.Generation).where(m.Generation.owner_id==user.id,m.Generation.status.in_(generation.ACTIVE))), 'recent_generations':[out.generation(db,j) for j in recent],'recent_activity':[out.record(e) for e in db.scalars(select(m.AuditEvent).where(m.AuditEvent.actor_id==user.id).order_by(m.AuditEvent.created_at.desc()).limit(10))]}
