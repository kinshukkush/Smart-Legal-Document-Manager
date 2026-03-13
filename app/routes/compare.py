"""
routes/compare.py
-----------------
Version comparison endpoint.

Endpoint:
  GET /compare?version1={id}&version2={id}

Uses diff_service to produce a line-by-line diff with
added / removed / changed / unchanged classification.
'changed' entries carry both content (before) and after fields
so clients can render a clear Before → After view.
"""

from bson import ObjectId
from bson.errors import InvalidId
from fastapi import APIRouter, HTTPException, Query, status

from app.database import versions_collection
from app.schemas import CompareResponse
from app.services.diff_service import compare_texts

router = APIRouter(prefix="/compare", tags=["Compare"])


def _valid_object_id(raw_id: str) -> ObjectId:
    try:
        return ObjectId(raw_id)
    except (InvalidId, TypeError):
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=f"'{raw_id}' is not a valid version ID.",
        )


@router.get(
    "/",
    response_model=CompareResponse,
    summary="Compare two versions line by line",
)
async def compare_versions(
    version1: str = Query(..., description="ID of the first (older) version"),
    version2: str = Query(..., description="ID of the second (newer) version"),
) -> CompareResponse:
    """
    Compare two document versions using Python **difflib**.

    Returns a structured diff where each line is tagged as:
    - `added`     — line exists in version2 but NOT in version1
    - `removed`   — line exists in version1 but NOT in version2
    - `changed`   — line was modified (content = **before**, after = **after**)
    - `unchanged` — line is identical in both versions

    The `summary` field gives total counts of each type.

    ### Example
    ```
    GET /compare?version1=663f...&version2=663g...
    ```

    ### Reading the output
    - Lines with `type: changed` have **two** fields: `content` (old text) and `after` (new text).
    - Lines with `type: added` / `removed` have only `content`.
    - Use `summary` for a quick overview before reading the full diff.
    """
    if version1 == version2:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="version1 and version2 must be different.",
        )

    oid1 = _valid_object_id(version1)
    oid2 = _valid_object_id(version2)

    ver1_doc = await versions_collection.find_one({"_id": oid1, "deleted": False})
    ver2_doc = await versions_collection.find_one({"_id": oid2, "deleted": False})

    if not ver1_doc:
        raise HTTPException(status_code=404, detail=f"Version '{version1}' not found.")
    if not ver2_doc:
        raise HTTPException(status_code=404, detail=f"Version '{version2}' not found.")

    # Handle identical content gracefully
    if ver1_doc["content"] == ver2_doc["content"]:
        lines = ver1_doc["content"].splitlines()
        from app.schemas import DiffLine
        unchanged = [DiffLine(type="unchanged", content=l) for l in lines]
        return CompareResponse(
            version1_id=version1,
            version2_id=version2,
            version1_number=ver1_doc["version_number"],
            version2_number=ver2_doc["version_number"],
            summary={"added": 0, "removed": 0, "changed": 0, "unchanged": len(lines)},
            diff=unchanged,
        )

    diff_lines, summary = compare_texts(ver1_doc["content"], ver2_doc["content"])

    return CompareResponse(
        version1_id=version1,
        version2_id=version2,
        version1_number=ver1_doc["version_number"],
        version2_number=ver2_doc["version_number"],
        summary=summary,
        diff=diff_lines,
    )
