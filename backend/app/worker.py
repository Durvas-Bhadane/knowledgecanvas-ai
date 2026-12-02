"""MongoDB durable worker with atomic claims and no automatic image retries."""
import logging,time,uuid
from datetime import timedelta
from pymongo import ReturnDocument
from .db import database,initialize
from .config import settings
from . import models as m,ingestion,generation,providers,cleanup

log=logging.getLogger(__name__)

def run_once(db=None):
    db=database() if db is None else db
    cleanup.process_deletions(db);cleanup.process(db)
    stale=m.now()-timedelta(seconds=max(settings.provider_timeout_seconds*4,1800))
    # A standalone MongoDB setup has no cross-collection transactions. An
    # interrupted evaluation setup must terminate, never auto-dispatch paid work.
    interrupted=list(db.generation_jobs.find({'status':'PREPARING','created_at':{'$lt':stale}}, {'id':1}))
    if interrupted:
        identities=[job['id'] for job in interrupted]
        db.generation_jobs.update_many({'_id':{'$in':identities},'status':'PREPARING'},{'$set':{'status':'FAILED','error_message':'Evaluation setup interrupted. Create a new comparison to retry.','completed_at':m.now()}})
        db.evaluation_runs.update_many({'$or':[{'direct_job_id':{'$in':identities}},{'rag_job_id':{'$in':identities}}]},{'$set':{'status':'FAILED'}})
    db.generation_jobs.update_many({'status':{'$in':m.ACTIVE[1:]},'started_at':{'$lt':stale}},{'$set':{'status':'FAILED','error_message':'Worker lease expired. Provider may have processed the request; inspect before retrying.','completed_at':m.now()}})
    db.documents.update_many({'processing_status':'PROCESSING','started_at':{'$lt':stale}},{'$set':{'processing_status':'FAILED','processing_error':'Worker interrupted. Reindex to retry.'}})
    # Reclaim image rows left by a process killed between staging and completion.
    for failed in db.generation_jobs.find({'status':'FAILED'}, {'id':1}):
        images=list(db.generated_images.find({'generation_job_id':failed['id']}))
        if images:
            cleanup.queue(db,[image['storage_key'] for image in images])
            ids=[image['id'] for image in images]
            db.favorites.delete_many({'generated_image_id':{'$in':ids}})
            db.generated_images.delete_many({'_id':{'$in':ids}})
    for collection,state_field,processing in (('documents','processing_status','PROCESSING'),('generation_jobs','status','VALIDATING')):
        obj=db[collection].find_one_and_update({state_field:'QUEUED','deleting':{'$ne':True}},{'$set':{state_field:processing,'started_at':m.now(),'lease_token':str(uuid.uuid4())}},sort=[('created_at',1)],return_document=ReturnDocument.AFTER)
        if not obj:continue
        if collection=='generation_jobs':generation.process(db,obj)
        else:
            try:ingestion.process(db,obj)
            except Exception as exc:
                error=str(exc) if isinstance(exc,(providers.Unavailable,ValueError,UnicodeError)) else 'Document processing failed; check file and model configuration.'
                db.documents.update_one({'_id':obj['id'],'lease_token':obj['lease_token']},{'$set':{'processing_status':'FAILED','processing_error':error}})
        return True
    return False

if __name__=='__main__':
    logging.basicConfig(level=logging.INFO);initialize()
    while True:
        try:
            if not run_once():time.sleep(settings.worker_poll_seconds)
        except KeyboardInterrupt:break
        except Exception:
            log.error('Worker database operation failed; retrying poll without replaying claimed work.');time.sleep(5)
