import json

from mcp_lockfile_auditor.hashing import compute_stable_hash, compute_text_hash
from mcp_lockfile_auditor.lockfile import build_lockfile, load_lockfile, save_lockfile


def test_stable_hash_ignores_key_order():
    assert compute_stable_hash({"b": 1, "a": 2}) == compute_stable_hash({"a": 2, "b": 1})


def test_stable_hash_changes_when_value_changes():
    assert compute_stable_hash({"a": 1}) != compute_stable_hash({"a": 2})


def test_text_hash_is_deterministic():
    assert compute_text_hash("hello") == compute_text_hash("hello")
    assert compute_text_hash("hello") != compute_text_hash("hello!")


def test_lockfile_sorts_tools_and_records_hashes(tmp_path):
    lockfile = build_lockfile(
        ["python3", "server.py"],
        {"name": "demo", "version": "1.0.0"},
        [
            {"name": "greet", "description": "Greet.", "inputSchema": {"type": "object"}},
            {"name": "add", "description": "Add.", "inputSchema": {"type": "object"}},
        ],
    )
    assert [tool["name"] for tool in lockfile["tools"]] == ["add", "greet"]
    assert lockfile["tools"][0]["description_hash"] == compute_text_hash("Add.")
    path = tmp_path / "mcp.lock.json"
    save_lockfile(lockfile, path)
    assert load_lockfile(path) == lockfile
    assert json.loads(path.read_text())["server_command"] == ["python3", "server.py"]
