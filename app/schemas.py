"""
schemas.py
----------
Pydantic v2 schemas for request validation and response serialization.
All MongoDB ObjectIds are converted to strings at this layer.
"""

from __future__ import annotations
from datetime import datetime
from typing import Optional, List
from pydantic import BaseModel, Field


# ---------------------------------------------------------------------------
# Document Schemas
# ---------------------------------------------------------------------------

class DocumentCreate(BaseModel):
    """Payload required to create a new legal document."""
    title: str = Field(..., min_length=1, max_length=300, description="Document title")
    content: str = Field(..., min_length=1, description="Initial document content")
    created_by: str = Field(..., min_length=1, description="Author identifier (name/email)")


class DocumentTitleUpdate(BaseModel):
    """Payload for updating only the document title (no new version created)."""
    title: str = Field(..., min_length=1, max_length=300)


class DocumentResponse(BaseModel):
    """Response schema for a single document."""
    id: str = Field(..., description="MongoDB ObjectId as string")
    title: str
    created_by: str
    created_at: datetime
    deleted: bool


class DocumentListResponse(BaseModel):
    """Response schema for a list of documents."""
    documents: List[DocumentResponse]
    total: int


# ---------------------------------------------------------------------------
# Version Schemas
# ---------------------------------------------------------------------------

class VersionCreate(BaseModel):
    """Payload to upload a new version of an existing document."""
    content: str = Field(..., min_length=1, description="New version content")
    created_by: str = Field(..., min_length=1, description="Author of this version")


class VersionResponse(BaseModel):
    """Response schema for a single version."""
    id: str
    document_id: str
    version_number: int
    content: str
    created_by: str
    created_at: datetime
    deleted: bool


class VersionListResponse(BaseModel):
    """Response schema for a list of versions."""
    versions: List[VersionResponse]
    total: int


# ---------------------------------------------------------------------------
# Compare Schemas
# ---------------------------------------------------------------------------

class DiffLine(BaseModel):
    """Represents a single diff line with its change type."""
    type: str = Field(..., description="added | removed | changed | unchanged")
    content: str = Field(..., description="The line content (or the BEFORE value for 'changed' lines)")
    after: Optional[str] = Field(
        None,
        description="Only present for 'changed' lines — the AFTER (new) value",
    )


class CompareResponse(BaseModel):
    """Full diff result between two versions."""
    version1_id: str
    version2_id: str
    version1_number: int
    version2_number: int
    summary: dict = Field(
        ...,
        description="Count of added, removed, changed, and unchanged lines",
        examples=[{"added": 2, "removed": 1, "changed": 3, "unchanged": 5}],
    )
    diff: List[DiffLine]


# ---------------------------------------------------------------------------
# Notification Schemas
# ---------------------------------------------------------------------------

class NotificationResponse(BaseModel):
    """Response schema for a single notification."""
    id: str
    document_id: str
    message: str
    created_at: datetime


# ---------------------------------------------------------------------------
# Generic Response
# ---------------------------------------------------------------------------

class MessageResponse(BaseModel):
    """Simple success / informational message."""
    message: str
    detail: Optional[str] = None
