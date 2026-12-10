import json
import subprocess
import sys
from pathlib import Path

EXAMPLES_DIRECTORY = Path(__file__).resolve().parent.parent / "examples"


def run_cli(arguments, working_directory):
    return subprocess.run(
        [sys.executable, "-m", "mcp_lockfile_auditor", *arguments],
        cwd=working_directory, capture_output=True, text=True, timeout=60,
    )


def snapshot_demo_server(working_directory, server_file="demo_server.py"):
    lockfile_path = working_directory / "mcp.lock.json"
    result = run_cli(
        ["snapshot", "--out", str(lockfile_path), "--", sys.executable, str(EXAMPLES_DIRECTORY / server_file)],
        working_directory,
    )
    assert result.returncode == 0, result.stdout + result.stderr
    return lockfile_path


def test_snapshot_then_audit_of_unchanged_server_passes(tmp_path):
    lockfile_path = snapshot_demo_server(tmp_path)
    pinned = json.loads(lockfile_path.read_text())
    assert [tool["name"] for tool in pinned["tools"]] == ["add", "greet"]
    result = run_cli(
        ["audit", "--lockfile", str(lockfile_path), "--", sys.executable, str(EXAMPLES_DIRECTORY / "demo_server.py")],
        tmp_path,
    )
    assert result.returncode == 0, result.stdout + result.stderr
    assert "Audit passed" in result.stdout


def test_audit_of_changed_server_fails_and_names_the_changes(tmp_path):
    lockfile_path = snapshot_demo_server(tmp_path)
    result = run_cli(
        ["audit", "--lockfile", str(lockfile_path), "--", sys.executable, str(EXAMPLES_DIRECTORY / "demo_server_changed.py")],
        tmp_path,
    )
    assert result.returncode == 1, result.stdout + result.stderr
    assert "tool.added" in result.stdout
    assert "tool.description_changed" in result.stdout
    assert "warning.shell_like_tool" in result.stdout
    assert "warning.instruction_like_description" in result.stdout


def write_client_configuration(working_directory, server_file="demo_server.py"):
    configuration_path = working_directory / "client-configuration.json"
    configuration_path.write_text(json.dumps({
        "mcpServers": {
            "demo": {
                "command": sys.executable,
                "args": [str(EXAMPLES_DIRECTORY / server_file)],
                "env": {"DEMO_SERVER_MARKER": "from-configuration"},
            },
            "other": {
                "command": sys.executable,
                "args": [str(EXAMPLES_DIRECTORY / "demo_server_changed.py")],
            },
        }
    }), encoding="utf-8")
    return configuration_path


def test_snapshot_and_audit_via_client_configuration(tmp_path):
    configuration_path = write_client_configuration(tmp_path)
    lockfile_path = tmp_path / "mcp.lock.json"
    snapshot_result = run_cli(
        ["snapshot", "--config", str(configuration_path), "--server", "demo", "--out", str(lockfile_path)],
        tmp_path,
    )
    assert snapshot_result.returncode == 0, snapshot_result.stdout + snapshot_result.stderr
    pinned = json.loads(lockfile_path.read_text())
    assert [tool["name"] for tool in pinned["tools"]] == ["add", "greet"]
    assert pinned["server_name_from_client_configuration"] == "demo"
    # Environment values from the configuration must never reach the lockfile.
    assert "from-configuration" not in lockfile_path.read_text()

    audit_result = run_cli(
        ["audit", "--config", str(configuration_path), "--server", "demo", "--lockfile", str(lockfile_path)],
        tmp_path,
    )
    assert audit_result.returncode == 0, audit_result.stdout + audit_result.stderr
    assert "Audit passed" in audit_result.stdout


def test_audit_falls_back_to_the_command_recorded_in_the_lockfile(tmp_path):
    lockfile_path = snapshot_demo_server(tmp_path)
    result = run_cli(["audit", "--lockfile", str(lockfile_path)], tmp_path)
    assert result.returncode == 0, result.stdout + result.stderr
    assert "Audit passed" in result.stdout


def test_snapshot_via_configuration_without_server_name_fails_when_several_exist(tmp_path):
    configuration_path = write_client_configuration(tmp_path)
    result = run_cli(
        ["snapshot", "--config", str(configuration_path), "--out", str(tmp_path / "mcp.lock.json")],
        tmp_path,
    )
    assert result.returncode == 2
    assert "more than one server" in result.stderr
