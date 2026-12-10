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
