from fastapi import APIRouter,Depends,HTTPException,Response,Request
from pymongo.errors import DuplicateKeyError
from .db import get_db,write_lock
from . import models as m,schemas as s,serialization as out,cleanup
from .security import current_user,session_cookie,passwords,verify,dummy_hash,digest,audit,live_user

router=APIRouter(prefix='/api/v1')

@router.post('/auth/register',status_code=201)
def register(data:s.Register,response:Response,db=Depends(get_db)):
    user=m.entity(name=data.name,email=str(data.email).lower(),password_hash=passwords.hash(data.password),role='user',is_active=True,preferences={},updated_at=m.now())
    try:db.users.insert_one(user)
    except DuplicateKeyError:raise HTTPException(409,'This email is already registered.')
    audit(db,user,'auth.register');session_cookie(db,user,response);return out.record(user)

@router.post('/auth/login')
def login(data:s.Login,response:Response,db=Depends(get_db)):
    user=db.users.find_one({'email':str(data.email).lower(),'deleting':{'$ne':True}})
    valid=verify(data.password,user['password_hash'] if user else dummy_hash)
    if not user or not valid or not user['is_active']:raise HTTPException(401,'Invalid email or password.')
    audit(db,user,'auth.login');session_cookie(db,user,response);return out.record(user)

@router.get('/auth/me')
def me(user=Depends(current_user)):return out.record(user)

@router.post('/auth/logout',status_code=204)
def logout(request:Request,response:Response,db=Depends(get_db)):
    db.sessions.delete_one({'token_hash':digest(request.cookies.get('kc_session',''))});response.delete_cookie('kc_session',path='/')

@router.post('/auth/refresh')
def refresh(request:Request,response:Response,user=Depends(current_user),db=Depends(get_db)):
    db.sessions.delete_one({'token_hash':digest(request.cookies.get('kc_session',''))});session_cookie(db,user,response);return out.record(user)

@router.patch('/users/me')
def profile(data:s.Profile,user=Depends(current_user),db=Depends(get_db)):
    update={**data.model_dump(exclude_none=True),'updated_at':m.now()}
    db.users.update_one({'_id':user['id']},{'$set':update});audit(db,user,'profile.update');return out.record({**user,**update})

@router.post('/users/me/password',status_code=204)
def password(data:s.Password,response:Response,user=Depends(current_user),db=Depends(get_db)):
    if not verify(data.current_password,user['password_hash']):raise HTTPException(400,'Current password is incorrect.')
    db.users.update_one({'_id':user['id']},{'$set':{'password_hash':passwords.hash(data.new_password),'updated_at':m.now()}})
    db.sessions.delete_many({'owner_id':user['id']});audit(db,user,'password.change');session_cookie(db,user,response)

@router.delete('/users/me',status_code=204)
def delete_user(response:Response,user=Depends(current_user),db=Depends(get_db)):
    with write_lock:
        live_user(db,user)
        if db.generation_jobs.find_one({'owner_id':user['id'],'status':{'$in':m.ACTIVE}}) or db.documents.find_one({'owner_id':user['id'],'processing_status':{'$in':['QUEUED','PROCESSING']}}):raise HTTPException(409,'Wait for active jobs to finish before deleting your account.')
        cleanup.request_delete(db,'users',user['id'])
    response.delete_cookie('kc_session',path='/')

@router.get('/users/me/export')
def export(user=Depends(current_user),db=Depends(get_db)):
    return {'user':out.record(user),'knowledge_bases':[out.record(x) for x in db.knowledge_bases.find({'owner_id':user['id']})],'documents':[out.record(x) for x in db.documents.find({'owner_id':user['id']})],'generations':[out.generation(db,x) for x in db.generation_jobs.find({'owner_id':user['id']})],'evaluations':[out.record(x) for x in db.evaluation_runs.find({'owner_id':user['id']})]}
