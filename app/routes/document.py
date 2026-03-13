"""
routes/document.py
------------------
CRUD routes for legal documents.

Endpoints:
  POST   /documents/              — Create new document (+ first version)
  GET    /documents/              — List all active documents
  GET    /documents/{doc_id}      — Retrieve a single document
  DELETE /documents/{doc_id}      — Soft-delete a document
  DELETE /documents/{doc_id}/hard — Hard-delete document + all its versions
"""

from bson import ObjectId
from bson.errors import InvalidId
from fastapi import APIRouter, HTTPException, status

from app.database import documents_collection, versions_collection
from app.schemas import (
    DocumentCreate,
    DocumentResponse,
    DocumentListResponse,
    MessageResponse,
)
from app.utils.time import utc_now

router = APIRouter(prefix="/documents", tags=["Documents"])


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _doc_to_response(doc: dict) -> DocumentResponse:
    """Convert a raw MongoDB document dict to DocumentResponse."""
    return DocumentResponse(
        id=str(doc["_id"]),
        title=doc["title"],
        created_by=doc["created_by"],
        created_at=doc["created_at"],
        deleted=doc.get("deleted", False),
    )


def _valid_object_id(raw_id: str) -> ObjectId:
    """Parse a string into ObjectId; raise 422 if invalid."""
    try:
        return ObjectId(raw_id)
    except (InvalidId, TypeError):
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=f"'{raw_id}' is not a valid document ID.",
        )


# ---------------------------------------------------------------------------
# Routes
# ---------------------------------------------------------------------------

@router.post(
    "/",
    response_model=DocumentResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create a new legal document",
)
async def create_document(payload: DocumentCreate) -> DocumentResponse:
    """
    Create a document and automatically store **Version 1** of its content.

    - The document record does **not** contain content — content lives in Version.
    - Subsequent updates must go through the versioning endpoint.
    """
    now = utc_now()

    # --- Insert document record ---
    doc_dict = {
        "title": payload.title,
        "created_by": payload.created_by,
        "created_at": now,
        "deleted": False,
    }
    doc_result = await documents_collection.insert_one(doc_dict)
    document_id = str(doc_result.inserted_id)

    # --- Insert first version (crash-safe) ---
    try:
        version_dict = {
            "document_id": document_id,
            "content": payload.content,
            "version_number": 1,
            "created_by": payload.created_by,
            "created_at": now,
            "deleted": False,
        }
        await versions_collection.insert_one(version_dict)
    except Exception as exc:
        # Document was saved; log the version failure but do NOT roll back document
        # (crash safety — data is not lost, missing version can be re-uploaded)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Document created (id={document_id}) but Version 1 could not be saved: {exc}",
        )

    # Return the newly created document
    created_doc = await documents_collection.find_one({"_id": doc_result.inserted_id})
    return _doc_to_response(created_doc)


@router.get(
    "/",
    response_model=DocumentListResponse,
    summary="List all active legal documents",
)
async def list_documents() -> DocumentListResponse:
    """Return all documents that have not been soft-deleted."""
    cursor = documents_collection.find({"deleted": False})
    docs = await cursor.to_list(length=None)
    return DocumentListResponse(
        documents=[_doc_to_response(d) for d in docs],
        total=len(docs),
    )


@router.get(
    "/{doc_id}",
    response_model=DocumentResponse,
    summary="Retrieve a single document by ID",
)
async def get_document(doc_id: str) -> DocumentResponse:
    """Fetch one document. Returns 404 if not found or already deleted."""
    oid = _valid_object_id(doc_id)
    doc = await documents_collection.find_one({"_id": oid, "deleted": False})
    if not doc:
        raise HTTPException(status_code=404, detail=f"Document '{doc_id}' not found.")
    return _doc_to_response(doc)


@router.delete(
    "/{doc_id}",
    response_model=MessageResponse,
    summary="Soft-delete a document (preserves all versions)",
)
async def soft_delete_document(doc_id: str) -> MessageResponse:
    """
    Mark the document as deleted (`deleted=true`).

    **Versions are NOT removed** — they remain accessible for audit/compliance.
    Use the `/hard` variant to also remove versions.
    """
    oid = _valid_object_id(doc_id)
    result = await documents_collection.update_one(
        {"_id": oid, "deleted": False},
        {"$set": {"deleted": True}},
    )
    if result.matched_count == 0:
        raise HTTPException(status_code=404, detail=f"Document '{doc_id}' not found or already deleted.")
    return MessageResponse(message="Document soft-deleted.", detail="All versions are preserved.")


@router.delete(
    "/{doc_id}/hard",
    response_model=MessageResponse,
    summary="Hard-delete a document AND all its versions",
)
async def hard_delete_document(doc_id: str) -> MessageResponse:
    """
    Permanently remove the document record and **all associated versions**.

    Use only when full removal is explicitly required.
    """
    oid = _valid_object_id(doc_id)
    doc = await documents_collection.find_one({"_id": oid})
    if not doc:
        raise HTTPException(status_code=404, detail=f"Document '{doc_id}' not found.")

    await versions_collection.delete_many({"document_id": doc_id})
    await documents_collection.delete_one({"_id": oid})

    return MessageResponse(
        message="Document and all its versions permanently deleted.",
        detail=f"document_id={doc_id}",
    )
