"""Opt-in integration against real MongoDB/model/provider services.

No provider mocks. Creates isolated disposable data; never truncates a database.
Default verifies indexing/retrieval only. --generate also incurs configured
inference; hosted calls additionally require --authorize-provider-costs.
"""
import argparse
import json
import mimetypes
import time
import uuid
from pathlib import Path
import httpx

p = argparse.ArgumentParser()
p.add_argument('--url', default='http://127.0.0.1:8001')
p.add_argument('--generate', action='store_true')
p.add_argument('--audio', type=Path)
p.add_argument('--authorize-provider-costs', action='store_true')
p.add_argument('--timeout', type=int, default=600)
p.add_argument('--output', type=Path, default=Path('docs/evidence/live-stack.json'))
args = p.parse_args()
evidence = {'scope': 'Real configured services; no mocks', 'checks': [], 'passed': False}
registered = False

with httpx.Client(base_url=args.url, timeout=args.timeout) as client:
    def call(method, path, **kwargs):
        response = client.request(method, '/api/v1' + path, **kwargs)
        response.raise_for_status()
        return response.json() if response.content else None

    def poll(path, field, desired):
        end = time.monotonic() + args.timeout
        while time.monotonic() < end:
            value = call('GET', path)
            if value[field] == desired:
                return value
            if value[field] == 'FAILED':
                raise RuntimeError(value.get('processing_error') or value.get('error_message'))
            time.sleep(1)
        raise TimeoutError(f'{path} did not reach {desired}')

    try:
        ready = client.get('/ready')
        ready.raise_for_status()
        if ready.json().get('database') != 'mongodb':
            raise RuntimeError('Real integration requires MongoDB; no in-memory fallback is accepted.')
        call('POST', '/auth/register', json={'name': 'Live integration',
             'email': f'live-{uuid.uuid4().hex}@example.com', 'password': uuid.uuid4().hex + '-Live1!'})
        registered = True
        providers = {x['kind']: x for x in call('GET', '/models/status')['providers']}
        requested = (['llm', 'image'] if args.generate else []) + (['transcription'] if args.audio else [])
        for kind in requested:
            if not providers[kind]['available']:
                raise RuntimeError(providers[kind]['reason'])
            if providers[kind]['provider'] in ('openai', 'google') and not args.authorize_provider_costs:
                raise RuntimeError('Paid inference requires --authorize-provider-costs.')
        kb = call('POST', '/knowledge-bases', json={'name': 'Live geometry integration'})
        doc = call('POST', f"/knowledge-bases/{kb['id']}/documents", files={'file':
            ('geometry.md', b'# Cube\nA cube has six square faces, twelve edges, and eight vertices.', 'text/markdown')})
        doc = poll(f"/documents/{doc['id']}", 'processing_status', 'INDEXED')
        assert doc['chunk_count'] > 0
        evidence['checks'].append('Document extracted, embedded, persisted and indexed')
        prompt = 'Illustrate a cube with its six square faces.'
        sources = call('POST', '/retrieval/search', json={'knowledge_base_id': kb['id'], 'query': prompt})['sources']
        assert sources and all(s['document_id'] == doc['id'] for s in sources)
        evidence['checks'].append('Actual cosine search of MongoDB persisted embeddings returns uploaded document chunks')
        if args.audio:
            with args.audio.open('rb') as audio:
                transcript = call('POST', '/transcription', files={'file':
                    (args.audio.name, audio, mimetypes.guess_type(args.audio.name)[0] or 'application/octet-stream')})
            assert transcript['text'].strip()
            evidence['checks'].append('Real audio transcription returned nonempty text (accuracy requires listening)')
        if args.generate:
            preview = call('POST', '/prompts/enhance', json={'prompt': prompt, 'knowledge_base_id': kb['id'], 'rag': True})
            assert preview['enhanced_prompt'] and preview['sources']
            evidence['checks'].append('Actual LLM response validated with retrieved evidence')
            job = call('POST', '/generations', json={'prompt': prompt, 'knowledge_base_id': kb['id'], 'rag': True,
                       'enhanced_prompt': preview['enhanced_prompt'], 'preview_id': preview['preview_id'], 'configuration': {}})
            job = poll(f"/generations/{job['id']}", 'status', 'COMPLETED')
            assert job['images'] and job['sources']
            image = client.get('/api/v1/images/' + job['images'][0]['id'])
            image.raise_for_status()
            assert image.content.startswith(b'\x89PNG')
            assert call('GET', '/gallery')['total'] >= 1
            assert call('GET', '/generations/' + job['id'])['status'] == 'COMPLETED'
            evidence['checks'].append('Real generated PNG stored, authorized download, gallery and revisitable history')
        evidence['passed'] = True
    except Exception as exc:
        # Response bodies and credentials are deliberately omitted from the report.
        evidence['error'] = str(exc).split('\n')[0][:500]
        raise
    finally:
        if registered:
            try:
                call('DELETE', '/users/me')
                evidence['cleanup'] = 'Disposable account deleted; storage deletion is durable/retried.'
            except Exception:
                evidence['cleanup'] = 'Account retained because an operation is active or cleanup failed; inspect before deleting.'
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(json.dumps(evidence, indent=2), encoding='utf-8')
        print(json.dumps(evidence, indent=2))
