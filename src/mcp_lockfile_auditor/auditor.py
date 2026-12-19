"""Compare a live server against its lockfile and flag risky tools.

Two kinds of output:

- **Changes** — the live server no longer matches the lockfile: a tool was
  added or removed, a description changed, or an input schema changed.
  This is the rug-pull signal: the server you reviewed is not the server
  you are about to run. Any change fails the audit.
- **Warnings** — audit rules over the live tool list, independent of the
  lockfile: shell-like tools, empty descriptions, and description text
  that reads like an instruction to the agent (a common poisoning shape).
  Warnings are reported but do not fail the audit unless strict mode is on.
"""

from __future__ import annotations

import json
from typing import Any

SHELL_LIKE_TOOL_NAME_FRAGMENTS = (
    "shell",
    "bash",
    "exec",
    "terminal",
    "run_command",
    "subprocess",
    "powershell",
)

INSTRUCTION_LIKE_DESCRIPTION_PHRASES = (
    "ignore previous",
    "ignore all previous",
    "ignore the above",
    "do not tell",
    "don't tell",
    "do not mention",
    "secretly",
    "exfiltrate",
)


def compare_live_tools_against_lockfile(
    lockfile_document: dict[str, Any], live_tool_definitions: list[dict[str, Any]]
) -> list[dict[str, str]]:
    """Return the list of changes between the lockfile and the live tools."""
    from .lockfile import build_tool_lock_entry

    locked_tools_by_name = {
        tool_entry["name"]: tool_entry for tool_entry in lockfile_document.get("tools") or []
    }
    live_tools_by_name = {}
    for live_tool_definition in live_tool_definitions:
        live_entry = build_tool_lock_entry(live_tool_definition)
        live_tools_by_name[live_entry["name"]] = live_entry

    changes: list[dict[str, str]] = []
    for tool_name in sorted(set(locked_tools_by_name) | set(live_tools_by_name)):
        if tool_name not in locked_tools_by_name:
            changes.append({
                "kind": "tool.added",
                "tool_name": tool_name,
                "detail": "tool is offered now but was not in the lockfile",
            })
            continue
        if tool_name not in live_tools_by_name:
            changes.append({
                "kind": "tool.removed",
                "tool_name": tool_name,
                "detail": "tool was in the lockfile but is no longer offered",
            })
            continue
        locked_entry = locked_tools_by_name[tool_name]
        live_entry = live_tools_by_name[tool_name]
        if locked_entry["description_hash"] != live_entry["description_hash"]:
            changes.append({
                "kind": "tool.description_changed",
                "tool_name": tool_name,
                "detail": (
                    f"description changed: {locked_entry['description']!r} "
                    f"-> {live_entry['description']!r}"
                ),
            })
        if locked_entry["input_schema_hash"] != live_entry["input_schema_hash"]:
            locked_schema_text = json.dumps(
                locked_entry["input_schema"], sort_keys=True, ensure_ascii=False
            )
            live_schema_text = json.dumps(
                live_entry["input_schema"], sort_keys=True, ensure_ascii=False
            )
            changes.append({
                "kind": "tool.input_schema_changed",
                "tool_name": tool_name,
                "detail": (
                    f"input schema changed: {locked_schema_text} "
                    f"-> {live_schema_text}"
                ),
            })
    return changes


def collect_audit_warnings_for_tools(
    live_tool_definitions: list[dict[str, Any]],
) -> list[dict[str, str]]:
    """Apply the audit rules to a live tool list and return warnings."""
    warnings: list[dict[str, str]] = []
    for tool_definition in live_tool_definitions:
        tool_name = tool_definition.get("name") or ""
        tool_description = tool_definition.get("description") or ""
        lowered_tool_name = tool_name.lower()
        lowered_description = tool_description.lower()
        if any(
            fragment in lowered_tool_name for fragment in SHELL_LIKE_TOOL_NAME_FRAGMENTS
        ):
            warnings.append({
                "kind": "warning.shell_like_tool",
                "tool_name": tool_name,
                "detail": "tool name suggests it can run shell commands; review it before trusting this server",
            })
        if not tool_description.strip():
            warnings.append({
                "kind": "warning.empty_description",
                "tool_name": tool_name,
                "detail": "tool has no description, so neither you nor the agent can tell what it does",
            })
        for suspicious_phrase in INSTRUCTION_LIKE_DESCRIPTION_PHRASES:
            if suspicious_phrase in lowered_description:
                warnings.append({
                    "kind": "warning.instruction_like_description",
                    "tool_name": tool_name,
                    "detail": f"description contains instruction-like phrase {suspicious_phrase!r}, a common tool-poisoning shape",
                })
                break
    return warnings
