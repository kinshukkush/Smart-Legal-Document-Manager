"""
routes/metadata.py
------------------
Metadata update routes for legal documents.

Endpoints:
  PUT /document/{doc_id}/title — Update the document title only.

This endpoint does NOT create a new version. It only modifies
the document's title field, keeping content and version history intact.
"""

from bson import ObjectId
from bson.errors import InvalidId
from fastapi import APIRouter, HTTPException, status

from app.database import documents_collection
from app.schemas import DocumentTitleUpdate, DocumentResponse, MessageResponse

router = APIRouter(prefix="/document", tags=["Metadata"])


def _valid_object_id(raw_id: str) -> ObjectId:
    try:
        return ObjectId(raw_id)
    except (InvalidId, TypeError):
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=f"'{raw_id}' is not a valid document ID.",
        )


@router.put(
    "/{doc_id}/title",
    response_model=MessageResponse,
    summary="Update document title (no new version created)",
)
async def update_document_title(doc_id: str, payload: DocumentTitleUpdate) -> MessageResponse:
    """
    Update **only** the title of a document.

    - No new version is created.
    - Content and version history are completely unchanged.
    - Returns 404 if the document does not exist or is soft-deleted.
    """
    oid = _valid_object_id(doc_id)

    result = await documents_collection.update_one(
        {"_id": oid, "deleted": False},
        {"$set": {"title": payload.title}},
    )

    if result.matched_count == 0:
        raise HTTPException(
            status_code=404,
            detail=f"Document '{doc_id}' not found or already deleted.",
        )

    return MessageResponse(
        message="Document title updated successfully.",
        detail=f"New title: '{payload.title}'",
    )
