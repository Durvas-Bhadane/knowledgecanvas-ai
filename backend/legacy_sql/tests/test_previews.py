import io
from datetime import timedelta
from PIL import Image
from fastapi.testclient import TestClient
from sqlalchemy import select
from app.main import app
from app.db import SessionLocal
from app import models as m,providers,ingestion
from app.config import settings
from app.worker import run_once
from conftest import register

def structured():
    return {'enhanced_prompt':'A detailed stone arch.','visual_elements':['arch'],'composition':'center','lighting':'day','style':'realistic','grounded_details':['Stone arch'],'source_ids':['deleted-chunk'],'warnings':[]}

def test_preview_binding_owner_expiry_and_original_input(client,monkeypatch):
    register(client)
    monkeypatch.setattr(providers,'enhance_structured',lambda *args:structured())
    preview=client.post('/api/v1/prompts/enhance',json={'prompt':'An arch'}).json()
    identity=preview['preview_id']
    assert identity
    with TestClient(app) as other:
        register(other,'other@example.com')
        assert other.post('/api/v1/generations',json={'prompt':'An arch','preview_id':identity}).status_code==404
    assert client.post('/api/v1/generations',json={'prompt':'Changed arch','preview_id':identity}).status_code==409
    with SessionLocal() as db:
        row=db.get(m.PromptPreview,identity);row.expires_at=m.now()-timedelta(seconds=1);db.commit()
    assert client.post('/api/v1/generations',json={'prompt':'An arch','preview_id':identity}).status_code==409

def test_manual_rag_reuses_reviewed_snapshot_after_source_deletion(client,monkeypatch):
    register(client)
    kb=client.post('/api/v1/knowledge-bases',json={'name':'Evidence'}).json()['id']
    source={'chunk_id':'deleted-chunk','document_id':'deleted-document','text':'Original reviewed stone arch.','metadata':{'page':7,'filename':'reviewed.pdf'},'rank':1,'similarity_score':0.91}
    monkeypatch.setattr(ingestion,'retrieve',lambda *args:[source])
    monkeypatch.setattr(providers,'enhance_structured',lambda *args:structured())
    preview=client.post('/api/v1/prompts/enhance',json={'prompt':'An arch','knowledge_base_id':kb,'rag':True})
    assert preview.status_code==200,preview.text
    identity=preview.json()['preview_id']
    monkeypatch.setattr(settings,'image_provider','openai')
    monkeypatch.setattr(providers,'check',lambda *args:None)
    raw=io.BytesIO();Image.new('RGB',(10,10)).save(raw,format='PNG')
    monkeypatch.setattr(providers,'generate',lambda *args:[raw.getvalue()])
    def never_retrieve(*args):raise AssertionError('Reviewed evidence must never be silently re-retrieved')
    monkeypatch.setattr(ingestion,'retrieve',never_retrieve)
    body={'prompt':'An arch','knowledge_base_id':kb,'rag':True,'enhanced_prompt':'An edited detailed stone arch.','preview_id':identity}
    response=client.post('/api/v1/generations',json=body)
    assert response.status_code==202,response.text
    job=response.json()['id'];assert run_once()
    result=client.get('/api/v1/generations/'+job).json()
    assert result['status']=='COMPLETED'
    assert result['generation_mode']=='manual'
    assert result['enhanced_prompt']==body['enhanced_prompt']
    assert result['sources'][0]['source_snapshot']==source
    assert result['sources'][0]['chunk_id'] is None and result['sources'][0]['document_id'] is None
    body.pop('preview_id')
    assert client.post('/api/v1/generations',json=body).status_code==422
    assert client.post('/api/v1/generations/'+job+'/regenerate').status_code==202

def test_preview_kb_and_mode_mismatch(client,monkeypatch):
    register(client)
    monkeypatch.setattr(providers,'enhance_structured',lambda *args:structured())
    identity=client.post('/api/v1/prompts/enhance',json={'prompt':'Arch'}).json()['preview_id']
    kb=client.post('/api/v1/knowledge-bases',json={'name':'New KB'}).json()['id']
    assert client.post('/api/v1/generations',json={'prompt':'Arch','preview_id':identity,'knowledge_base_id':kb}).status_code==409
    assert client.post('/api/v1/generations',json={'prompt':'Arch','preview_id':identity,'knowledge_base_id':kb,'rag':True}).status_code==409
