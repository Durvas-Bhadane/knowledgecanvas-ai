from fastapi import APIRouter, Depends, HTTPException, Response, Request
from sqlalchemy import select, delete
from sqlalchemy.exc import IntegrityError
from .db import get_db
from . import models as m, schemas as s, serialization as out, storage, cleanup
from .security import current_user, session_cookie, passwords, verify, dummy_hash, digest, audit

router = APIRouter(prefix='/api/v1')

@router.post('/auth/register', status_code=201)
def register(data: s.Register, response: Response, db=Depends(get_db)):
    user = m.User(name=data.name, email=str(data.email).lower(), password_hash=passwords.hash(data.password))
    db.add(user)
    try: db.flush()
    except IntegrityError: db.rollback(); raise HTTPException(409, 'This email is already registered.')
    audit(db, user, 'auth.register'); session_cookie(db, user, response)
    return out.record(user)

@router.post('/auth/login')
def login(data: s.Login, response: Response, db=Depends(get_db)):
    user = db.scalar(select(m.User).where(m.User.email == str(data.email).lower()))
    valid = verify(data.password, user.password_hash if user else dummy_hash)
    if not user or not valid or not user.is_active: raise HTTPException(401, 'Invalid email or password.')
    audit(db, user, 'auth.login'); session_cookie(db, user, response)
    return out.record(user)

@router.get('/auth/me')
def me(user=Depends(current_user)): return out.record(user)

@router.post('/auth/logout', status_code=204)
def logout(request: Request, response: Response, db=Depends(get_db)):
    db.execute(delete(m.Session).where(m.Session.token_hash == digest(request.cookies.get('kc_session', '')))); db.commit()
    response.delete_cookie('kc_session', path='/')

@router.post('/auth/refresh')
def refresh(request: Request, response: Response, user=Depends(current_user), db=Depends(get_db)):
    db.execute(delete(m.Session).where(m.Session.token_hash == digest(request.cookies.get('kc_session', ''))))
    session_cookie(db, user, response)
    return out.record(user)

@router.patch('/users/me')
def profile(data: s.Profile, user=Depends(current_user), db=Depends(get_db)):
    for key,value in data.model_dump(exclude_none=True).items(): setattr(user, key, value)
    audit(db, user, 'profile.update'); db.commit()
    return out.record(user)

@router.post('/users/me/password', status_code=204)
def password(data: s.Password, response: Response, user=Depends(current_user), db=Depends(get_db)):
    if not verify(data.current_password, user.password_hash): raise HTTPException(400, 'Current password is incorrect.')
    user.password_hash = passwords.hash(data.new_password)
    db.execute(delete(m.Session).where(m.Session.owner_id == user.id)); audit(db, user, 'password.change')
    session_cookie(db, user, response)

@router.delete('/users/me', status_code=204)
def delete_user(response: Response, user=Depends(current_user), db=Depends(get_db)):
    from .generation import ACTIVE
    if db.scalar(select(m.Generation.id).where(m.Generation.owner_id==user.id,m.Generation.status.in_(ACTIVE)).limit(1)) or db.scalar(select(m.Document.id).where(m.Document.owner_id==user.id,m.Document.processing_status.in_(('QUEUED','PROCESSING'))).limit(1)):
        raise HTTPException(409,'Wait for active jobs to finish before deleting your account.')
    keys = list(db.scalars(select(m.Document.storage_key).where(m.Document.owner_id == user.id))) + list(db.scalars(select(m.Image.storage_key).where(m.Image.owner_id == user.id)))
    cleanup.queue(db,keys);db.delete(user); db.commit();cleanup.process(db)
    response.delete_cookie('kc_session', path='/')

@router.get('/users/me/export')
def export(user=Depends(current_user),db=Depends(get_db)):
    return {'user':out.record(user),'knowledge_bases':[out.record(x) for x in db.scalars(select(m.KnowledgeBase).where(m.KnowledgeBase.owner_id==user.id))],'documents':[out.record(x) for x in db.scalars(select(m.Document).where(m.Document.owner_id==user.id))],'generations':[out.generation(db,x) for x in db.scalars(select(m.Generation).where(m.Generation.owner_id==user.id))],'evaluations':[out.record(x) for x in db.scalars(select(m.Evaluation).where(m.Evaluation.owner_id==user.id))]}
