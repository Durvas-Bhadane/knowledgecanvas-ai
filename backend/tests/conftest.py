"""Integration fixtures use a new MongoDB database; never clear application data."""
import os,re,uuid
import pytest

TEST_DATABASE='knowledgecanvas_test_'+uuid.uuid4().hex
os.environ['MONGODB_URI']='mongodb://127.0.0.1:27017'
os.environ['MONGODB_DATABASE']=TEST_DATABASE
os.environ['ALLOW_PAID_PROVIDERS']='false'
os.environ['IMAGE_PROVIDER']='disabled'
os.environ['LLM_PROVIDER']='disabled'
os.environ['TRANSCRIPTION_PROVIDER']='disabled'
os.environ['GOOGLE_API_KEY']=''
os.environ['STORAGE_PROVIDER']='local'
os.environ['FRONTEND_URL']='http://localhost:5173'

from fastapi.testclient import TestClient
from app.main import app,buckets
from app.db import database,initialize
from app.config import settings

@pytest.fixture(scope='session',autouse=True)
def isolated_database():
    db=initialize()
    assert db.name==TEST_DATABASE and re.fullmatch(r'knowledgecanvas_test_[a-f0-9]{32}',db.name)
    yield db
    db.client.drop_database(db.name)

@pytest.fixture(autouse=True)
def reset(isolated_database,tmp_path):
    db=isolated_database
    assert db.name==TEST_DATABASE
    for name in db.list_collection_names():
        if name!='schema_versions':db[name].delete_many({})
    buckets.clear();settings.storage_root=tmp_path/'storage'
    yield

@pytest.fixture
def mongo(isolated_database):return isolated_database

@pytest.fixture
def client():
    with TestClient(app) as client:yield client

def register(client,email='first@example.com'):
    result=client.post('/api/v1/auth/register',json={'name':'Test User','email':email,'password':'correct-horse-123'})
    assert result.status_code==201,result.text
    return result.json()
