import hashlib
from datetime import timedelta
from pathlib import Path
from fastapi import APIRouter,Depends,HTTPException,UploadFile,File,Query
from pymongo import ReturnDocument
from pymongo.errors import DuplicateKeyError
from . import models as m,schemas as s,serialization as out,ingestion,providers,storage,cleanup
from .db import get_db,write_lock
from .security import current_user,owned,audit,live_user
from .config import settings

router=APIRouter(prefix='/api/v1')

@router.get('/knowledge-bases')
def list_kb(page:int=Query(1,ge=1),page_size:int=Query(20,ge=1,le=100),user=Depends(current_user),db=Depends(get_db)):
    return out.page(db.knowledge_bases,{'owner_id':user['id']},page,page_size)

@router.post('/knowledge-bases',status_code=201)
def create_kb(data:s.KB,user=Depends(current_user),db=Depends(get_db)):
    with write_lock:
        live_user(db,user);kb=m.entity(owner_id=user['id'],**data.model_dump(),updated_at=m.now());db.knowledge_bases.insert_one(kb)
    audit(db,user,'knowledge_base.create',kb['id']);return out.record(kb)

@router.get('/knowledge-bases/{id}')
def get_kb(id:str,user=Depends(current_user),db=Depends(get_db)):return out.record(owned(db,'knowledge_bases',id,user))

@router.patch('/knowledge-bases/{id}')
def patch_kb(id:str,data:s.KBUpdate,user=Depends(current_user),db=Depends(get_db)):
    kb=owned(db,'knowledge_bases',id,user);update={**data.model_dump(exclude_none=True),'updated_at':m.now()};db.knowledge_bases.update_one({'_id':id},{'$set':update});return out.record({**kb,**update})

@router.delete('/knowledge-bases/{id}',status_code=204)
def delete_kb(id:str,user=Depends(current_user),db=Depends(get_db)):
    with write_lock:
        owned(db,'knowledge_bases',id,user)
        if db.documents.find_one({'knowledge_base_id':id,'processing_status':{'$in':['QUEUED','PROCESSING']}}) or db.generation_jobs.find_one({'knowledge_base_id':id,'status':{'$in':m.ACTIVE}}):raise HTTPException(409,'Wait for active jobs to finish before deleting this knowledge base.')
        audit(db,user,'knowledge_base.delete',id);cleanup.request_delete(db,'knowledge_bases',id)

@router.get('/knowledge-bases/{id}/documents')
def documents(id:str,page:int=Query(1,ge=1),page_size:int=Query(20,ge=1,le=100),user=Depends(current_user),db=Depends(get_db)):
    owned(db,'knowledge_bases',id,user);return out.page(db.documents,{'knowledge_base_id':id,'owner_id':user['id']},page,page_size,lambda d:out.record(d,('extracted_text',)))

@router.post('/knowledge-bases/{id}/documents',status_code=202)
async def upload(id:str,file:UploadFile=File(...),user=Depends(current_user),db=Depends(get_db)):
    owned(db,'knowledge_bases',id,user)
    filename=(file.filename or '').replace('\\','/').split('/')[-1]
    if not filename or len(filename)>255:raise HTTPException(422,'Invalid filename.')
    ext=Path(filename).suffix.lower()
    expected={'.txt':{'text/plain'},'.md':{'text/plain','text/markdown'},'.pdf':{'application/pdf'},'.docx':{'application/vnd.openxmlformats-officedocument.wordprocessingml.document'}}
    if ext not in expected or file.content_type not in expected[ext]|{'application/octet-stream'}:raise HTTPException(415,'Unsupported file extension or MIME type.')
    data=await file.read(settings.max_upload_mb*1024*1024+1);await file.close()
    if not data:raise HTTPException(422,'File is empty.')
    if len(data)>settings.max_upload_mb*1024*1024:raise HTTPException(413,'File exceeds upload size limit.')
    from starlette.concurrency import run_in_threadpool
    try:await run_in_threadpool(ingestion.extract,data,filename)
    except Exception as exc:raise HTTPException(422,str(exc) if isinstance(exc,(ValueError,UnicodeError)) else 'Invalid document content.')
    checksum=hashlib.sha256(data).hexdigest()
    with write_lock:
        live_user(db,user);owned(db,'knowledge_bases',id,user)
        if db.documents.find_one({'knowledge_base_id':id,'checksum':checksum}):raise HTTPException(409,'This document already exists in the knowledge base.')
        key=storage.save(data,ext)
        doc=m.entity(owner_id=user['id'],knowledge_base_id=id,original_filename=filename,storage_key=key,content_type=file.content_type,file_size=len(data),checksum=checksum,processing_status='QUEUED',processing_error=None,chunk_count=0,extracted_text='',indexed_at=None,started_at=None,index_version=None)
        try:db.documents.insert_one(doc)
        except Exception:
            cleanup.queue(db,[key]);cleanup.process(db);raise
        audit(db,user,'document.upload',doc['id'])
    return out.record(doc)

@router.get('/documents/{id}')
def document(id:str,user=Depends(current_user),db=Depends(get_db)):return out.record(owned(db,'documents',id,user))

@router.delete('/documents/{id}',status_code=204)
def delete_document(id:str,user=Depends(current_user),db=Depends(get_db)):
    with write_lock:
        owned(db,'documents',id,user)
        doc=db.documents.find_one_and_update({'_id':id,'owner_id':user['id'],'processing_status':{'$ne':'PROCESSING'}},{'$set':{'processing_status':'DELETING','deleting':True}},return_document=ReturnDocument.AFTER)
        if not doc:raise HTTPException(409,'Wait for processing to finish before deletion.')
        audit(db,user,'document.delete',id);cleanup.request_delete(db,'documents',id)

@router.post('/documents/{id}/reindex',status_code=202)
def reindex(id:str,user=Depends(current_user),db=Depends(get_db)):
    owned(db,'documents',id,user)
    doc=db.documents.find_one_and_update({'_id':id,'owner_id':user['id'],'deleting':{'$ne':True},'processing_status':{'$ne':'PROCESSING'}},{'$set':{'processing_status':'QUEUED','processing_error':None,'chunk_count':0,'indexed_at':None}},return_document=ReturnDocument.AFTER)
    if not doc:raise HTTPException(409,'Document is already processing.')
    return out.record(doc)

@router.post('/retrieval/search')
def search(data:s.Search,user=Depends(current_user),db=Depends(get_db)):
    owned(db,'knowledge_bases',data.knowledge_base_id,user)
    sources=ingestion.retrieve(db,user['id'],data.knowledge_base_id,data.query,data.top_k)
    return {'sources':sources,'items':sources,'total':len(sources),'retrieval_strategy':'exact_cosine'}

@router.post('/prompts/enhance')
def enhance(data:s.Prompt,user=Depends(current_user),db=Depends(get_db)):
    sources=[]
    if data.knowledge_base_id:owned(db,'knowledge_bases',data.knowledge_base_id,user)
    if data.rag:
        if not data.knowledge_base_id:raise HTTPException(422,'RAG requires a knowledge base.')
        sources=ingestion.retrieve(db,user['id'],data.knowledge_base_id,data.prompt)
        if not sources:raise HTTPException(422,'No relevant evidence found. Upload and index documents or use direct mode.')
    enhanced=providers.enhance_structured(data.prompt,sources)
    preview=m.entity(owner_id=user['id'],knowledge_base_id=data.knowledge_base_id,original_prompt=data.prompt,rag=data.rag,enhanced_data=enhanced,sources_snapshot=sources,expires_at=m.now()+timedelta(hours=1))
    db.prompt_previews.insert_one(preview)
    return {'original_prompt':data.prompt,**enhanced,'sources':sources,'preview_id':preview['id'],'preview_expires_at':preview['expires_at']}
