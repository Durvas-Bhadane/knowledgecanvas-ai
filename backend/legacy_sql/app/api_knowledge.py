import hashlib
from datetime import timedelta
from pathlib import Path
from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, Query
from sqlalchemy import select, delete
from sqlalchemy.exc import IntegrityError
from . import models as m, schemas as s, serialization as out, ingestion, providers, storage, cleanup
from .db import get_db
from .security import current_user, owned, audit
from .config import settings

router = APIRouter(prefix='/api/v1')

@router.get('/knowledge-bases')
def list_kb(page: int=Query(1,ge=1), page_size: int=Query(20,ge=1,le=100), user=Depends(current_user), db=Depends(get_db)):
    return out.page(db, select(m.KnowledgeBase).where(m.KnowledgeBase.owner_id==user.id).order_by(m.KnowledgeBase.created_at.desc()), page,page_size)

@router.post('/knowledge-bases', status_code=201)
def create_kb(data: s.KB, user=Depends(current_user), db=Depends(get_db)):
    kb=m.KnowledgeBase(owner_id=user.id, **data.model_dump()); db.add(kb); db.flush(); audit(db,user,'knowledge_base.create',kb.id); db.commit(); return out.record(kb)

@router.get('/knowledge-bases/{id}')
def get_kb(id: str, user=Depends(current_user), db=Depends(get_db)): return out.record(owned(db,m.KnowledgeBase,id,user))

@router.patch('/knowledge-bases/{id}')
def patch_kb(id: str, data:s.KBUpdate, user=Depends(current_user), db=Depends(get_db)):
    kb=owned(db,m.KnowledgeBase,id,user)
    for key,value in data.model_dump(exclude_none=True).items(): setattr(kb,key,value)
    db.commit(); return out.record(kb)

@router.delete('/knowledge-bases/{id}', status_code=204)
def delete_kb(id: str, user=Depends(current_user), db=Depends(get_db)):
    kb=owned(db,m.KnowledgeBase,id,user)
    from .generation import ACTIVE
    if db.scalar(select(m.Document.id).where(m.Document.knowledge_base_id==id,m.Document.processing_status=='PROCESSING').limit(1)) or db.scalar(select(m.Generation.id).where(m.Generation.knowledge_base_id==id,m.Generation.status.in_(ACTIVE)).limit(1)):
        raise HTTPException(409,'Wait for active jobs to finish before deleting this knowledge base.')
    keys=list(db.scalars(select(m.Document.storage_key).where(m.Document.knowledge_base_id==id)))
    audit(db,user,'knowledge_base.delete',id); cleanup.queue(db,keys);db.delete(kb); db.commit();cleanup.process(db)

@router.get('/knowledge-bases/{id}/documents')
def documents(id:str, page:int=Query(1,ge=1),page_size:int=Query(20,ge=1,le=100),user=Depends(current_user),db=Depends(get_db)):
    owned(db,m.KnowledgeBase,id,user)
    return out.page(db,select(m.Document).where(m.Document.knowledge_base_id==id).order_by(m.Document.created_at.desc()),page,page_size,lambda d:out.record(d,('extracted_text',)))

@router.post('/knowledge-bases/{id}/documents',status_code=202)
async def upload(id:str,file:UploadFile=File(...),user=Depends(current_user),db=Depends(get_db)):
    owned(db,m.KnowledgeBase,id,user)
    filename=(file.filename or '').replace('\\','/').split('/')[-1]
    if not filename or len(filename)>255: raise HTTPException(422,'Invalid filename.')
    ext=Path(filename).suffix.lower()
    expected={'.txt':{'text/plain'},'.md':{'text/plain','text/markdown'},'.pdf':{'application/pdf'},'.docx':{'application/vnd.openxmlformats-officedocument.wordprocessingml.document'}}
    if ext not in expected or file.content_type not in expected[ext]|{'application/octet-stream'}: raise HTTPException(415,'Unsupported file extension or MIME type.')
    data=await file.read(settings.max_upload_mb*1024*1024+1)
    await file.close()
    if not data: raise HTTPException(422,'File is empty.')
    if len(data)>settings.max_upload_mb*1024*1024: raise HTTPException(413,'File exceeds upload size limit.')
    try:
        from starlette.concurrency import run_in_threadpool
        await run_in_threadpool(ingestion.extract,data,filename)
    except Exception as exc: raise HTTPException(422,str(exc) if isinstance(exc,(ValueError,UnicodeError)) else 'Invalid document content.')
    checksum=hashlib.sha256(data).hexdigest()
    if db.scalar(select(m.Document.id).where(m.Document.knowledge_base_id==id,m.Document.checksum==checksum)): raise HTTPException(409,'This document already exists in the knowledge base.')
    key=storage.save(data,ext)
    doc=m.Document(owner_id=user.id,knowledge_base_id=id,original_filename=filename,storage_key=key,content_type=file.content_type,file_size=len(data),checksum=checksum)
    try: db.add(doc); db.flush(); audit(db,user,'document.upload',doc.id); db.commit()
    except IntegrityError: db.rollback(); storage.remove(key); raise HTTPException(409,'This document already exists.')
    return out.record(doc)

@router.get('/documents/{id}')
def document(id:str,user=Depends(current_user),db=Depends(get_db)): return out.record(owned(db,m.Document,id,user))

@router.delete('/documents/{id}',status_code=204)
def delete_document(id:str,user=Depends(current_user),db=Depends(get_db)):
    doc=owned(db,m.Document,id,user); key=doc.storage_key
    if doc.processing_status=='PROCESSING': raise HTTPException(409,'Wait for processing to finish before deletion.')
    cleanup.queue(db,[key]);db.delete(doc); audit(db,user,'document.delete',id); db.commit();cleanup.process(db)

@router.post('/documents/{id}/reindex',status_code=202)
def reindex(id:str,user=Depends(current_user),db=Depends(get_db)):
    doc=owned(db,m.Document,id,user)
    if doc.processing_status=='PROCESSING': raise HTTPException(409,'Document is already processing.')
    db.execute(delete(m.Chunk).where(m.Chunk.document_id==id))
    doc.processing_status='QUEUED'; doc.processing_error=None;doc.chunk_count=0;doc.indexed_at=None
    db.commit(); return out.record(doc)

@router.post('/retrieval/search')
def search(data:s.Search,user=Depends(current_user),db=Depends(get_db)):
    owned(db,m.KnowledgeBase,data.knowledge_base_id,user)
    sources=ingestion.retrieve(db,user.id,data.knowledge_base_id,data.query,data.top_k)
    return {'sources':sources,'items':sources,'total':len(sources)}

@router.post('/prompts/enhance')
def enhance(data:s.Prompt,user=Depends(current_user),db=Depends(get_db)):
    sources=[]
    if data.knowledge_base_id:owned(db,m.KnowledgeBase,data.knowledge_base_id,user)
    if data.rag:
        if not data.knowledge_base_id: raise HTTPException(422,'RAG requires a knowledge base.')
        owned(db,m.KnowledgeBase,data.knowledge_base_id,user)
        sources=ingestion.retrieve(db,user.id,data.knowledge_base_id,data.prompt)
        if not sources: raise HTTPException(422,'No relevant evidence found. Upload and index documents or use direct mode.')
    enhanced=providers.enhance_structured(data.prompt,sources)
    preview=m.PromptPreview(owner_id=user.id,knowledge_base_id=data.knowledge_base_id,original_prompt=data.prompt,rag=data.rag,enhanced_data=enhanced,sources_snapshot=sources,expires_at=m.now()+timedelta(hours=1))
    db.add(preview);db.commit()
    return {'original_prompt':data.prompt,**enhanced,'sources':sources,'preview_id':preview.id,'preview_expires_at':preview.expires_at}
