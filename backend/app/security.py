import hashlib
import secrets
from datetime import timedelta
from fastapi import Depends,HTTPException,Request,Response
from argon2 import PasswordHasher
from argon2.exceptions import VerifyMismatchError,VerificationError
from .db import get_db
from .config import settings
from . import models as m

passwords=PasswordHasher()
dummy_hash=passwords.hash(secrets.token_hex(24))

def digest(token):return hashlib.sha256(token.encode()).hexdigest()

def current_user(request:Request,db=Depends(get_db)):
    token=request.cookies.get('kc_session','')
    session=db.sessions.find_one({'token_hash':digest(token),'expires_at':{'$gt':m.now()}})
    user=db.users.find_one({'_id':session['owner_id'],'is_active':True,'deleting':{'$ne':True}}) if session else None
    if not user:raise HTTPException(401,'Authentication required.')
    return user

def session_cookie(db,user,response:Response):
    token=secrets.token_urlsafe(32)
    db.sessions.insert_one(m.entity(owner_id=user['id'],token_hash=digest(token),expires_at=m.now()+timedelta(hours=settings.session_hours)))
    response.set_cookie('kc_session',token,httponly=True,secure=settings.cookie_secure,samesite='lax',max_age=settings.session_hours*3600,path='/')

def verify(password,hashed):
    try:return passwords.verify(hashed,password)
    except (VerifyMismatchError,VerificationError):return False

def owned(db,collection,identity,user):
    result=db[collection].find_one({'_id':identity,'owner_id':user['id'],'deleting':{'$ne':True}})
    if not result:raise HTTPException(404,'Resource not found.')
    return result

def live_user(db,user):
    if not db.users.find_one({'_id':user['id'],'is_active':True,'deleting':{'$ne':True}}):raise HTTPException(401,'Account is no longer active.')

def audit(db,user,event,resource=None):
    db.audit_events.insert_one(m.entity(actor_id=user['id'],event_type=event,resource_id=resource))
