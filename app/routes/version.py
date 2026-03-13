"""
routes/version.py
-----------------
Version management routes.

Endpoints:
  POST   /versions/{doc_id}          — Upload a new version for a document
  GET    /versions/{doc_id}          — List all versions of a document
  GET    /versions/{doc_id}/{ver_no} — Get a specific version by version number
  DELETE /versions/{version_id}      — Soft-delete a single version
"""

from bson import ObjectId
from bson.errors import InvalidId
from fastapi import APIRouter, BackgroundTasks, HTTPException, status

from app.database import documents_collection, versions_collection
from app.schemas import (
    VersionCreate,
    VersionResponse,
    VersionListResponse,
    MessageResponse,
)
from app.services.notification_service import notify_on_significant_change
from app.utils.time import utc_now

router = APIRouter(prefix="/versions", tags=["Versions"])


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _ver_to_response(v: dict) -> VersionResponse:
    return VersionResponse(
        id=str(v["_id"]),
        document_id=v["document_id"],
        version_number=v["version_number"],
        content=v["content"],
        created_by=v["created_by"],
        created_at=v["created_at"],
        deleted=v.get("deleted", False),
    )


def _valid_object_id(raw_id: str) -> ObjectId:
    try:
        return ObjectId(raw_id)
    except (InvalidId, TypeError):
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=f"'{raw_id}' is not a valid ID.",
        )


# ---------------------------------------------------------------------------
# Routes
# ---------------------------------------------------------------------------

@router.post(
    "/{doc_id}",
    response_model=VersionResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Upload a new version for an existing document",
)
async def create_version(
    doc_id: str,
    payload: VersionCreate,
    background_tasks: BackgroundTasks,
) -> VersionResponse:
    """
    Create a new version of the document.

    - Old content is **never overwritten**.
    - Version number auto-increments from the latest existing version.
    - A background notification is triggered if new content differs significantly.
    """
    oid = _valid_object_id(doc_id)

    # Verify parent document exists and is active
    doc = await documents_collection.find_one({"_id": oid, "deleted": False})
    if not doc:
        raise HTTPException(status_code=404, detail=f"Document '{doc_id}' not found or deleted.")

    # Find the latest version to determine next version number and previous content
    latest_version = await versions_collection.find_one(
        {"document_id": doc_id, "deleted": False},
        sort=[("version_number", -1)],
    )

    previous_content: str = latest_version["content"] if latest_version else ""
    next_version_number: int = (latest_version["version_number"] + 1) if latest_version else 1

    # --- Crash-safe version insert ---
    try:
        version_dict = {
            "document_id": doc_id,
            "content": payload.content,
            "version_number": next_version_number,
            "created_by": payload.created_by,
            "created_at": utc_now(),
            "deleted": False,
        }
        result = await versions_collection.insert_one(version_dict)
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to save new version: {exc}",
        )

    # Trigger smart notification in background (user does NOT wait)
    background_tasks.add_task(
        notify_on_significant_change,
        document_id=doc_id,
        old_content=previous_content,
        new_content=payload.content,
        version_number=next_version_number,
    )

    saved = await versions_collection.find_one({"_id": result.inserted_id})
    return _ver_to_response(saved)


@router.get(
    "/{doc_id}",
    response_model=VersionListResponse,
    summary="List all versions of a document",
)
async def list_versions(doc_id: str) -> VersionListResponse:
    """Return all non-deleted versions for a document, ordered oldest to newest."""
    _valid_object_id(doc_id)  # validate format

    cursor = versions_collection.find(
        {"document_id": doc_id, "deleted": False},
        sort=[("version_number", 1)],
    )
    versions = await cursor.to_list(length=None)
    return VersionListResponse(
        versions=[_ver_to_response(v) for v in versions],
        total=len(versions),
    )


@router.get(
    "/{doc_id}/{version_number}",
    response_model=VersionResponse,
    summary="Retrieve a specific version by its version number",
)
async def get_version(doc_id: str, version_number: int) -> VersionResponse:
    """Fetch a single version by document ID and version number."""
    _valid_object_id(doc_id)

    ver = await versions_collection.find_one(
        {"document_id": doc_id, "version_number": version_number, "deleted": False}
    )
    if not ver:
        raise HTTPException(
            status_code=404,
            detail=f"Version {version_number} for document '{doc_id}' not found.",
        )
    return _ver_to_response(ver)


@router.delete(
    "/{version_id}",
    response_model=MessageResponse,
    summary="Soft-delete a single version",
)
async def soft_delete_version(version_id: str) -> MessageResponse:
    """
    Soft-delete a version record. The **parent document is not affected**.

    Use this to retire outdated drafts while keeping the document active.
    """
    oid = _valid_object_id(version_id)
    result = await versions_collection.update_one(
        {"_id": oid, "deleted": False},
        {"$set": {"deleted": True}},
    )
    if result.matched_count == 0:
        raise HTTPException(
            status_code=404,
            detail=f"Version '{version_id}' not found or already deleted.",
        )
    return MessageResponse(
        message="Version soft-deleted.",
        detail="Parent document is unaffected.",
    )
