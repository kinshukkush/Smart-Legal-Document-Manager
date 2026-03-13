"""
notification_service.py
-----------------------
Handles smart notifications triggered after a new version is saved.

Notifications run as FastAPI BackgroundTasks so the HTTP response
is returned to the caller immediately — the user never waits.

Workflow:
  1. Compare new version content with previous version content.
  2. If the difference exceeds the threshold, create a Notification record
     in MongoDB AND log the event to stdout.
  3. Otherwise, log a brief info message only.
"""

import logging
from datetime import datetime, timezone

from app.database import notifications_collection
from app.services.diff_service import is_significantly_different

logger = logging.getLogger("notification_service")
logging.basicConfig(level=logging.INFO, format="%(asctime)s | %(levelname)s | %(message)s")


async def notify_on_significant_change(
    document_id: str,
    old_content: str,
    new_content: str,
    version_number: int,
) -> None:
    """
    Background task: compare versions and emit a notification if content
    has changed significantly.

    This function is designed to be called via FastAPI BackgroundTasks and
    is therefore fully async. Errors inside this function are caught to
    prevent them from silently killing the background worker.

    Parameters
    ----------
    document_id    : MongoDB ObjectId string of the parent document.
    old_content    : Content of the previous version.
    new_content    : Content of the newly saved version.
    version_number : The version number that was just created.
    """
    try:
        significant = is_significantly_different(old_content, new_content)

        if significant:
            message = (
                f"Document [{document_id}] — Version {version_number} has significant changes "
                f"compared to the previous version."
            )
            logger.info("[NOTIFICATION] %s", message)

            # Persist notification to MongoDB
            notification_doc = {
                "document_id": document_id,
                "message": message,
                "created_at": datetime.now(timezone.utc),
            }
            await notifications_collection.insert_one(notification_doc)
            logger.info("[NOTIFICATION] Saved to database for document_id=%s", document_id)
        else:
            logger.info(
                "[INFO] Document [%s] — Version %s has minor changes; no notification triggered.",
                document_id,
                version_number,
            )

    except Exception as exc:
        # Never let background task errors propagate silently
        logger.error(
            "[ERROR] Notification task failed for document_id=%s: %s",
            document_id,
            exc,
        )
