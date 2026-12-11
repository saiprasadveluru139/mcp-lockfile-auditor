import json

import pytest

from mcp_lockfile_auditor.client_configuration import (
    ClientConfigurationError,
    load_server_launch_configurations,
    select_server_launch_configuration,
)


def write_configuration_file(tmp_path, document):
    configuration_file_path = tmp_path / "client-configuration.json"
    configuration_file_path.write_text(json.dumps(document), encoding="utf-8")
    return configuration_file_path


def test_mcp_servers_dialect_is_parsed_with_command_arguments_and_environment(tmp_path):
    configuration_file_path = write_configuration_file(
        tmp_path,
        {
            "mcpServers": {
                "weather": {
                    "command": "python3",
                    "args": ["weather_server.py", "--fast"],
                    "env": {"WEATHER_API_REGION": "eu"},
                }
            }
        },
    )
    configurations = load_server_launch_configurations(configuration_file_path)
    assert len(configurations) == 1
    assert configurations[0].server_name == "weather"
    assert configurations[0].server_command == ["python3", "weather_server.py", "--fast"]
    assert configurations[0].environment_variables == {"WEATHER_API_REGION": "eu"}


def test_vs_code_servers_dialect_is_parsed(tmp_path):
    configuration_file_path = write_configuration_file(
        tmp_path,
        {"servers": {"files": {"command": "node", "args": ["file_server.js"]}}},
    )
    configurations = load_server_launch_configurations(configuration_file_path)
    assert configurations[0].server_name == "files"
    assert configurations[0].server_command == ["node", "file_server.js"]
    assert configurations[0].environment_variables == {}


def test_remote_server_entry_is_parsed_with_url_and_headers(tmp_path):
    configuration_file_path = write_configuration_file(
        tmp_path,
        {
            "mcpServers": {
                "hosted": {
                    "type": "http",
                    "url": "https://example.invalid/mcp",
                    "headers": {"Authorization": "Bearer test-token"},
                }
            }
        },
    )
    configurations = load_server_launch_configurations(configuration_file_path)
    assert configurations[0].server_name == "hosted"
    assert configurations[0].server_url == "https://example.invalid/mcp"
    assert configurations[0].server_command == []
    assert configurations[0].additional_request_headers == {
        "Authorization": "Bearer test-token"
    }


def test_remote_server_entry_with_a_non_http_url_is_rejected(tmp_path):
    configuration_file_path = write_configuration_file(
        tmp_path,
        {"mcpServers": {"hosted": {"type": "http", "url": "ftp://example.invalid/mcp"}}},
    )
    with pytest.raises(ClientConfigurationError, match="not .*http"):
        load_server_launch_configurations(configuration_file_path)


def test_entry_without_a_command_is_rejected(tmp_path):
    configuration_file_path = write_configuration_file(
        tmp_path, {"mcpServers": {"broken": {"args": ["server.py"]}}}
    )
    with pytest.raises(ClientConfigurationError, match="no 'command'"):
        load_server_launch_configurations(configuration_file_path)


def test_configuration_with_no_servers_is_rejected(tmp_path):
    configuration_file_path = write_configuration_file(tmp_path, {"mcpServers": {}})
    with pytest.raises(ClientConfigurationError, match="defines no servers"):
        load_server_launch_configurations(configuration_file_path)


def test_invalid_json_is_rejected(tmp_path):
    configuration_file_path = tmp_path / "client-configuration.json"
    configuration_file_path.write_text("{ not json", encoding="utf-8")
    with pytest.raises(ClientConfigurationError, match="not valid JSON"):
        load_server_launch_configurations(configuration_file_path)


def test_selection_requires_a_name_when_several_servers_exist(tmp_path):
    configuration_file_path = write_configuration_file(
        tmp_path,
        {
            "mcpServers": {
                "first": {"command": "python3", "args": ["first.py"]},
                "second": {"command": "python3", "args": ["second.py"]},
            }
        },
    )
    configurations = load_server_launch_configurations(configuration_file_path)
    selected = select_server_launch_configuration(configurations, "second")
    assert selected.server_command == ["python3", "second.py"]
    with pytest.raises(ClientConfigurationError, match="more than one server"):
        select_server_launch_configuration(configurations, None)
    with pytest.raises(ClientConfigurationError, match="no server named"):
        select_server_launch_configuration(configurations, "missing")
