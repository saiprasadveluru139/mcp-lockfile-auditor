# Changelog

All notable changes to this project are documented here. The format follows
[Keep a Changelog](https://keepachangelog.com/), and versions follow
semantic versioning.

## [0.2.0] - 2026-12-10

- `snapshot` and `audit` accept `--config <file>`: the server command is
  read from an MCP client configuration file instead of being repeated
  after `--`. Both dialects in wide use are supported — `mcpServers`
  (Claude Code, Cursor, and the shared `.mcp.json` format) and `servers`
  (VS Code). `--server <name>` chooses one server when the file defines
  several; a file with exactly one server needs no `--server`.
- Environment variables from the configuration entry's `env` object are
  passed to the server process when it launches. Their values are never
  written into the lockfile; the lockfile records the command and, for a
  configuration snapshot, the server's name only.
- `audit` with neither `--config` nor a command after `--` now re-runs
  the command recorded in the lockfile itself, so the common CI step is
  just `mcp-lockfile-auditor audit`.
- Remote (HTTP) configuration entries are rejected with a clear error:
  this version audits stdio servers only.
- Bundled `examples/example_client_configuration.json` shows the format.

## [0.1.0] - 2026-12-10

First release.

- `snapshot` command: query an MCP server over stdio (`initialize` +
  `tools/list`) and write a lockfile pinning every tool's name, full
  description, description SHA-256 hash, full input schema, and schema
  SHA-256 hash (canonical JSON, so property order never causes a false
  alarm).
- `audit` command: re-query the live server and fail (exit 1) on any tool
  added, tool removed, description change, or input schema change, with a
  human-readable diff; `--strict` also fails on warnings.
- Audit-rule warnings: shell-like tool names, empty descriptions, and
  instruction-like phrases in descriptions (a common tool-poisoning shape).
- Bundled demo server and a deliberately changed variant, so the
  snapshot → audit → fail loop can be tried in two minutes.
