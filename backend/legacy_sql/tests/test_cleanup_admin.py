from fastapi.testclient import TestClient
from sqlalchemy import select
from app.main import app
from app.db import SessionLocal
from app import models as m,storage,cleanup
from conftest import register

def test_durable_cleanup_on_storage_failure(client,monkeypatch):
    register(client)
    kb=client.post('/api/v1/knowledge-bases',json={'name':'Cleanup'}).json()['id']
    doc=client.post(f'/api/v1/knowledge-bases/{kb}/documents',files={'file':('notes.txt',b'source evidence','text/plain')}).json()['id']
    original=storage.remove
    def unavailable(key):raise RuntimeError('S3 temporarily offline')
    monkeypatch.setattr(storage,'remove',unavailable)
    assert client.delete('/api/v1/documents/'+doc).status_code==204
    with SessionLocal() as db:
        task=db.scalar(select(m.StorageDeletion))
        assert task and task.attempts==1
        assert db.get(m.Document,doc) is None
        task.next_attempt_at=m.now();db.commit()
        monkeypatch.setattr(storage,'remove',original)
        assert cleanup.process(db)
        assert db.scalar(select(m.StorageDeletion)) is None

def test_admin_activation_revokes_sessions(client):
    admin=register(client)
    with SessionLocal() as db:
        user=db.get(m.User,admin['id']);user.role='admin';db.commit()
    with TestClient(app) as other:
        user=register(other,'member@example.com')
        assert other.get('/api/v1/admin/users').status_code==403
        assert client.get('/api/v1/admin/users').json()['total']==2
        result=client.patch('/api/v1/admin/users/'+user['id'],json={'is_active':False})
        assert result.status_code==200
        assert other.get('/api/v1/auth/me').status_code==401
        assert other.post('/api/v1/auth/login',json={'email':'member@example.com','password':'correct-horse-123'}).status_code==401
    assert client.patch('/api/v1/admin/users/'+admin['id'],json={'is_active':False}).status_code==409
