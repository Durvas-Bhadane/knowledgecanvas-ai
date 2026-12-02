"""Comprehensive tests for the Evaluation feature (paired direct vs RAG comparison and rubric rating)."""
from fastapi.testclient import TestClient
from app.main import app
from app import models as m, providers
from app.config import settings
from conftest import register

RUBRIC_CRITERIA = [
    'relevance',
    'contextual_correctness',
    'visual_quality',
    'completeness',
    'evidence_consistency'
]

def mock_providers(monkeypatch):
    monkeypatch.setattr(settings, 'image_provider', 'openai')
    monkeypatch.setattr(settings, 'image_model', 'gpt-image-1')
    monkeypatch.setattr(settings, 'llm_provider', 'google')
    monkeypatch.setattr(settings, 'llm_model', 'gemini-3.8-flash')
    monkeypatch.setattr(providers, 'check', lambda *args: None)

def test_evaluation_run_creation_and_pairing(client, mongo, monkeypatch):
    """Verifies POST /api/v1/evaluation/runs creates a paired run with direct and RAG generation jobs."""
    register(client)
    mock_providers(monkeypatch)

    kb = client.post('/api/v1/knowledge-bases', json={'name': 'Eval Geometry KB'}).json()
    kb_id = kb['id']

    prompt = "A regular octahedron with eight triangular faces and twelve edges"
    res = client.post('/api/v1/evaluation/runs', json={
        'prompt': prompt,
        'knowledge_base_id': kb_id,
        'configuration': {}
    })
    assert res.status_code == 202, res.text
    run = res.json()
    assert run['status'] == 'READY'
    assert run['prompt'] == prompt
    assert run['knowledge_base_id'] == kb_id
    assert 'direct_job_id' in run and 'rag_job_id' in run

    # Verify both jobs were created in MongoDB with QUEUED status
    direct_job = mongo.generation_jobs.find_one({'_id': run['direct_job_id']})
    rag_job = mongo.generation_jobs.find_one({'_id': run['rag_job_id']})
    assert direct_job is not None and rag_job is not None
    assert direct_job['status'] == 'QUEUED'
    assert rag_job['status'] == 'QUEUED'
    assert direct_job['generation_mode'] == 'direct'
    assert rag_job['generation_mode'] == 'rag'
    assert rag_job['knowledge_base_id'] == kb_id

def test_evaluation_run_listing_and_detail(client, mongo, monkeypatch):
    """Verifies listing evaluation runs and fetching single run with direct and RAG jobs."""
    register(client)
    mock_providers(monkeypatch)

    kb_id = client.post('/api/v1/knowledge-bases', json={'name': 'Listing KB'}).json()['id']
    create_res = client.post('/api/v1/evaluation/runs', json={
        'prompt': 'Compare pyramid architectures',
        'knowledge_base_id': kb_id,
        'configuration': {}
    })
    run_id = create_res.json()['id']

    # List runs
    list_res = client.get('/api/v1/evaluation/runs')
    assert list_res.status_code == 200
    runs = list_res.json()
    assert runs['total'] >= 1
    assert any(item['id'] == run_id for item in runs['items'])

    # Detail run
    detail_res = client.get(f'/api/v1/evaluation/runs/{run_id}')
    assert detail_res.status_code == 200
    detail = detail_res.json()
    assert detail['id'] == run_id
    assert 'direct' in detail and 'rag' in detail
    assert detail['direct']['id'] == create_res.json()['direct_job_id']
    assert detail['rag']['id'] == create_res.json()['rag_job_id']

def test_evaluation_access_control(client, mongo, monkeypatch):
    """Verifies that evaluation runs are private to their owner."""
    register(client, 'owner@example.com')
    mock_providers(monkeypatch)

    kb_id = client.post('/api/v1/knowledge-bases', json={'name': 'Private KB'}).json()['id']
    run_id = client.post('/api/v1/evaluation/runs', json={
        'prompt': 'Private evaluation prompt',
        'knowledge_base_id': kb_id,
        'configuration': {}
    }).json()['id']

    # Another user cannot view or rate the run
    with TestClient(app) as stranger:
        register(stranger, 'stranger@example.com')
        assert stranger.get(f'/api/v1/evaluation/runs/{run_id}').status_code == 404
        assert stranger.patch(f'/api/v1/evaluation/runs/{run_id}', json={'ratings': {}}).status_code == 404

def test_evaluation_rubric_rating_validation(client, mongo, monkeypatch):
    """Tests the full rubric scoring validation: incomplete jobs, invalid keys, invalid scores, and valid rating."""
    register(client)
    mock_providers(monkeypatch)

    kb_id = client.post('/api/v1/knowledge-bases', json={'name': 'Rubric KB'}).json()['id']
    run = client.post('/api/v1/evaluation/runs', json={
        'prompt': 'Evaluate sphere shading',
        'knowledge_base_id': kb_id,
        'configuration': {}
    }).json()
    run_id = run['id']

    valid_scores = {k: 4 for k in RUBRIC_CRITERIA}

    # 1. Reject rating when jobs are not completed
    incomplete_res = client.patch(f'/api/v1/evaluation/runs/{run_id}', json={
        'ratings': {
            'direct': valid_scores,
            'rag': valid_scores
        }
    })
    assert incomplete_res.status_code == 409
    assert 'Only completed image generations can be rated' in incomplete_res.text

    # Mark both jobs as COMPLETED in DB
    mongo.generation_jobs.update_many(
        {'_id': {'$in': [run['direct_job_id'], run['rag_job_id']]}},
        {'$set': {'status': 'COMPLETED'}}
    )

    # 2. Reject rating with score out of bounds (> 5)
    invalid_high = client.patch(f'/api/v1/evaluation/runs/{run_id}', json={
        'ratings': {
            'direct': {**valid_scores, 'relevance': 6},
            'rag': valid_scores
        }
    })
    assert invalid_high.status_code == 422
    assert 'rubric scores from 1 to 5' in invalid_high.text

    # 3. Reject rating with score out of bounds (< 1)
    invalid_low = client.patch(f'/api/v1/evaluation/runs/{run_id}', json={
        'ratings': {
            'direct': {**valid_scores, 'visual_quality': 0},
            'rag': valid_scores
        }
    })
    assert invalid_low.status_code == 422

    # 4. Reject unknown rubric criterion
    invalid_key = client.patch(f'/api/v1/evaluation/runs/{run_id}', json={
        'ratings': {
            'direct': {**valid_scores, 'hallucination_level': 3},
            'rag': valid_scores
        }
    })
    assert invalid_key.status_code == 422

    # 5. Successful rating with all 5 rubric criteria
    direct_ratings = {'relevance': 4, 'contextual_correctness': 3, 'visual_quality': 5, 'completeness': 4, 'evidence_consistency': 3}
    rag_ratings = {'relevance': 5, 'contextual_correctness': 5, 'visual_quality': 5, 'completeness': 5, 'evidence_consistency': 5}
    success_res = client.patch(f'/api/v1/evaluation/runs/{run_id}', json={
        'ratings': {
            'direct': direct_ratings,
            'rag': rag_ratings
        }
    })
    assert success_res.status_code == 200
    updated_run = success_res.json()
    assert updated_run['ratings']['direct'] == direct_ratings
    assert updated_run['ratings']['rag'] == rag_ratings

    # Verify persisted in GET
    persisted = client.get(f'/api/v1/evaluation/runs/{run_id}').json()
    assert persisted['ratings']['direct'] == direct_ratings
    assert persisted['ratings']['rag'] == rag_ratings
