from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select, func, delete
from . import models as m, schemas as s, serialization as out, generation, providers
from .db import get_db
from .security import current_user, owned, audit

router=APIRouter(prefix='/api/v1')

@router.get('/models/status')
def models(user=Depends(current_user)):return providers.status()

@router.post('/evaluation/runs',status_code=202)
def create_run(data:s.Evaluation,user=Depends(current_user),db=Depends(get_db)):
    owned(db,m.KnowledgeBase,data.knowledge_base_id,user)
    direct=generation.create(db,user,s.Generate(prompt=data.prompt,configuration=data.configuration))
    rag=generation.create(db,user,s.Generate(prompt=data.prompt,knowledge_base_id=data.knowledge_base_id,rag=True,enhance=True,configuration=data.configuration))
    run=m.Evaluation(owner_id=user.id,prompt=data.prompt,knowledge_base_id=data.knowledge_base_id,direct_job_id=direct.id,rag_job_id=rag.id)
    db.add(run);db.commit();return out.record(run)

@router.get('/evaluation/runs')
def runs(page:int=Query(1,ge=1),page_size:int=Query(20,ge=1,le=100),user=Depends(current_user),db=Depends(get_db)):
    return out.page(db,select(m.Evaluation).where(m.Evaluation.owner_id==user.id).order_by(m.Evaluation.created_at.desc()),page,page_size)

@router.get('/evaluation/runs/{id}')
def run(id:str,user=Depends(current_user),db=Depends(get_db)):
    obj=owned(db,m.Evaluation,id,user);result=out.record(obj)
    result['direct']=out.generation(db,db.get(m.Generation,obj.direct_job_id)) if obj.direct_job_id else None
    result['rag']=out.generation(db,db.get(m.Generation,obj.rag_job_id)) if obj.rag_job_id else None
    return result

@router.patch('/evaluation/runs/{id}')
def rate(id:str,data:s.Ratings,user=Depends(current_user),db=Depends(get_db)):
    obj=owned(db,m.Evaluation,id,user)
    criteria={'relevance','contextual_correctness','visual_quality','completeness','evidence_consistency'}
    if set(data.ratings)-{'direct','rag'} or any(set(scores)-criteria or any(not 1<=score<=5 for score in scores.values()) for scores in data.ratings.values()):raise HTTPException(422,'Use direct/rag rubric scores from 1 to 5.')
    for mode in data.ratings:
        job=db.get(m.Generation,getattr(obj,mode+'_job_id'))
        if not job or job.status!='COMPLETED':raise HTTPException(409,'Only completed image generations can be rated.')
    obj.ratings=data.ratings;db.commit();return out.record(obj)

@router.get('/admin/overview')
def admin(user=Depends(current_user),db=Depends(get_db)):
    if user.role!='admin':raise HTTPException(403,'Administrator access required.')
    def count(model):return db.scalar(select(func.count()).select_from(model))
    return {'users':count(m.User),'documents':count(m.Document),'generations':count(m.Generation),'images':count(m.Image),'storage_bytes':(db.scalar(select(func.sum(m.Document.file_size))) or 0)+(db.scalar(select(func.sum(m.Image.file_size))) or 0),'pending_storage_deletions':count(m.StorageDeletion),'failed_jobs':db.scalar(select(func.count()).select_from(m.Generation).where(m.Generation.status=='FAILED')),'providers':providers.status()['providers'],'audit_events':[out.record(e) for e in db.scalars(select(m.AuditEvent).order_by(m.AuditEvent.created_at.desc()).limit(50))]}

@router.get('/admin/users')
def admin_users(page:int=Query(1,ge=1),page_size:int=Query(20,ge=1,le=100),user=Depends(current_user),db=Depends(get_db)):
    if user.role!='admin':raise HTTPException(403,'Administrator access required.')
    return out.page(db,select(m.User).order_by(m.User.created_at.desc()),page,page_size,lambda u:out.record(u,('preferences',)))

@router.patch('/admin/users/{id}')
def admin_update_user(id:str,data:s.AdminUser,user=Depends(current_user),db=Depends(get_db)):
    if user.role!='admin':raise HTTPException(403,'Administrator access required.')
    target=db.get(m.User,id)
    if not target:raise HTTPException(404,'User not found.')
    if target.role=='admin':raise HTTPException(409,'Administrators cannot be disabled through this endpoint.')
    target.is_active=data.is_active
    if not data.is_active:db.execute(delete(m.Session).where(m.Session.owner_id==id))
    audit(db,user,'admin.user_activation',id);db.commit();return out.record(target,('preferences',))

@router.get('/admin/jobs')
def admin_jobs(page:int=Query(1,ge=1),page_size:int=Query(20,ge=1,le=100),user=Depends(current_user),db=Depends(get_db)):
    if user.role!='admin':raise HTTPException(403,'Administrator access required.')
    return out.page(db,select(m.Generation).order_by(m.Generation.created_at.desc()),page,page_size,lambda j:out.record(j,('original_prompt','enhanced_prompt','transcribed_text','configuration')))
