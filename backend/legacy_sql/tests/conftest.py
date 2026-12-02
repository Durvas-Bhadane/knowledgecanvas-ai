import os
import tempfile
from pathlib import Path
import pytest

test_root=Path(tempfile.mkdtemp(prefix='knowledgecanvas-tests-'))
os.environ['DATABASE_URL']='sqlite:///'+str(test_root/'test.db')
os.environ['STORAGE_ROOT']=str(test_root/'storage')
os.environ['ALLOW_PAID_PROVIDERS']='false'
os.environ['IMAGE_PROVIDER']='disabled'
os.environ['LLM_PROVIDER']='disabled'
os.environ['TRANSCRIPTION_PROVIDER']='disabled'

from fastapi.testclient import TestClient
from app.main import app,buckets
from app.db import Base,engine
from app.config import settings

@pytest.fixture(autouse=True)
def reset():
    Base.metadata.drop_all(engine);Base.metadata.create_all(engine);buckets.clear()
    # Each test owns its storage directory as well as its database schema.
    import uuid
    settings.storage_root=test_root/('storage-'+uuid.uuid4().hex)
    yield

@pytest.fixture
def client():
    with TestClient(app) as client:yield client

def register(client,email='first@example.com'):
    result=client.post('/api/v1/auth/register',json={'name':'Test User','email':email,'password':'correct-horse-123'})
    assert result.status_code==201,result.text
    return result.json()
