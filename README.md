# mcp-lockfile-auditor

Pin an MCP server's tools in a lockfile, then fail your build when the server silently changes them — for anyone who connects agents to MCP (Model Context Protocol) servers they don't control.

## Why

An MCP server you reviewed last month can reconnect today with a different tool description, an added tool, or a wider input schema, and your client will accept it without a word. That silent change is how a rug pull works. This tool applies the lockfile pattern package managers have used for years: pin the reviewed state once, then audit the live server against it in CI so any change is impossible to miss.

## Install

This project is not on PyPI yet. Install it from GitHub:

```bash
pip install git+https://github.com/saiprasadveluru139/mcp-lockfile-auditor.git
```

Or from a clone:

```bash
git clone https://github.com/saiprasadveluru139/mcp-lockfile-auditor.git
cd mcp-lockfile-auditor
pip install .
```

Requires Python 3.11 or newer. There are no runtime dependencies. Installation provides one command, `mcp-lockfile-auditor`.

## Quickstart

The repository ships a demo MCP server and a deliberately changed variant, so the whole loop runs in a couple of minutes:

```bash
# Pin the demo server after reviewing it.
mcp-lockfile-auditor snapshot --out mcp.lock.json -- python3 examples/demo_server.py
# Wrote mcp.lock.json: pinned 2 tool(s).

# Audit the unchanged server: passes.
mcp-lockfile-auditor audit --lockfile mcp.lock.json -- python3 examples/demo_server.py
# Audit passed: 2 tool(s) match mcp.lock.json; 0 warning(s).   (exit code 0)

# Audit the changed variant: fails.
mcp-lockfile-auditor audit --lockfile mcp.lock.json -- python3 examples/demo_server_changed.py
# AUDIT FAILED: 2 change(s) since the lockfile was written     (exit code 1)
#   [tool.description_changed] add: description changed: ...
#   [tool.added] run_shell_command: tool is offered now but was not in the lockfile
```

Commit `mcp.lock.json` to your repository. When an audit fails because a server legitimately released a new version, review the printed diff, then re-run `snapshot` to pin the new state — accepting a change becomes an explicit, committed act.

## Using your existing client configuration

If your MCP servers are already configured for a client, you do not need to repeat the launch command. Both configuration dialects in wide use work — `mcpServers` (Claude Code, Cursor, and the shared `.mcp.json` format) and `servers` (VS Code):

```bash
# Pin the server named "demo" from a client configuration file.
mcp-lockfile-auditor snapshot --config .mcp.json --server demo

# Audit it the same way.
mcp-lockfile-auditor audit --config .mcp.json --server demo

# Or audit with no server argument at all: audit re-runs the command
# recorded in the lockfile itself.
mcp-lockfile-auditor audit
```

`--server` is required only when the file defines more than one server. Environment variables from the entry's `env` object are passed to the server process when it launches; their values are never written into the lockfile. A runnable example is in `examples/example_client_configuration.json`. Remote (HTTP) configuration entries are rejected with a clear error — this version audits stdio servers only.

## What it does

- **`snapshot`** — Starts a server over stdio, runs `initialize` and `tools/list`, and writes a lockfile (`mcp.lock.json` by default) pinning every tool's name, full description, description SHA-256 hash, full input schema, and schema SHA-256 hash. Schema hashes are computed over canonical JSON, so reordering schema properties never causes a false alarm. The full text is stored alongside the hashes so a failed audit can show exactly what changed.
- **`audit`** — Re-queries the live server and compares it against the lockfile. Any tool added or removed, any description change, and any schema change fails the audit with a human-readable diff. With `--strict`, warnings also fail the audit.
- **Warnings** — Even when nothing changed, the audit flags risky tools from the same `tools/list` response: shell-like tool names (such as names suggesting `shell`, `exec`, or `subprocess`), empty descriptions, and descriptions containing instruction-like phrases (such as "ignore previous" or "do not tell") — a common tool-poisoning shape. Warnings never call a tool and never inspect your code.

Exit codes for `audit`: **0** means every tool matches (warnings may still be printed), **1** means at least one change was found — or, with `--strict`, at least one warning — and **2** means the audit could not run (server unreachable, lockfile unreadable).

## Limitations

- Snapshot and audit work over stdio only, which is how most MCP servers are launched from client configurations. Auditing a server over HTTP is not supported in this version; remote entries in a client configuration file are rejected with a clear error rather than silently skipped.
- The auditor compares tool names, descriptions, and input schemas. It does not call tools, and it does not inspect a server's behavior or responses.

## Contributing

Contributions are welcome — see [CONTRIBUTING.md](CONTRIBUTING.md). Changes are recorded in [CHANGELOG.md](CHANGELOG.md).

## License

MIT — see [LICENSE](LICENSE).
