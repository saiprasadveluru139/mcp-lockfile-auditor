"""Command-line interface: snapshot a server into a lockfile, audit against it."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from .client import ServerCommunicationError, StandardInputOutputServerClient
from .lockfile import build_lockfile, save_lockfile

DEFAULT_LOCKFILE_PATH = "mcp.lock.json"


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
    snapshot_parser.add_argument(
        "server_command",
        nargs=argparse.REMAINDER,
        help="Server command to run, after --, e.g. -- python3 server.py",
    )
    return argument_parser


def clean_server_command(raw_server_command: list[str]) -> list[str]:
    command_parts = list(raw_server_command)
    if command_parts and command_parts[0] == "--":
        command_parts = command_parts[1:]
    return command_parts


def run_snapshot_command(arguments: argparse.Namespace) -> int:
    server_command = clean_server_command(arguments.server_command)
    if not server_command:
        print("error: a server command is required, after --", file=sys.stderr)
        return 2
    try:
        with StandardInputOutputServerClient(server_command) as server_client:
            server_information = server_client.initialize_server_connection()
            tool_definitions = server_client.list_tools_from_server()
    except ServerCommunicationError as communication_error:
        print(f"error: {communication_error}", file=sys.stderr)
        return 2
    lockfile_document = build_lockfile(
        server_command,
        server_information.get("serverInfo") or {},
        tool_definitions,
    )
    lockfile_path = Path(arguments.out)
    save_lockfile(lockfile_document, lockfile_path)
    tool_count = len(lockfile_document["tools"])
    print(f"Wrote {lockfile_path}: pinned {tool_count} tool(s).")
    for tool_entry in lockfile_document["tools"]:
        print(f"  {tool_entry['name']}  description sha256:{tool_entry['description_hash'][:12]}…  schema sha256:{tool_entry['input_schema_hash'][:12]}…")
    return 0


def main(argument_list: list[str] | None = None) -> int:
    argument_parser = build_argument_parser()
    arguments = argument_parser.parse_args(argument_list)
    if arguments.command_name == "snapshot":
        return run_snapshot_command(arguments)
    argument_parser.print_help()
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
