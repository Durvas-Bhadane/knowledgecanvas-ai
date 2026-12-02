"""Deleting a DB resource queues object deletion in the same transaction."""
from datetime import timedelta
from sqlalchemy import select
from . import models as m, storage

def queue(db, keys):
    for key in keys:db.add(m.StorageDeletion(storage_key=key))

def process(db):
    records=list(db.scalars(select(m.StorageDeletion).where(m.StorageDeletion.next_attempt_at<=m.now()).limit(20)))
    for item in records:
        try:
            storage.remove(item.storage_key)
            db.delete(item)
        except Exception:
            item.attempts+=1
            item.error_message='Storage deletion failed; queued for retry. Check storage connectivity and permissions.'
            item.next_attempt_at=m.now()+timedelta(seconds=min(3600,30*2**min(item.attempts,7)))
    db.commit()
    return bool(records)
