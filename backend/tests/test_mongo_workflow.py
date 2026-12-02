"""Real MongoDB integration; AI mocks are explicit provider boundaries."""
import io
from datetime import timedelta
from concurrent.futures import ThreadPoolExecutor
from fastapi.testclient import TestClient
from PIL import Image
from app.main import app
from app import models as m,providers,ingestion,storage,cleanup
from app.worker import run_once
from app.config import settings
from app.db import initialize
from conftest import register

def test_indexes_auth_and_revocation(client,mongo):
    initialize(mongo);assert mongo.sessions.index_information()['sessions_ttl']['expireAfterSeconds']==0
    user=register(client);assert mongo.users.find_one({'_id':user['id']})['password_hash'].startswith('$argon2')
    assert 'password_hash' not in user
    assert client.post('/api/v1/auth/register',json={'name':'Duplicate','email':user['email'],'password':'another-long-password'}).status_code==409
    original=client.cookies.get('kc_session');assert client.post('/api/v1/auth/refresh').status_code==200
    with TestClient(app) as other:
        other.cookies.set('kc_session',original);assert other.get('/api/v1/auth/me').status_code==401
    assert client.post('/api/v1/knowledge-bases',json={'name':'Bad'},headers={'Origin':'https://evil.example'}).status_code==403
    assert client.post('/api/v1/auth/logout').status_code==204
    assert client.get('/api/v1/auth/me').status_code==401
    assert client.post('/api/v1/auth/login',json={'email':user['email'],'password':'incorrect'}).status_code==401

def test_document_persistence_isolation_and_cleanup(client,mongo):
    register(client);kb=client.post('/api/v1/knowledge-bases',json={'name':'Private notes'}).json()['id']
    response=client.post(f'/api/v1/knowledge-bases/{kb}/documents',files={'file':('notes.txt',b'A blue tiled fountain.','text/plain')});assert response.status_code==202,response.text
    doc=response.json()['id'];assert mongo.documents.find_one({'_id':doc})['processing_status']=='QUEUED'
    assert client.post(f'/api/v1/knowledge-bases/{kb}/documents',files={'file':('notes.txt',b'A blue tiled fountain.','text/plain')}).status_code==409
    with TestClient(app) as other:
        register(other,'second@example.com')
        assert other.get('/api/v1/documents/'+doc).status_code==404
        assert other.get('/api/v1/knowledge-bases/'+kb).status_code==404
        assert other.post('/api/v1/retrieval/search',json={'knowledge_base_id':kb,'query':'fountain'}).status_code==404
    assert client.delete('/api/v1/knowledge-bases/'+kb).status_code==409
    assert client.delete('/api/v1/documents/'+doc).status_code==204
    assert mongo.documents.find_one({'_id':doc}) is None
    assert not list(settings.storage_root.glob('*.txt'))
    assert client.delete('/api/v1/knowledge-bases/'+kb).status_code==204

def boundary_image(monkeypatch):
    monkeypatch.setattr(settings,'image_provider','openai');monkeypatch.setattr(settings,'image_model','gpt-image-1');monkeypatch.setattr(providers,'check',lambda *args:None)
    output=io.BytesIO();Image.new('RGB',(16,16),'blue').save(output,format='PNG');monkeypatch.setattr(providers,'generate',lambda *args:[output.getvalue()])

def test_generation_gallery_and_access_boundaries(client,mongo,monkeypatch):
    register(client);boundary_image(monkeypatch)
    result=client.post('/api/v1/generations',json={'prompt':'A blue tile'});assert result.status_code==202,result.text
    job=result.json()['id'];assert run_once(mongo)
    result=client.get('/api/v1/generations/'+job).json();assert result['status']=='COMPLETED'
    image=result['images'][0]['id'];assert client.get('/api/v1/images/'+image+'/download').headers['content-disposition'].startswith('attachment')
    assert client.post('/api/v1/images/'+image+'/favorite').json()['favorite']
    assert client.get('/api/v1/gallery?favorite=true&search=blue').json()['total']==1
    with TestClient(app) as other:
        register(other,'second@example.com')
        for route in ['generations/'+job,'generations/'+job+'/sources','images/'+image]:assert other.get('/api/v1/'+route).status_code==404
    assert client.delete('/api/v1/generations/'+job).status_code==204
    assert mongo.generated_images.count_documents({})==0 and mongo.favorites.count_documents({})==0

def test_atomic_claim_no_paid_replay(client,mongo,monkeypatch):
    register(client);boundary_image(monkeypatch);calls=[]
    def fail(*args):calls.append(1);raise providers.Unavailable('Provider unavailable in boundary test')
    monkeypatch.setattr(providers,'generate',fail)
    identity=client.post('/api/v1/generations',json={'prompt':'Arch'}).json()['id']
    with ThreadPoolExecutor(max_workers=3) as pool:list(pool.map(lambda _:run_once(mongo),range(3)))
    assert calls==[1] and mongo.generation_jobs.find_one({'_id':identity})['status']=='FAILED'
    failed=mongo.generation_jobs.find_one({'_id':identity})
    assert failed['failed_stage']=='GENERATING_IMAGE'
    assert failed['error_message'].startswith('Image generation failed:')
    assert not run_once(mongo)

def test_durable_cleanup_during_storage_outage(client,mongo,monkeypatch):
    register(client);kb=client.post('/api/v1/knowledge-bases',json={'name':'Delete'}).json()['id']
    doc=client.post(f'/api/v1/knowledge-bases/{kb}/documents',files={'file':('a.txt',b'evidence','text/plain')}).json()['id']
    original=storage.remove
    def unavailable(key):raise RuntimeError('Storage unavailable')
    monkeypatch.setattr(storage,'remove',unavailable);assert client.delete('/api/v1/documents/'+doc).status_code==204
    task=mongo.storage_deletions.find_one();assert task and task['attempts']==1
    mongo.storage_deletions.update_one({'_id':task['_id']},{'$set':{'next_attempt_at':m.now()}})
    monkeypatch.setattr(storage,'remove',original);cleanup.process(mongo);assert mongo.storage_deletions.count_documents({})==0

def test_preview_owner_expiry_and_saved_evidence(client,mongo,monkeypatch):
    user=register(client);kb=client.post('/api/v1/knowledge-bases',json={'name':'Evidence'}).json()['id'];boundary_image(monkeypatch)
    source={'document_id':'deleted-doc','chunk_id':'deleted-chunk','text':'Reviewed arch','metadata':{'page':1},'rank':1,'similarity_score':0.9}
    preview=m.entity(owner_id=user['id'],knowledge_base_id=kb,original_prompt='Arch',rag=True,enhanced_data={'enhanced_prompt':'An old stone arch.'},sources_snapshot=[source],expires_at=m.now()+timedelta(hours=1));mongo.prompt_previews.insert_one(preview)
    body={'prompt':'Arch','knowledge_base_id':kb,'rag':True,'enhanced_prompt':'An edited arch','preview_id':preview['id']}
    with TestClient(app) as other:
        register(other,'other@example.com');assert other.post('/api/v1/generations',json=body).status_code==404
    assert client.post('/api/v1/generations',json={**body,'prompt':'Changed'}).status_code==409
    def no_retrieval(*args):raise AssertionError('Must use saved preview')
    monkeypatch.setattr(ingestion,'retrieve',no_retrieval)
    response=client.post('/api/v1/generations',json=body);assert response.status_code==202,response.text
    assert run_once(mongo);result=client.get('/api/v1/generations/'+response.json()['id']).json()
    assert result['status']=='COMPLETED' and result['sources'][0]['source_snapshot']==source and result['sources'][0]['document_id'] is None
    mongo.prompt_previews.update_one({'_id':preview['id']},{'$set':{'expires_at':m.now()-timedelta(seconds=2)}})
    assert client.post('/api/v1/generations',json=body).status_code==409

def test_admin_export_and_rate_limit(client,mongo):
    user=register(client);assert client.get('/api/v1/admin/overview').status_code==403
    mongo.users.update_one({'_id':user['id']},{'$set':{'role':'admin'}})
    with TestClient(app) as other:
        member=register(other,'member@example.com');assert client.patch('/api/v1/admin/users/'+member['id'],json={'is_active':False}).status_code==200
        assert other.get('/api/v1/auth/me').status_code==401
    assert client.get('/api/v1/users/me/export').json()['user']['id']==user['id']
    assert client.get('/ready').json()['database']=='mongodb'
    for _ in range(15):response=client.post('/api/v1/auth/login',json={'email':'none@example.com','password':'bad'})
    assert response.status_code==429


def test_retrieval_ignores_stale_versions_and_other_owners(mongo,monkeypatch):
    monkeypatch.setattr(providers,'embed',lambda texts:[[1.0,0.0] for text in texts])
    monkeypatch.setattr(settings,'retrieval_max_chunks',1)
    doc=m.entity(owner_id='owner',knowledge_base_id='kb',processing_status='INDEXED',embedding_model=settings.embedding_model,index_version='active')
    mongo.documents.insert_one(doc)
    for version,owner in [('active','owner'),('old','owner'),('active','stranger')]:
        mongo.document_chunks.insert_one(m.entity(owner_id=owner,knowledge_base_id='kb',document_id=doc['id'],index_version=version,chunk_index=0 if owner=='owner' else 1,embedding_model=settings.embedding_model,embedding=[1.0,0.0],text_content=version,source_metadata={}))
    results=ingestion.retrieve(mongo,'owner','kb','query')
    assert len(results)==1 and results[0]['text']=='active' and results[0]['similarity_score']==1.0


def test_interrupted_evaluation_and_staged_storage_cleanup(mongo,monkeypatch):
    old=m.now()-timedelta(hours=2)
    staged=m.entity(status='PREPARING');staged['created_at']=old
    failed=m.entity(status='STORING_RESULT',started_at=old)
    mongo.generation_jobs.insert_many([staged,failed])
    run=m.entity(direct_job_id=staged['id'],rag_job_id='other',status='READY');mongo.evaluation_runs.insert_one(run)
    key=storage.save(b'partially stored result','.png')
    mongo.generated_images.insert_one(m.entity(generation_job_id=failed['id'],storage_key=key))
    assert not run_once(mongo)
    assert mongo.generation_jobs.find_one({'_id':staged['id']})['status']=='FAILED'
    assert mongo.evaluation_runs.find_one({'_id':run['id']})['status']=='FAILED'
    assert mongo.generated_images.count_documents({})==0
    cleanup.process(mongo)
    assert mongo.storage_deletions.count_documents({})==0
