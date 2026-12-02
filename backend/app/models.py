"""MongoDB document factories. UUID public IDs are also native MongoDB _id keys."""
from datetime import datetime, timezone
import uuid

def now():return datetime.now(timezone.utc).replace(tzinfo=None)
def entity(**fields):
    identity=str(uuid.uuid4())
    return {'_id':identity,'id':identity,'created_at':now(),**fields}

ACTIVE=('QUEUED','VALIDATING','RETRIEVING_CONTEXT','ENHANCING_PROMPT','GENERATING_IMAGE','STORING_RESULT')
