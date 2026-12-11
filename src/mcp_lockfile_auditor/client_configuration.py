"""Read MCP server definitions from a client configuration file.

Most MCP clients are configured with a JSON file that lists servers by
name, each with the command that launches it. Two top-level shapes are in
wide use:

- ``mcpServers`` — Claude Code, Cursor, and the shared ``.mcp.json`` format.
- ``servers`` — VS Code.

Both shapes describe a stdio server the same way inside each entry::

    {
      "mcpServers": {
        "weather": {
          "command": "python3",
          "args": ["weather_server.py"],
          "env": {"WEATHER_API_REGION": "eu"}
        }
      }
    }

An entry may instead describe a remote server::

    {
      "mcpServers": {
        "hosted": {
          "type": "http",
          "url": "https://example.com/mcp",
          "headers": {"Authorization": "Bearer ..."}
        }
      }
    }

This module turns one of those entries into a launch description the rest
of the tool can use, so ``snapshot`` and ``audit`` can run against the
server a team already has configured instead of requiring the command to
be repeated on the command line. Environment variable *values* from the
configuration are passed to the server process only, and header *values*
are sent with HTTP requests only; neither is ever written into the
lockfile.
"""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

TOP_LEVEL_SERVER_COLLECTION_NAMES = ("mcpServers", "servers")

REMOTE_SERVER_ENTRY_TYPES = ("http", "sse", "remote", "streamable-http", "streamable_http")


class ClientConfigurationError(ValueError):
    """Raised when a client configuration file cannot be used as given."""


@dataclass
class ServerLaunchConfiguration:
    """Everything needed to reach one configured MCP server.

    A stdio server fills ``server_command``; a remote server fills
    ``server_url`` (and optionally ``additional_request_headers``).
    Exactly one of the two is set.
    """

    server_name: str
    server_command: list[str]
    environment_variables: dict[str, str] = field(default_factory=dict)
    server_url: str = ""
    additional_request_headers: dict[str, str] = field(default_factory=dict)


def build_server_launch_configuration(
    server_name: str, server_entry: Any
) -> ServerLaunchConfiguration:
    """Build a launch configuration from one entry of a client configuration."""
    if not isinstance(server_entry, dict):
        raise ClientConfigurationError(
            f"server {server_name!r} in the client configuration is not an object"
        )
    entry_type = str(server_entry.get("type") or "stdio").lower()
    if entry_type in REMOTE_SERVER_ENTRY_TYPES or "url" in server_entry:
        return build_remote_server_launch_configuration(server_name, server_entry)
    command_name = server_entry.get("command")
    if not isinstance(command_name, str) or not command_name.strip():
        raise ClientConfigurationError(
            f"server {server_name!r} has no 'command' to launch it; "
            "only stdio servers with a command can be audited"
        )
    argument_values = server_entry.get("args") or []
    if not isinstance(argument_values, list) or not all(
        isinstance(argument_value, str) for argument_value in argument_values
    ):
        raise ClientConfigurationError(
            f"server {server_name!r} has an 'args' value that is not a list of strings"
        )
    environment_values = server_entry.get("env") or {}
    if not isinstance(environment_values, dict):
        raise ClientConfigurationError(
            f"server {server_name!r} has an 'env' value that is not an object"
        )
    environment_variables = {
        str(variable_name): str(variable_value)
        for variable_name, variable_value in environment_values.items()
    }
    return ServerLaunchConfiguration(
        server_name=server_name,
        server_command=[command_name, *argument_values],
        environment_variables=environment_variables,
    )


def build_remote_server_launch_configuration(
    server_name: str, server_entry: dict[str, Any]
) -> ServerLaunchConfiguration:
    """Build a launch configuration for one remote (HTTP) server entry."""
    server_url = server_entry.get("url")
    if not isinstance(server_url, str) or not server_url.startswith(
        ("http://", "https://")
    ):
        raise ClientConfigurationError(
            f"server {server_name!r} is a remote server but its 'url' is not "
            "an http:// or https:// URL"
        )
    header_values = server_entry.get("headers") or {}
    if not isinstance(header_values, dict):
        raise ClientConfigurationError(
            f"server {server_name!r} has a 'headers' value that is not an object"
        )
    additional_request_headers = {
        str(header_name): str(header_value)
        for header_name, header_value in header_values.items()
    }
    return ServerLaunchConfiguration(
        server_name=server_name,
        server_command=[],
        server_url=server_url,
        additional_request_headers=additional_request_headers,
    )


def load_server_launch_configurations(
    configuration_file_path: Path,
) -> list[ServerLaunchConfiguration]:
    """Load every server defined in a client configuration file."""
    try:
        configuration_document = json.loads(
            configuration_file_path.read_text(encoding="utf-8")
        )
    except OSError as read_error:
        raise ClientConfigurationError(
            f"cannot read client configuration {configuration_file_path}: {read_error}"
        ) from read_error
    except json.JSONDecodeError as parse_error:
        raise ClientConfigurationError(
            f"client configuration {configuration_file_path} is not valid JSON: {parse_error}"
        ) from parse_error
    if not isinstance(configuration_document, dict):
        raise ClientConfigurationError(
            f"client configuration {configuration_file_path} is not a JSON object"
        )
    servers_by_name: Any = None
    for collection_name in TOP_LEVEL_SERVER_COLLECTION_NAMES:
        if collection_name in configuration_document:
            servers_by_name = configuration_document[collection_name]
            break
    if not isinstance(servers_by_name, dict) or not servers_by_name:
        raise ClientConfigurationError(
            f"client configuration {configuration_file_path} defines no servers "
            f"under any of: {', '.join(TOP_LEVEL_SERVER_COLLECTION_NAMES)}"
        )
    return [
        build_server_launch_configuration(server_name, server_entry)
        for server_name, server_entry in servers_by_name.items()
    ]


def select_server_launch_configuration(
    server_launch_configurations: list[ServerLaunchConfiguration],
    requested_server_name: str | None,
) -> ServerLaunchConfiguration:
    """Pick one server: the named one, or the only one when there is just one."""
    if requested_server_name:
        for server_launch_configuration in server_launch_configurations:
            if server_launch_configuration.server_name == requested_server_name:
                return server_launch_configuration
        available_server_names = ", ".join(
            sorted(
                configuration.server_name
                for configuration in server_launch_configurations
            )
        )
        raise ClientConfigurationError(
            f"no server named {requested_server_name!r} in the client configuration; "
            f"available servers: {available_server_names}"
        )
    if len(server_launch_configurations) == 1:
        return server_launch_configurations[0]
    available_server_names = ", ".join(
        sorted(configuration.server_name for configuration in server_launch_configurations)
    )
    raise ClientConfigurationError(
        "the client configuration defines more than one server; "
        f"choose one with --server (available servers: {available_server_names})"
    )
