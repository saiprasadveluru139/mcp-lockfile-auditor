"""Build, save, and load the lockfile that pins one MCP server.

A lockfile entry records, for every tool the server announced: the tool
name, its full description, the hash of that description, its full input
schema, and the hash of that schema. Storing the text alongside the hashes
is deliberate: when an audit fails, the diff can show a human exactly what
changed instead of only reporting that a hash moved.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from . import __version__
from .hashing import compute_stable_hash, compute_text_hash

LOCKFILE_FORMAT_VERSION = 1


def build_tool_lock_entry(tool_definition: dict[str, Any]) -> dict[str, Any]:
    """Build the lockfile entry for one tool definition from tools/list."""
    tool_description = tool_definition.get("description") or ""
    tool_input_schema = tool_definition.get("inputSchema") or {}
    return {
        "name": tool_definition.get("name") or "",
        "description": tool_description,
        "description_hash": compute_text_hash(tool_description),
        "input_schema": tool_input_schema,
        "input_schema_hash": compute_stable_hash(tool_input_schema),
    }


def build_lockfile(
    server_command: list[str],
    server_information: dict[str, Any],
    tool_definitions: list[dict[str, Any]],
    server_url: str = "",
) -> dict[str, Any]:
    """Build a complete lockfile document for one server snapshot.

    A stdio snapshot records ``server_command``; an HTTP snapshot records
    ``server_url`` instead, so a later bare ``audit`` re-checks the same
    endpoint. Header values used to reach the server are never recorded.
    """
    sorted_tool_definitions = sorted(
        tool_definitions, key=lambda tool_definition: tool_definition.get("name") or ""
    )
    lockfile_document: dict[str, Any] = {
        "lockfile_format_version": LOCKFILE_FORMAT_VERSION,
        "created_by": f"mcp-lockfile-auditor {__version__}",
        "server_command": server_command,
        "server_information": server_information,
        "tools": [build_tool_lock_entry(tool) for tool in sorted_tool_definitions],
    }
    if server_url:
        lockfile_document["server_url"] = server_url
    return lockfile_document


def save_lockfile(lockfile_document: dict[str, Any], lockfile_path: Path) -> None:
    lockfile_path.write_text(
        json.dumps(lockfile_document, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )


def load_lockfile(lockfile_path: Path) -> dict[str, Any]:
    loaded_document = json.loads(lockfile_path.read_text(encoding="utf-8"))
    if loaded_document.get("lockfile_format_version") != LOCKFILE_FORMAT_VERSION:
        raise ValueError(
            f"unsupported lockfile format version: "
            f"{loaded_document.get('lockfile_format_version')!r} "
            f"(this tool reads version {LOCKFILE_FORMAT_VERSION})"
        )
    return loaded_document
