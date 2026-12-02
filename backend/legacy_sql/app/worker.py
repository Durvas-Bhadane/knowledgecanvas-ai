"""Durable database worker. A claimed image job is never retried automatically."""
import logging
import time
from datetime import timedelta
from sqlalchemy import select, update, delete
from .db import SessionLocal
from .config import settings
from . import models as m, ingestion, generation, providers, cleanup

log = logging.getLogger(__name__)

def run_once():
    with SessionLocal() as db:
        cleanup.process(db)
        db.execute(delete(m.PromptPreview).where(m.PromptPreview.expires_at<m.now()))
        stale = m.now() - timedelta(seconds=max(settings.provider_timeout_seconds * 4, 1800))
        db.execute(update(m.Generation).where(m.Generation.status.in_(generation.ACTIVE[1:]), m.Generation.started_at < stale).values(status='FAILED', error_message='Worker lease expired. Provider may have processed the request; inspect before manually retrying.', completed_at=m.now()))
        db.execute(update(m.Document).where(m.Document.processing_status == 'PROCESSING', m.Document.started_at < stale).values(processing_status='FAILED', processing_error='Worker interrupted. Reindex to retry.'))
        db.commit()
        for model, state_field, queued, processing in ((m.Document, 'processing_status', 'QUEUED', 'PROCESSING'), (m.Generation, 'status', 'QUEUED', 'VALIDATING')):
            field = getattr(model, state_field)
            identity = db.scalar(select(model.id).where(field == queued).order_by(model.created_at).limit(1))
            if not identity: continue
            claimed = db.execute(update(model).where(model.id == identity, field == queued).values(**{state_field: processing, 'started_at': m.now()})).rowcount
            db.commit()
            if not claimed: continue
            obj = db.get(model, identity)
            if model is m.Generation: generation.process(db, obj)
            else:
                try: ingestion.process(db, obj)
                except Exception as exc:
                    db.rollback(); obj.processing_status = 'FAILED'
                    obj.processing_error = str(exc) if isinstance(exc, (providers.Unavailable, ValueError, UnicodeError)) else 'Document processing failed; check file and model configuration.'
                    db.commit()
            return True
    return False

if __name__ == '__main__':
    logging.basicConfig(level=logging.INFO)
    while True:
        try:
            if not run_once(): time.sleep(settings.worker_poll_seconds)
        except KeyboardInterrupt: break
        except Exception:
            log.error('Worker database operation failed; retrying poll without replaying claimed work.')
            time.sleep(5)
