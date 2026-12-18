import logging
from app.tasks.celery_app import celery_app
from app.core.database import SessionLocal
from app.pipeline.pipeline_runner import run_document_scan_pipeline

logger = logging.getLogger(__name__)

@celery_app.task(name="tasks.process_document_pipeline")
def process_document_pipeline_task(document_id: int):
    db = SessionLocal()
    try:
        doc = run_document_scan_pipeline(db, document_id)
        return {"status": "SUCCESS", "document_id": document_id, "doc_status": doc.status.value}
    except Exception as e:
        logger.error(f"Error in document pipeline task for doc {document_id}: {str(e)}")
        return {"status": "FAILED", "document_id": document_id, "error": str(e)}
    finally:
        db.close()

def dispatch_document_scan(db, document_id: int, async_mode: bool = False):
    """
    Dispatches document scan. If async_mode is requested and Celery is connected, sends to Celery.
    Otherwise executes synchronously for instant dev/test responsiveness.
    """
    if async_mode:
        try:
            return process_document_pipeline_task.delay(document_id)
        except Exception:
            # Fallback to direct synchronous execution
            return run_document_scan_pipeline(db, document_id)
    else:
        return run_document_scan_pipeline(db, document_id)
