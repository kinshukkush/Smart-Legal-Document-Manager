"""
models.py
---------
Internal data models describing the MongoDB document shapes.
These are plain Python dataclasses / TypedDicts used as
a reference — actual persistence uses dicts fed to pymongo/motor.

All ObjectId values are stored as strings at the boundary layer
(see schemas.py for Pydantic conversion).
"""

from dataclasses import dataclass, field
from datetime import datetime


@dataclass
class DocumentModel:
    """Represents a legal document stored in the 'documents' collection."""
    title: str
    created_by: str
    created_at: datetime
    deleted: bool = False
    # _id is assigned by MongoDB; omit from here


@dataclass
class VersionModel:
    """Represents one version of a document in the 'versions' collection."""
    document_id: str          # Reference to DocumentModel._id
    content: str
    version_number: int
    created_by: str
    created_at: datetime
    deleted: bool = False


@dataclass
class NotificationModel:
    """Stores a notification record in the 'notifications' collection."""
    document_id: str          # Reference to DocumentModel._id
    message: str
    created_at: datetime
