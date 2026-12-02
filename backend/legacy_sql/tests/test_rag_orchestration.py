"""Deterministic orchestration tests; providers/retrieval are isolated boundaries.

These tests intentionally do not claim real pgvector, LLM or diffusion verification.
"""
import io
from PIL import Image
from sqlalchemy import select
from app import models as m,ingestion,providers,generation
from app.db import SessionLocal
from app.config import settings
from conftest import register

def test_rag_sources_and_enhanced_prompt_persist(client,monkeypatch):
    user=register(client)
    with SessionLocal() as db:
        kb=m.KnowledgeBase(owner_id=user['id'],name='Evidence');db.add(kb);db.flush()
        doc=m.Document(owner_id=user['id'],knowledge_base_id=kb.id,original_filename='notes.txt',storage_key='a'*32+'.txt',content_type='text/plain',file_size=10,checksum='b'*64,processing_status='INDEXED');db.add(doc);db.flush()
        chunk=m.Chunk(owner_id=user['id'],knowledge_base_id=kb.id,document_id=doc.id,chunk_index=0,text_content='Brick arches.',embedding=[0.0]*384,embedding_model=settings.embedding_model);db.add(chunk);db.flush()
        source={'chunk_id':chunk.id,'document_id':doc.id,'text':'Brick arches.','similarity_score':0.9,'metadata':{'page':1,'filename':'notes.txt'},'rank':1}
        monkeypatch.setattr(ingestion,'retrieve',lambda *args:[source])
        seen=[]
        def enhance(prompt,sources):seen.append(sources);return 'A brick arch viewed from below.'
        monkeypatch.setattr(providers,'enhance',enhance)
        buffer=io.BytesIO();Image.new('RGB',(10,10)).save(buffer,format='PNG')
        def generate(prompt,*args):assert prompt=='A brick arch viewed from below.';return [buffer.getvalue()]
        monkeypatch.setattr(providers,'generate',generate)
        job=m.Generation(owner_id=user['id'],knowledge_base_id=kb.id,original_prompt='An arch',generation_mode='rag',selected_provider='openai',model_name='gpt-image-1',configuration={'_enhance':True,'_rag':True},started_at=m.now())
        db.add(job);db.commit();generation.process(db,job)
        assert job.status=='COMPLETED'
        assert seen==[[source]]
        snapshot=db.scalar(select(m.Source).where(m.Source.generation_job_id==job.id))
        assert snapshot.source_snapshot==source
        assert {'retrieval_seconds','enhancement_seconds','image_generation_seconds','total_seconds'} <= set(job.timings)

def test_empty_evidence_never_calls_image_provider(client,monkeypatch):
    user=register(client)
    monkeypatch.setattr(ingestion,'retrieve',lambda *args:[])
    def must_not_call(*args):raise AssertionError('Image provider must not run without evidence in RAG mode')
    monkeypatch.setattr(providers,'generate',must_not_call)
    with SessionLocal() as db:
        job=m.Generation(owner_id=user['id'],original_prompt='An arch',generation_mode='rag',selected_provider='openai',model_name='gpt-image-1',configuration={})
        db.add(job);db.commit();generation.process(db,job)
        assert job.status=='FAILED'
        assert 'No relevant indexed evidence' in job.error_message

