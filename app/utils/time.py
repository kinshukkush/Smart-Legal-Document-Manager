"""
time.py
-------
Utility helpers for consistent timestamp generation.
All times are stored and returned in UTC.
"""

from datetime import datetime, timezone


def utc_now() -> datetime:
    """Return current UTC datetime (timezone-aware)."""
    return datetime.now(timezone.utc)


def format_timestamp(dt: datetime) -> str:
    """Return an ISO-8601 formatted UTC string for display."""
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt.isoformat()
