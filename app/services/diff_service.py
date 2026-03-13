"""
diff_service.py
---------------
Provides text comparison functionality using Python's built-in difflib.

Text is split line by line. Adjacent removed+added pairs are collapsed
into a single "changed" entry so lawyers see a clear Before/After view
instead of disconnected minus/plus lines.

Change types:
  added    — line exists only in the new version
  removed  — line exists only in the old version
  changed  — a line was replaced (before → after shown together)
  unchanged — line is identical in both versions
"""

import difflib
from typing import List
from app.schemas import DiffLine


def compare_texts(text1: str, text2: str) -> tuple[List[DiffLine], dict]:
    """
    Compare two text strings line by line using difflib.Differ.

    Adjacent removed/added pairs are merged into 'changed' entries for
    clearer lawyer-readable output.

    Parameters
    ----------
    text1 : str
        Content of the first (older) version.
    text2 : str
        Content of the second (newer) version.

    Returns
    -------
    (diff_lines, summary)
        diff_lines — ordered list of DiffLine objects.
        summary    — dict with counts: added / removed / changed / unchanged.
    """
    lines1: List[str] = text1.splitlines(keepends=True)
    lines2: List[str] = text2.splitlines(keepends=True)

    differ = difflib.Differ()
    raw_diff: List[str] = list(differ.compare(lines1, lines2))

    # --- First pass: collect raw tagged lines (skip '?' hint lines) ---
    tagged: List[tuple[str, str]] = []  # (tag, content)
    for line in raw_diff:
        if line.startswith("+ "):
            tagged.append(("added", line[2:].rstrip("\n")))
        elif line.startswith("- "):
            tagged.append(("removed", line[2:].rstrip("\n")))
        elif line.startswith("  "):
            tagged.append(("unchanged", line[2:].rstrip("\n")))
        # '?' lines are diff hints — intentionally skipped

    # --- Second pass: merge adjacent removed+added → changed ---
    diff_lines: List[DiffLine] = []
    summary = {"added": 0, "removed": 0, "changed": 0, "unchanged": 0}
    i = 0
    while i < len(tagged):
        tag, content = tagged[i]
        if (
            tag == "removed"
            and i + 1 < len(tagged)
            and tagged[i + 1][0] == "added"
        ):
            # A line was replaced → treat as "changed" (before → after)
            before = content
            after = tagged[i + 1][1]
            diff_lines.append(
                DiffLine(
                    type="changed",
                    content=before,
                    after=after,
                )
            )
            summary["changed"] += 1
            i += 2
        else:
            diff_lines.append(DiffLine(type=tag, content=content))
            summary[tag] += 1
            i += 1

    return diff_lines, summary


def is_significantly_different(text1: str, text2: str, threshold: float = 0.4) -> bool:
    """
    Determine whether two texts differ significantly.

    Uses SequenceMatcher ratio: 1.0 = identical, 0.0 = completely different.
    A ratio below (1 - threshold) is considered significant.

    Parameters
    ----------
    threshold : float
        Fraction of content that must change to be 'significant' (default 40 %).
    """
    ratio = difflib.SequenceMatcher(None, text1, text2).ratio()
    return ratio < (1.0 - threshold)
