"""Storage safety and S3 boundary tests; these are not live bucket tests."""
import io
import pytest
from app import storage
from app.config import settings


def test_local_roundtrip_and_traversal(tmp_path, monkeypatch):
    monkeypatch.setattr(settings, 'storage_provider', 'local')
    monkeypatch.setattr(settings, 'storage_root', tmp_path)
    key = storage.save(b'private document', '.txt')
    assert storage.read(key) == b'private document'
    for bad in ('../secret.txt', '/etc/passwd', 'C:\\secret.txt', key + '/../x', ''):
        with pytest.raises(ValueError):
            storage.read(bad)
    storage.remove(key)
    assert not storage.path(key).exists()


def test_s3_roundtrip_uses_private_objects_and_closes_body(monkeypatch):
    monkeypatch.setattr(settings, 'storage_provider', 's3')
    monkeypatch.setattr(settings, 'storage_bucket', 'test-bucket')
    objects = {}
    reads = []

    class Boundary:
        def put_object(self, **kwargs):
            assert kwargs['Bucket'] == 'test-bucket'
            assert 'ACL' not in kwargs
            assert kwargs['ContentType'] == 'text/plain'
            objects[kwargs['Key']] = kwargs['Body']

        def get_object(self, **kwargs):
            data = objects[kwargs['Key']]
            body = io.BytesIO(data)
            reads.append(body)
            return {'Body': body, 'ContentLength': len(data)}

        def delete_object(self, **kwargs):
            objects.pop(kwargs['Key'], None)

    monkeypatch.setattr(storage, 's3', lambda: Boundary())
    key = storage.save(b'private object', '.txt')
    assert storage.read(key) == b'private object'
    assert reads[0].closed
    storage.remove(key)
    assert not objects


def test_s3_rejects_oversized_response_and_closes_stream(monkeypatch):
    monkeypatch.setattr(settings, 'storage_provider', 's3')
    body = io.BytesIO(b'not actually huge')

    class Boundary:
        def get_object(self, **kwargs):
            return {'Body': body, 'ContentLength': 1000 * 1024 * 1024}

    monkeypatch.setattr(storage, 's3', lambda: Boundary())
    with pytest.raises(ValueError, match='size'):
        storage.read('0' * 32 + '.png')
    assert body.closed


def test_missing_bucket_does_not_call_network(monkeypatch):
    monkeypatch.setattr(settings, 'storage_provider', 's3')
    monkeypatch.setattr(settings, 'storage_bucket', '')
    assert storage.status()['available'] is False
    with pytest.raises(ValueError, match='STORAGE_BUCKET'):
        storage.save(b'private', '.txt')
