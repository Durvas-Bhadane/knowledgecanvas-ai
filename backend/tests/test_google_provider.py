"""Google SDK boundary tests. No network inference and no claim of real AI output."""
import json
from contextlib import contextmanager
from types import SimpleNamespace as NS
import pytest
import httpx
from app import google_provider as google, providers
from app.config import settings


def boundary(monkeypatch, response=None, error=None):
    calls = []
    def generate_content(**kwargs):
        calls.append(kwargs)
        if error:
            raise error
        return response
    @contextmanager
    def client():
        yield NS(models=NS(generate_content=generate_content))
    monkeypatch.setattr(google, 'client', client)
    return calls


def test_json_schema_and_validation(monkeypatch):
    data = dict(enhanced_prompt='A blue cube on a table.', visual_elements=['cube'],
                composition='Centered', lighting='Soft', style='Photo',
                grounded_details=[], source_ids=[], warnings=[])
    calls = boundary(monkeypatch, NS(text=json.dumps(data), candidates=[NS(finish_reason='STOP')]))
    assert google.structured('Cube', [], providers.EnhancedPrompt) == data
    assert len(calls) == 1
    assert calls[0]['config'].response_json_schema['additionalProperties'] is False
    assert calls[0]['config'].response_schema is None


def test_quota_failure_is_redacted_and_not_retried(monkeypatch):
    class QuotaError(Exception):
        code = 429
    calls = boundary(monkeypatch, error=QuotaError('private-key-and-prompt'))
    with pytest.raises(providers.Unavailable, match='quota') as exc:
        google.structured('Cube', [], providers.EnhancedPrompt)
    assert 'private-key' not in str(exc.value)
    assert len(calls) == 1


def test_no_image_is_failure_and_aspect_ratio_is_sent(monkeypatch):
    calls = boundary(monkeypatch, NS(candidates=[]))
    with pytest.raises(providers.Unavailable, match='no image'):
        google.generate('Cube', 'test-model', {'size':'1536x1024'})
    assert calls[0]['config'].image_config.aspect_ratio == '3:2'


def test_google_rejects_unsupported_image_options():
    with pytest.raises(ValueError):
        providers.validate_configuration('google', {'seed':42})
    with pytest.raises(ValueError):
        providers.validate_configuration('google', {'n':2})


def test_silence_is_not_invented_transcription(monkeypatch, tmp_path):
    audio = tmp_path/'silence.wav'
    audio.write_bytes(b'boundary audio bytes')
    calls = boundary(monkeypatch, NS(text='{"text":"","language":""}', candidates=[NS(finish_reason='STOP')]))
    with pytest.raises(providers.Unavailable, match='No audible speech'):
        google.transcribe(str(audio))
    assert len(calls) == 1


def test_image_bytes_come_from_sdk_response(monkeypatch):
    boundary(monkeypatch, NS(candidates=[NS(content=NS(parts=[NS(inline_data=NS(mime_type='image/png',data=b'boundary-image'))]))]))
    assert google.generate('Cube', 'test-model', {}) == [b'boundary-image']


@pytest.mark.parametrize('code,expected', [('502','HTTP 502'), (503,'temporarily unavailable'), (504,'HTTP 504'), (418,'HTTP 418')])
def test_service_status_is_preserved_without_sensitive_details(code,expected,caplog):
    error=RuntimeError('secret-request-data');error.code=code
    with pytest.raises(providers.Unavailable,match=expected) as caught:
        google.fail(error)
    assert 'secret-request-data' not in str(caught.value)+caplog.text


def test_transport_timeout_is_distinct_from_connection_failure():
    for error,expected in [(httpx.ReadTimeout('secret'),'timed out'),(httpx.ConnectError('secret'),'communicate')]:
        with pytest.raises(providers.Unavailable,match=expected):
            google.fail(error)


def test_zero_quota_explains_account_requirement_without_echoing_sdk_message():
    error=RuntimeError('private data');error.code=429
    error.message='Quota exceeded for metric: generate_content_free_tier_requests, limit: 0, model: private-model'
    with pytest.raises(providers.Unavailable,match='quota limit of 0') as caught:
        google.fail(error)
    assert 'private-model' not in str(caught.value)
