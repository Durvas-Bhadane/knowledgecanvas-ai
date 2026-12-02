"""Idempotent, durable deletion for MongoDB standalone (no multi-document transactions)."""
from datetime import timedelta
from pymongo import ReturnDocument
from . import models as m,storage

def queue(db,keys):
    for key in keys:
        db.storage_deletions.update_one({'storage_key':key},{'$setOnInsert':m.entity(storage_key=key,attempts=0,error_message=None,next_attempt_at=m.now())},upsert=True)

def request_delete(db,collection,identity):
    db.deletion_tasks.update_one({'resource_type':collection,'resource_id':identity},{'$setOnInsert':m.entity(resource_type=collection,resource_id=identity,attempts=0,error_message=None)},upsert=True)
    db[collection].update_one({'_id':identity},{'$set':{'deleting':True}})
    process_deletions(db)
    process(db)

def erase(db,collection,identity):
    obj=db[collection].find_one({'_id':identity})
    if not obj:return
    if collection=='users':
        for kb in list(db.knowledge_bases.find({'owner_id':identity})):erase(db,'knowledge_bases',kb['id'])
        for job in list(db.generation_jobs.find({'owner_id':identity})):erase(db,'generation_jobs',job['id'])
        for name in ('sessions','prompt_previews','evaluation_runs','favorites'):db[name].delete_many({'owner_id':identity})
        db.audit_events.update_many({'actor_id':identity},{'$set':{'actor_id':None}})
    elif collection=='knowledge_bases':
        for doc in list(db.documents.find({'knowledge_base_id':identity})):erase(db,'documents',doc['id'])
        db.generation_jobs.update_many({'knowledge_base_id':identity},{'$set':{'knowledge_base_id':None}})
        db.evaluation_runs.update_many({'knowledge_base_id':identity},{'$set':{'knowledge_base_id':None}})
        db.prompt_previews.delete_many({'knowledge_base_id':identity})
    elif collection=='documents':
        queue(db,[obj['storage_key']])
        db.document_chunks.delete_many({'document_id':identity})
        db.retrieved_sources.update_many({'document_id':identity},{'$set':{'document_id':None,'chunk_id':None}})
    elif collection=='generation_jobs':
        for image in list(db.generated_images.find({'generation_job_id':identity})):
            queue(db,[image['storage_key']]);db.favorites.delete_many({'generated_image_id':image['id']})
        db.generated_images.delete_many({'generation_job_id':identity})
        db.retrieved_sources.delete_many({'generation_job_id':identity})
        for field in ('direct_job_id','rag_job_id'):db.evaluation_runs.update_many({field:identity},{'$set':{field:None}})
    db[collection].delete_one({'_id':identity})

def process_deletions(db):
    for task in list(db.deletion_tasks.find().limit(20)):
        try:
            erase(db,task['resource_type'],task['resource_id'])
            db.deletion_tasks.delete_one({'_id':task['_id']})
        except Exception:
            db.deletion_tasks.update_one({'_id':task['_id']},{'$inc':{'attempts':1},'$set':{'error_message':'Deletion incomplete; worker will retry.'}})

def process(db):
    records=list(db.storage_deletions.find({'next_attempt_at':{'$lte':m.now()}}).limit(20))
    for item in records:
        # Queue insertion precedes metadata removal; never remove referenced objects.
        key=item['storage_key']
        if db.documents.find_one({'storage_key':key}) or db.generated_images.find_one({'storage_key':key}):continue
        try:
            storage.remove(key);db.storage_deletions.delete_one({'_id':item['_id']})
        except Exception:
            attempts=item['attempts']+1
            db.storage_deletions.update_one({'_id':item['_id']},{'$set':{'attempts':attempts,'error_message':'Storage deletion failed; queued for retry.','next_attempt_at':m.now()+timedelta(seconds=min(3600,30*2**min(attempts,7)))}})
    return bool(records)
