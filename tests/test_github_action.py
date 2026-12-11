"""Structural tests for the GitHub Action definition.

The action itself runs only inside GitHub Actions (the self-test
workflow in .github/workflows/action-self-test.yml exercises it end to
end there); these tests pin the action's public contract — its inputs
and the audit command it runs — so an accidental edit cannot silently
change what users depend on. They read the YAML as text on purpose:
the project has no YAML dependency, and the action's contract is its
input names and step commands.
"""

from pathlib import Path

REPOSITORY_ROOT = Path(__file__).resolve().parent.parent
ACTION_DEFINITION_TEXT = (REPOSITORY_ROOT / "action.yml").read_text(encoding="utf-8")
SELF_TEST_WORKFLOW_TEXT = (
    REPOSITORY_ROOT / ".github" / "workflows" / "action-self-test.yml"
).read_text(encoding="utf-8")
EXAMPLE_WORKFLOW_TEXT = (REPOSITORY_ROOT / "examples" / "audit_workflow.yml").read_text(
    encoding="utf-8"
)

EXPECTED_INPUT_NAMES = [
    "lockfile-path",
    "configuration-file-path",
    "server-name",
    "server-url",
    "server-command",
    "strict",
    "python-version",
]


def test_action_is_a_composite_action() -> None:
    assert 'using: "composite"' in ACTION_DEFINITION_TEXT


def test_action_declares_every_documented_input() -> None:
    for input_name in EXPECTED_INPUT_NAMES:
        assert f"  {input_name}:" in ACTION_DEFINITION_TEXT


def test_action_installs_the_auditor_from_its_own_checkout() -> None:
    # Installing from github.action_path means the auditor version a
    # workflow runs is exactly the action ref the user pinned.
    assert 'pip install "${{ github.action_path }}"' in ACTION_DEFINITION_TEXT


def test_action_runs_one_audit_with_the_lockfile_input() -> None:
    assert 'audit --lockfile "${LOCKFILE_PATH}"' in ACTION_DEFINITION_TEXT
    assert 'mcp-lockfile-auditor "${audit_arguments[@]}"' in ACTION_DEFINITION_TEXT


def test_action_supports_every_server_selection_input() -> None:
    assert '--config "${CONFIGURATION_FILE_PATH}"' in ACTION_DEFINITION_TEXT
    assert '--server "${SERVER_NAME}"' in ACTION_DEFINITION_TEXT
    assert '--server-url "${SERVER_URL}"' in ACTION_DEFINITION_TEXT
    assert '"${server_command_words[@]}"' in ACTION_DEFINITION_TEXT


def test_action_supports_the_strict_flag() -> None:
    assert "audit_arguments+=(--strict)" in ACTION_DEFINITION_TEXT


def test_self_test_workflow_audits_both_demo_servers_through_the_action() -> None:
    assert SELF_TEST_WORKFLOW_TEXT.count("uses: ./") == 2
    assert "python3 examples/demo_server.py" in SELF_TEST_WORKFLOW_TEXT
    assert "python3 examples/demo_server_changed.py" in SELF_TEST_WORKFLOW_TEXT


def test_example_workflow_shows_the_published_action_reference() -> None:
    assert "uses: saiprasadveluru139/mcp-lockfile-auditor@v0.4.0" in EXAMPLE_WORKFLOW_TEXT
