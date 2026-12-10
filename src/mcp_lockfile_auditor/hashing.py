"""Stable hashes for tool descriptions and input schemas.

The hash is computed over canonical JSON (sorted keys, compact separators),
so the same tool always produces the same hash regardless of the order a
server happened to list its schema properties in.
"""

from __future__ import annotations

import hashlib
import json
from typing import Any


def compute_stable_hash(value_to_hash: Any) -> str:
    """Return the SHA-256 hex digest of a value's canonical JSON form."""
    canonical_json_text = json.dumps(
        value_to_hash, sort_keys=True, separators=(",", ":"), ensure_ascii=False
    )
    return hashlib.sha256(canonical_json_text.encode("utf-8")).hexdigest()


def compute_text_hash(text_to_hash: str) -> str:
    """Return the SHA-256 hex digest of a plain text string."""
    return hashlib.sha256(text_to_hash.encode("utf-8")).hexdigest()
