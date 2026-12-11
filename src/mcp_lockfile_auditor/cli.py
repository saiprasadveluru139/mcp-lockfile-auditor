"""Command-line interface: snapshot a server into a lockfile, audit against it."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from .client import ServerCommunicationError, StandardInputOutputServerClient
from .http_client import HttpServerClient
from .auditor import collect_audit_warnings_for_tools, compare_live_tools_against_lockfile
from .client_configuration import (
    ClientConfigurationError,
    ServerLaunchConfiguration,
    load_server_launch_configurations,
    select_server_launch_configuration,
)
from .lockfile import build_lockfile, load_lockfile, save_lockfile

DEFAULT_LOCKFILE_PATH = "mcp.lock.json"


def add_server_selection_arguments(command_parser: argparse.ArgumentParser) -> None:
    command_parser.add_argument(
        "--config",
        default=None,
        help=(
            "Path to an MCP client configuration file (.mcp.json, Claude Code, "
            "Cursor, or VS Code format); the server command is read from it "
            "instead of being given after --."
        ),
    )
    command_parser.add_argument(
        "--server",
        default=None,
        help="Name of the server to use from --config (required when the file defines more than one).",
    )
    command_parser.add_argument(
        "--server-url",
        default=None,
        help=(
            "URL of a remote MCP server served over HTTP (streamable HTTP, "
            "with legacy HTTP+SSE fallback), instead of a stdio command."
        ),
    )
    command_parser.add_argument(
        "server_command",
        nargs=argparse.REMAINDER,
        help="Server command to run, after --, e.g. -- python3 server.py",
    )


def build_argument_parser() -> argparse.ArgumentParser:
    argument_parser = argparse.ArgumentParser(
        prog="mcp-lockfile-auditor",
        description=(
            "Pin an MCP server's tools in a lockfile and audit the live "
            "server against it, so a silent tool or description change "
            "(a rug pull) fails your build instead of reaching your agents."
        ),
    )
    subcommand_parsers = argument_parser.add_subparsers(dest="command_name", required=True)

    snapshot_parser = subcommand_parsers.add_parser(
        "snapshot", help="Query a server once and write its lockfile."
    )
    snapshot_parser.add_argument(
        "--out",
        default=DEFAULT_LOCKFILE_PATH,
        help=f"Lockfile path to write (default: {DEFAULT_LOCKFILE_PATH}).",
    )
    add_server_selection_arguments(snapshot_parser)

    audit_parser = subcommand_parsers.add_parser(
        "audit", help="Re-query a server and fail if it differs from its lockfile."
    )
    audit_parser.add_argument(
        "--lockfile",
        default=DEFAULT_LOCKFILE_PATH,
        help=f"Lockfile path to audit against (default: {DEFAULT_LOCKFILE_PATH}).",
    )
    audit_parser.add_argument(
        "--strict",
        action="store_true",
        help="Also fail the audit when an audit-rule warning fires.",
    )
    add_server_selection_arguments(audit_parser)
    return argument_parser


def clean_server_command(raw_server_command: list[str]) -> list[str]:
    command_parts = list(raw_server_command)
    if command_parts and command_parts[0] == "--":
        command_parts = command_parts[1:]
    return command_parts


def resolve_server_launch_configuration(
    arguments: argparse.Namespace,
    fallback_server_command: list[str] | None = None,
    fallback_server_url: str | None = None,
) -> ServerLaunchConfiguration:
    """Resolve how to reach the server for this command.

    Priority: an explicit --config file, then --server-url, then a
    command given after --, then (for audit) the command or URL recorded
    in the lockfile itself. Environment variable values and header
    values from a client configuration are used to reach the server only
    and are never written to the lockfile.
    """
    explicit_server_command = clean_server_command(arguments.server_command)
    if arguments.config:
        if explicit_server_command or arguments.server_url:
            raise ClientConfigurationError(
                "give either --config or a server command / --server-url, not both"
            )
        server_launch_configurations = load_server_launch_configurations(
            Path(arguments.config)
        )
        return select_server_launch_configuration(
            server_launch_configurations, arguments.server
        )
    if arguments.server:
        raise ClientConfigurationError("--server only makes sense together with --config")
    if arguments.server_url:
        if explicit_server_command:
            raise ClientConfigurationError(
                "give either --server-url or a server command after --, not both"
            )
        if not arguments.server_url.startswith(("http://", "https://")):
            raise ClientConfigurationError(
                "--server-url must be an http:// or https:// URL"
            )
        return ServerLaunchConfiguration(
            server_name="", server_command=[], server_url=arguments.server_url
        )
    if explicit_server_command:
        return ServerLaunchConfiguration(
            server_name="", server_command=explicit_server_command
        )
    if fallback_server_url:
        return ServerLaunchConfiguration(
            server_name="", server_command=[], server_url=fallback_server_url
        )
    if fallback_server_command:
        return ServerLaunchConfiguration(
            server_name="", server_command=list(fallback_server_command)
        )
    raise ClientConfigurationError(
        "a server is required: give --config <file>, --server-url <url>, "
        "or a server command after --"
    )


def open_server_client(
    server_launch_configuration: ServerLaunchConfiguration,
) -> StandardInputOutputServerClient | HttpServerClient:
    if server_launch_configuration.server_url:
        return HttpServerClient(
            server_launch_configuration.server_url,
            additional_request_headers=(
                server_launch_configuration.additional_request_headers
            ),
        )
    return StandardInputOutputServerClient(
        server_launch_configuration.server_command,
        environment_variables=server_launch_configuration.environment_variables,
    )


def run_snapshot_command(arguments: argparse.Namespace) -> int:
    try:
        server_launch_configuration = resolve_server_launch_configuration(arguments)
    except ClientConfigurationError as configuration_error:
        print(f"error: {configuration_error}", file=sys.stderr)
        return 2
    try:
        with open_server_client(server_launch_configuration) as server_client:
            server_information = server_client.initialize_server_connection()
            tool_definitions = server_client.list_tools_from_server()
    except ServerCommunicationError as communication_error:
        print(f"error: {communication_error}", file=sys.stderr)
        return 2
    lockfile_document = build_lockfile(
        server_launch_configuration.server_command,
        server_information.get("serverInfo") or {},
        tool_definitions,
        server_url=server_launch_configuration.server_url,
    )
    if server_launch_configuration.server_name:
        lockfile_document["server_name_from_client_configuration"] = (
            server_launch_configuration.server_name
        )
    lockfile_path = Path(arguments.out)
    save_lockfile(lockfile_document, lockfile_path)
    tool_count = len(lockfile_document["tools"])
    print(f"Wrote {lockfile_path}: pinned {tool_count} tool(s).")
    for tool_entry in lockfile_document["tools"]:
        print(f"  {tool_entry['name']}  description sha256:{tool_entry['description_hash'][:12]}…  schema sha256:{tool_entry['input_schema_hash'][:12]}…")
    return 0


def run_audit_command(arguments: argparse.Namespace) -> int:
    lockfile_path = Path(arguments.lockfile)
    try:
        lockfile_document = load_lockfile(lockfile_path)
    except (OSError, ValueError) as lockfile_error:
        print(f"error: cannot read lockfile {lockfile_path}: {lockfile_error}", file=sys.stderr)
        return 2
    try:
        server_launch_configuration = resolve_server_launch_configuration(
            arguments,
            fallback_server_command=lockfile_document.get("server_command") or None,
            fallback_server_url=lockfile_document.get("server_url") or None,
        )
    except ClientConfigurationError as configuration_error:
        print(f"error: {configuration_error}", file=sys.stderr)
        return 2
    try:
        with open_server_client(server_launch_configuration) as server_client:
            server_client.initialize_server_connection()
            live_tool_definitions = server_client.list_tools_from_server()
    except ServerCommunicationError as communication_error:
        print(f"error: {communication_error}", file=sys.stderr)
        return 2
    changes = compare_live_tools_against_lockfile(lockfile_document, live_tool_definitions)
    warnings = collect_audit_warnings_for_tools(live_tool_definitions)
    for warning in warnings:
        print(f"  [{warning['kind']}] {warning['tool_name']}: {warning['detail']}")
    if changes:
        print(f"AUDIT FAILED: {len(changes)} change(s) since the lockfile was written")
        for change in changes:
            print(f"  [{change['kind']}] {change['tool_name']}: {change['detail']}")
        print("If this change is expected, review it and re-run: mcp-lockfile-auditor snapshot")
        return 1
    if warnings and arguments.strict:
        print(f"AUDIT FAILED (strict): {len(warnings)} warning(s)")
        return 1
    print(f"Audit passed: {len(live_tool_definitions)} tool(s) match {lockfile_path}; {len(warnings)} warning(s).")
    return 0


def main(argument_list: list[str] | None = None) -> int:
    argument_parser = build_argument_parser()
    arguments = argument_parser.parse_args(argument_list)
    if arguments.command_name == "snapshot":
        return run_snapshot_command(arguments)
    if arguments.command_name == "audit":
        return run_audit_command(arguments)
    argument_parser.print_help()
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
