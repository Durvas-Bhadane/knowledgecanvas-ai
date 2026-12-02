"""Deterministic provider-boundary tests, not a real LLM evaluation."""
import json
from types import SimpleNamespace
import pytest
from app import providers
from app.config import settings


def payload(**changes):
    return {'enhanced_prompt': 'A softly lit cube with six square faces.', 'visual_elements': ['cube'],
            'composition': 'Centered', 'lighting': 'Soft', 'style': 'Educational',
            'grounded_details': ['Six square faces'], 'source_ids': ['chunk-one'], 'warnings': [], **changes}


def boundary(monkeypatch, data, finish='stop'):
    calls = []
    def create(**kwargs):
        calls.append(kwargs)
        return SimpleNamespace(choices=[SimpleNamespace(finish_reason=finish, message=SimpleNamespace(content=json.dumps(data), refusal=None))])
    monkeypatch.setattr(providers, 'check', lambda *args: None)
    monkeypatch.setattr(providers, 'client', lambda *args: SimpleNamespace(chat=SimpleNamespace(completions=SimpleNamespace(create=create))))
    return calls


SOURCES = [{'chunk_id': 'chunk-one', 'text': 'A cube has six square faces.', 'metadata': {'page': 1}}]


def test_structured_prompt_cites_only_actual_evidence(monkeypatch):
    calls = boundary(monkeypatch, payload())
    result = providers.enhance_structured('Illustrate a cube', SOURCES)
    assert result['source_ids'] == ['chunk-one']
    assert len(calls) == 1
    evidence = json.loads(calls[0]['messages'][1]['content'])['retrieved_evidence']
    assert evidence[0]['text'] == SOURCES[0]['text']
    assert calls[0]['max_completion_tokens'] == 3000


@pytest.mark.parametrize('data,finish', [(payload(source_ids=['invented']), 'stop'),
    (payload(source_ids=[]), 'stop'), (payload(extra='not permitted'), 'stop'),
    (payload(), 'length'), (payload(visual_elements='not a list'), 'stop')])
def test_invalid_or_unretrieved_output_rejected_without_retry(monkeypatch, data, finish):
    calls = boundary(monkeypatch, data, finish)
    with pytest.raises(providers.Unavailable):
        providers.enhance_structured('Draw a cube', SOURCES)
    assert len(calls) == 1


def test_direct_prompt_has_explicit_grounding_warning(monkeypatch):
    boundary(monkeypatch, payload(source_ids=[], grounded_details=[]))
    result = providers.enhance_structured('Draw a cube', [])
    assert any('not knowledge-grounded' in warning for warning in result['warnings'])


def test_context_budget_preserves_valid_json_and_ids(monkeypatch):
    monkeypatch.setattr(settings, 'context_budget', 160)
    evidence = providers.bounded_evidence([{'chunk_id': 'x', 'text': '"\\' * 1000, 'metadata': {}}])
    assert len(json.dumps(evidence, ensure_ascii=False)) <= 160
    assert evidence[0]['chunk_id'] == 'x'
