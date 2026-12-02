from fastapi import APIRouter,Depends,HTTPException,Query
from . import models as m,schemas as s,serialization as out,generation,providers
from .db import get_db,write_lock
from .security import current_user,owned,audit

router=APIRouter(prefix='/api/v1')

@router.get('/models/status')
def models(user=Depends(current_user)):
    return {**providers.status(),'database':'mongodb','retrieval_strategy':'exact_cosine'}

@router.post('/evaluation/runs',status_code=202)
def create_run(data:s.Evaluation,user=Depends(current_user),db=Depends(get_db)):
    with write_lock:
        owned(db,'knowledge_bases',data.knowledge_base_id,user)
        direct=generation.prepare(db,user,s.Generate(prompt=data.prompt,configuration=data.configuration))
        rag=generation.prepare(db,user,s.Generate(prompt=data.prompt,knowledge_base_id=data.knowledge_base_id,rag=True,enhance=True,configuration=data.configuration),extra_active=1)
        run=m.entity(owner_id=user['id'],prompt=data.prompt,knowledge_base_id=data.knowledge_base_id,direct_job_id=direct['id'],rag_job_id=rag['id'],ratings={},status='PREPARING')
        # Workers only claim QUEUED; unfinished pair setup never dispatches one side.
        direct['status']=rag['status']='PREPARING'
        db.evaluation_runs.insert_one(run)
        try:
            db.generation_jobs.insert_many([direct,rag]);db.evaluation_runs.update_one({'_id':run['id']},{'$set':{'status':'READY'}})
            db.generation_jobs.update_many({'_id':{'$in':[direct['id'],rag['id']]}},{'$set':{'status':'QUEUED'}})
        except Exception:
            db.generation_jobs.delete_many({'_id':{'$in':[direct['id'],rag['id']]},'status':'PREPARING'});db.evaluation_runs.delete_one({'_id':run['id']});raise
    run['status']='READY';return out.record(run)

@router.get('/evaluation/runs')
def runs(page:int=Query(1,ge=1),page_size:int=Query(20,ge=1,le=100),user=Depends(current_user),db=Depends(get_db)):
    return out.page(db.evaluation_runs,{'owner_id':user['id']},page,page_size)

@router.get('/evaluation/runs/{id}')
def run(id:str,user=Depends(current_user),db=Depends(get_db)):
    obj=owned(db,'evaluation_runs',id,user)
    return {**out.record(obj),'direct':out.generation(db,db.generation_jobs.find_one({'_id':obj['direct_job_id'],'owner_id':user['id']})),'rag':out.generation(db,db.generation_jobs.find_one({'_id':obj['rag_job_id'],'owner_id':user['id']}))}

@router.patch('/evaluation/runs/{id}')
def rate(id:str,data:s.Ratings,user=Depends(current_user),db=Depends(get_db)):
    obj=owned(db,'evaluation_runs',id,user);criteria={'relevance','contextual_correctness','visual_quality','completeness','evidence_consistency'}
    if set(data.ratings)-{'direct','rag'} or any(set(scores)-criteria or any(not 1<=score<=5 for score in scores.values()) for scores in data.ratings.values()):raise HTTPException(422,'Use direct/rag rubric scores from 1 to 5.')
    for mode in data.ratings:
        if not db.generation_jobs.find_one({'_id':obj[mode+'_job_id'],'owner_id':user['id'],'status':'COMPLETED'}):raise HTTPException(409,'Only completed image generations can be rated.')
    db.evaluation_runs.update_one({'_id':id},{'$set':{'ratings':data.ratings}});return out.record({**obj,'ratings':data.ratings})

def require_admin(user):
    if user['role']!='admin':raise HTTPException(403,'Administrator access required.')

@router.get('/admin/overview')
def admin(user=Depends(current_user),db=Depends(get_db)):
    require_admin(user)
    sizes=sum(item.get('file_size',0) for name in ('documents','generated_images') for item in db[name].find({}, {'file_size':1}))
    return {'users':db.users.count_documents({}),'documents':db.documents.count_documents({}),'generations':db.generation_jobs.count_documents({}),'images':db.generated_images.count_documents({}),'storage_bytes':sizes,'pending_storage_deletions':db.storage_deletions.count_documents({}),'failed_jobs':db.generation_jobs.count_documents({'status':'FAILED'}),'providers':providers.status()['providers'],'audit_events':[out.record(e) for e in db.audit_events.find().sort('created_at',-1).limit(50)]}

@router.get('/admin/users')
def admin_users(page:int=Query(1,ge=1),page_size:int=Query(20,ge=1,le=100),user=Depends(current_user),db=Depends(get_db)):
    require_admin(user);return out.page(db.users,{},page,page_size,lambda u:out.record(u,('preferences',)))

@router.patch('/admin/users/{id}')
def admin_update_user(id:str,data:s.AdminUser,user=Depends(current_user),db=Depends(get_db)):
    require_admin(user);target=db.users.find_one({'_id':id})
    if not target:raise HTTPException(404,'User not found.')
    if target['role']=='admin':raise HTTPException(409,'Administrators cannot be disabled through this endpoint.')
    db.users.update_one({'_id':id},{'$set':{'is_active':data.is_active}})
    if not data.is_active:db.sessions.delete_many({'owner_id':id})
    audit(db,user,'admin.user_activation',id);return out.record({**target,'is_active':data.is_active},('preferences',))

@router.get('/admin/jobs')
def admin_jobs(page:int=Query(1,ge=1),page_size:int=Query(20,ge=1,le=100),user=Depends(current_user),db=Depends(get_db)):
    require_admin(user);return out.page(db.generation_jobs,{},page,page_size,lambda j:out.record(j,('original_prompt','enhanced_prompt','transcribed_text','configuration')))
