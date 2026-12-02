import io
from PIL import Image as PILImage
from fastapi.testclient import TestClient
from sqlalchemy import select
from app.main import app
from app.db import SessionLocal
from app import models as m,providers,ingestion,storage
from app.worker import run_once
from app.config import settings
from conftest import register

def test_auth_revocation_csrf_and_password(client):
    register(client)
    original=client.cookies.get('kc_session')
    assert client.get('/api/v1/auth/me').status_code==200
    assert client.post('/api/v1/auth/refresh').status_code==200
    with TestClient(app) as other:
        other.cookies.set('kc_session',original)
        assert other.get('/api/v1/auth/me').status_code==401
    assert client.post('/api/v1/knowledge-bases',json={'name':'Blocked'},headers={'Origin':'https://evil.example'}).status_code==403
    assert client.post('/api/v1/knowledge-bases',json={'name':'Blocked'},headers={'Sec-Fetch-Site':'cross-site'}).status_code==403
    assert client.post('/api/v1/users/me/password',json={'current_password':'wrong','new_password':'long-new-pass'}).status_code==400
    assert client.post('/api/v1/users/me/password',json={'current_password':'correct-horse-123','new_password':'long-new-pass'}).status_code==204
    assert client.post('/api/v1/auth/logout').status_code==204
    assert client.get('/api/v1/auth/me').status_code==401
    assert client.post('/api/v1/auth/login',json={'email':'first@example.com','password':'correct-horse-123'}).status_code==401
    assert client.post('/api/v1/auth/login',json={'email':'first@example.com','password':'long-new-pass'}).status_code==200

def test_kb_document_worker_isolation_and_cleanup(client):
    register(client)
    kb=client.post('/api/v1/knowledge-bases',json={'name':'Architecture','description':'Sources'}).json()
    doc=client.post(f"/api/v1/knowledge-bases/{kb['id']}/documents",files={'file':('notes.txt',b'Brick towers and stone arches.','text/plain')})
    assert doc.status_code==202,doc.text
    identity=doc.json()['id']
    assert client.post(f"/api/v1/knowledge-bases/{kb['id']}/documents",files={'file':('notes.txt',b'Brick towers and stone arches.','text/plain')}).status_code==409
    assert run_once()
    result=client.get('/api/v1/documents/'+identity).json()
    assert result['processing_status']=='FAILED'
    assert 'PostgreSQL' in result['processing_error']
    assert 'stone arches' in result['extracted_text']
    assert result['chunk_count']==0
    with TestClient(app) as other:
        register(other,'second@example.com')
        for path in ('knowledge-bases/'+kb['id'],'documents/'+identity):assert other.get('/api/v1/'+path).status_code==404
        assert other.get('/api/v1/knowledge-bases').json()['total']==0
        assert other.post('/api/v1/retrieval/search',json={'knowledge_base_id':kb['id'],'query':'arches'}).status_code==404
    assert client.post('/api/v1/retrieval/search',json={'knowledge_base_id':kb['id'],'query':'arches'}).status_code==503
    assert client.post('/api/v1/documents/'+identity+'/reindex').status_code==202
    assert client.delete('/api/v1/knowledge-bases/'+kb['id']).status_code==204
    assert client.get('/api/v1/documents/'+identity).status_code==404
    assert not list(settings.storage_root.glob('*.txt'))

def test_upload_validation_and_provider_unavailable(client):
    register(client);kb=client.post('/api/v1/knowledge-bases',json={'name':'Docs'}).json()['id']
    for name,data,mime in [('a.exe',b'bad','application/octet-stream'),('bad.pdf',b'not pdf','application/pdf'),('a.txt',b'\x00','text/plain'),('a.txt',b'','text/plain')]:
        assert client.post(f'/api/v1/knowledge-bases/{kb}/documents',files={'file':(name,data,mime)}).status_code in (415,422)
    assert client.post('/api/v1/generations',json={'prompt':'A tower'}).status_code==503
    assert client.post('/api/v1/prompts/enhance',json={'prompt':'A tower'}).status_code==503
    assert client.post('/api/v1/transcription',files={'file':('voice.wav',b'RIFFtest','audio/wav')}).status_code==422
    assert client.get('/api/v1/gallery').json()['total']==0
    assert client.get('/api/v1/dashboard').json()['total_images']==0
    assert client.get('/api/v1/admin/overview').status_code==403

def test_generation_persistence_favorites_and_isolation_provider_boundary_mock(client,monkeypatch):
    """Mock provider boundary only. Does NOT establish real image generation."""
    register(client)
    monkeypatch.setattr(settings,'image_provider','openai')
    monkeypatch.setattr(providers,'check',lambda *args:None)
    buffer=io.BytesIO();PILImage.new('RGB',(16,16),'blue').save(buffer,format='PNG')
    monkeypatch.setattr(providers,'generate',lambda *args:[buffer.getvalue()])
    response=client.post('/api/v1/generations',json={'prompt':'Blue square','configuration':{'size':'1024x1024'}})
    assert response.status_code==202,response.text
    identity=response.json()['id'];assert run_once()
    result=client.get('/api/v1/generations/'+identity).json();assert result['status']=='COMPLETED'
    image=result['images'][0]['id']
    assert client.get('/api/v1/images/'+image).content.startswith(b'\x89PNG')
    assert client.post('/api/v1/images/'+image+'/favorite').json()['favorite'] is True
    assert client.get('/api/v1/gallery?favorite=true').json()['total']==1
    with TestClient(app) as other:
        register(other,'other@example.com')
        for route in ['images/'+image,'images/'+image+'/download','generations/'+identity,'generations/'+identity+'/sources']:
            assert other.get('/api/v1/'+route).status_code==404
    assert client.delete('/api/v1/generations/'+identity).status_code==204
    assert client.get('/api/v1/gallery').json()['total']==0
    assert not list(settings.storage_root.glob('*.png'))

def test_worker_failure_persisted_no_retry(client,monkeypatch):
    register(client);monkeypatch.setattr(settings,'image_provider','openai');monkeypatch.setattr(providers,'check',lambda *args:None)
    calls=[]
    def fail(*args):calls.append(1);raise providers.Unavailable('Provider unavailable in test')
    monkeypatch.setattr(providers,'generate',fail)
    identity=client.post('/api/v1/generations',json={'prompt':'Tower'}).json()['id']
    assert run_once();assert not run_once();assert len(calls)==1
    job=client.get('/api/v1/generations/'+identity).json()
    assert job['status']=='FAILED';assert job['error_message']=='Provider unavailable in test'

def test_chunking_extraction_and_storage_safety():
    pages=ingestion.extract(b'architecture '*200,'a.md');chunks=ingestion.split(pages)
    assert len(chunks)>1;assert all(len(c['text'])<=settings.chunk_size for c in chunks)
    import pytest
    with pytest.raises(ValueError):storage.path('../escape')
    with pytest.raises(providers.Unavailable):providers.client('not-a-real-key')

def test_pagination_health_and_rate_limit(client):
    register(client)
    for index in range(3):client.post('/api/v1/knowledge-bases',json={'name':str(index)})
    data=client.get('/api/v1/knowledge-bases?page_size=2').json();assert data['total']==3;assert len(data['items'])==2
    assert client.get('/api/v1/knowledge-bases?page=0').status_code==422
    assert client.get('/health').status_code==200;assert client.get('/ready').status_code==200
    for _ in range(15):response=client.post('/api/v1/auth/login',json={'email':'none@example.com','password':'bad'})
    assert response.status_code==429
