"""Private file storage — for sensitive PDFs (CT01, 01/TTS) NOT served by static mount.

Files live under ``private_uploads/`` (sibling to ``uploads/``). Only authenticated
FastAPI endpoints stream them via ``FileResponse``; the directory is never mounted
publicly. Stored DB keys are *relative* (e.g., ``ct01/CT01_42.pdf``) — not URLs.
"""

from __future__ import annotations

import os

# Anchored to backend cwd. ``main.py`` runs from ``Backend/``; both Docker and
# local dev resolve this consistently.
PRIVATE_UPLOAD_ROOT = os.path.abspath(
    os.environ.get("PRIVATE_UPLOAD_ROOT", "private_uploads")
)


def ensure_subdir(*parts: str) -> str:
    """Create ``PRIVATE_UPLOAD_ROOT/parts...`` and return absolute path."""
    abs_dir = os.path.join(PRIVATE_UPLOAD_ROOT, *parts)
    os.makedirs(abs_dir, exist_ok=True)
    return abs_dir


def resolve_private_path(rel_key: str | None) -> str | None:
    """Resolve a stored relative key to an absolute path under ``PRIVATE_UPLOAD_ROOT``.

    Rejects (returns ``None``) any key that escapes the root via ``..`` or absolute
    paths — defends against path-traversal if a row's stored key was tampered with.
    """
    if not rel_key:
        return None
    # Reject absolute or scheme-prefixed
    if os.path.isabs(rel_key) or "://" in rel_key:
        return None
    abs_path = os.path.abspath(os.path.join(PRIVATE_UPLOAD_ROOT, rel_key))
    # Ensure the resolved path is still inside the root
    if not abs_path.startswith(PRIVATE_UPLOAD_ROOT + os.sep) and abs_path != PRIVATE_UPLOAD_ROOT:
        return None
    return abs_path


def store_relative_key(*parts: str) -> str:
    """Build a stable relative key for the DB (POSIX separators)."""
    return "/".join(parts)
