"""Private local/S3 storage. Object keys are generated here, never user paths."""
import mimetypes
import re
import uuid
from pathlib import Path
from .config import settings


def validate_key(key: str) -> str:
    if not re.fullmatch(r'[a-f0-9]{32}\.[a-z0-9]{1,8}', key):
        raise ValueError('Invalid storage key')
    return key


def path(key: str) -> Path:
    validate_key(key)
    root = settings.storage_root.resolve()
    result = (root / key).resolve()
    if not result.is_relative_to(root):
        raise ValueError('Invalid storage key')
    return result


def s3():
    if not settings.storage_bucket:
        raise ValueError('S3 storage requires STORAGE_BUCKET.')
    if not settings.storage_access_key or not settings.storage_secret_key:
        raise ValueError('S3 storage requires backend STORAGE_ACCESS_KEY and STORAGE_SECRET_KEY.')
    import boto3
    from botocore.config import Config
    return boto3.client('s3', endpoint_url=settings.storage_endpoint_url or None,
                        region_name=settings.storage_region,
                        aws_access_key_id=settings.storage_access_key,
                        aws_secret_access_key=settings.storage_secret_key,
                        config=Config(connect_timeout=5, read_timeout=30,
                                      retries={'total_max_attempts': 2, 'mode': 'standard'}))


def provider() -> str:
    if settings.storage_provider not in ('local', 's3'):
        raise ValueError('STORAGE_PROVIDER must be local or s3.')
    return settings.storage_provider


def save(data: bytes, suffix: str) -> str:
    key = validate_key(uuid.uuid4().hex + suffix)
    if provider() == 's3':
        s3().put_object(Bucket=settings.storage_bucket, Key=key, Body=data,
                        ContentType=mimetypes.guess_type(key)[0] or 'application/octet-stream')
    else:
        destination = path(key)
        destination.parent.mkdir(parents=True, exist_ok=True)
        with destination.open('xb') as output:
            output.write(data)
    return key


def read(key: str) -> bytes:
    validate_key(key)
    limit = max(settings.max_upload_mb, 30) * 1024 * 1024
    if provider() == 's3':
        response = s3().get_object(Bucket=settings.storage_bucket, Key=key)
        body = response['Body']
        try:
            if response.get('ContentLength', 0) > limit:
                raise ValueError('Stored object exceeds permitted size.')
            data = body.read(limit + 1)
        finally:
            body.close()
    else:
        with path(key).open('rb') as source:
            data = source.read(limit + 1)
    if len(data) > limit:
        raise ValueError('Stored object exceeds permitted size.')
    return data


def remove(key: str):
    validate_key(key)
    if provider() == 's3':
        s3().delete_object(Bucket=settings.storage_bucket, Key=key)
    else:
        path(key).unlink(missing_ok=True)


def status() -> dict:
    try:
        kind = provider()
        if kind == 's3':
            s3()
            reason = 'Configured; bucket access has not been verified.'
        else:
            reason = 'Local private storage; write access is checked during upload.'
        return {'kind': 'storage', 'provider': kind, 'model': None, 'available': True, 'reason': reason}
    except (ValueError, ImportError) as exc:
        return {'kind': 'storage', 'provider': settings.storage_provider, 'model': None,
                'available': False, 'reason': str(exc)}
