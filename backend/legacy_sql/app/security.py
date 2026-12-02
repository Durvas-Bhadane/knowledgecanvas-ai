import hashlib
import secrets
from datetime import timedelta
from fastapi import Depends, HTTPException, Request, Response
from sqlalchemy import select
from argon2 import PasswordHasher
from argon2.exceptions import VerifyMismatchError, VerificationError
from . import models as m
from .db import get_db
from .config import settings

passwords = PasswordHasher()
dummy_hash = passwords.hash(secrets.token_hex(24))

def digest(token: str): return hashlib.sha256(token.encode()).hexdigest()

def current_user(request: Request, db=Depends(get_db)):
    token = request.cookies.get('kc_session', '')
    session = db.scalar(select(m.Session).where(m.Session.token_hash == digest(token), m.Session.expires_at > m.now()))
    user = db.get(m.User, session.owner_id) if session else None
    if not user or not user.is_active: raise HTTPException(401, 'Authentication required.')
    return user

def session_cookie(db, user, response: Response):
    token = secrets.token_urlsafe(32)
    db.add(m.Session(owner_id=user.id, token_hash=digest(token), expires_at=m.now() + timedelta(hours=settings.session_hours)))
    db.commit()
    response.set_cookie('kc_session', token, httponly=True, secure=settings.cookie_secure, samesite='lax', max_age=settings.session_hours * 3600, path='/')

def verify(password: str, hashed: str):
    try: return passwords.verify(hashed, password)
    except (VerifyMismatchError, VerificationError): return False

def owned(db, model, identity, user):
    obj = db.get(model, identity)
    if not obj or obj.owner_id != user.id: raise HTTPException(404, 'Resource not found.')
    return obj

def audit(db, user, event: str, resource: str | None = None):
    db.add(m.AuditEvent(actor_id=user.id, event_type=event, resource_id=resource))
