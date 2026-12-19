# Changelog

All notable changes to this project are documented here. The format follows
[Keep a Changelog](https://keepachangelog.com/), and versions follow
semantic versioning.

## [Unreleased]

- An audit failure for a changed input schema now shows the pinned
  schema and the live schema in the change detail (in canonical,
  sorted-key JSON), the same way a description change already showed
  both texts — a reviewer no longer has to open the lockfile by hand
  to see what widened or narrowed.
- The README install instructions now point at PyPI
  (`pip install mcp-lockfile-auditor`), where 1.0.0 is published;
  they previously said the project was not on PyPI yet.

## [1.0.0] - 2026-12-10

First stable release. No new features and no behavior changes from
0.4.0 — 1.0.0 marks the version-1 scope complete and the public
surface stable:

- `snapshot` and `audit` for MCP servers over stdio and over HTTP
  (streamable HTTP with automatic legacy HTTP+SSE fallback).
- Server selection by launch command, by `--server-url`, or from an
  MCP client configuration file (`mcpServers` and VS Code `servers`
  dialects, local and remote entries); a bare `audit` re-checks the
  command or URL recorded in the lockfile.
- The lockfile format (`mcp.lock.json`), the audit exit codes
  (0 = match, 1 = change or strict warning, 2 = audit could not run),
  and the GitHub Action's inputs are the stable 1.x surface.
- The GitHub Action reference in the README and in
  `examples/audit_workflow.yml` now points at `@v1.0.0`.

## [0.4.0] - 2026-12-10

- GitHub Action: the repository now ships a composite action
  (`action.yml`) so a workflow can run an audit in one step —
  `uses: saiprasadveluru139/mcp-lockfile-auditor@v0.4.0` with a
  `lockfile-path` and one way of reaching the server (`server-command`,
  `configuration-file-path` with an optional `server-name`, or
  `server-url`). A `strict` input turns audit-rule warnings into
  failures. The action installs the auditor from its own checkout, so
  the version audited with is exactly the action ref pinned in the
  workflow.
- A self-test workflow runs on every push: it snapshots the bundled
  demo server, audits the unchanged server through the action (must
  pass), and audits the changed rug-pull variant through the action
  (must fail).
- `examples/audit_workflow.yml` shows all three ways to call the
  action from another repository, including a weekly scheduled run —
  hosted servers can change when nobody on your team pushed anything.

## [0.3.0] - 2026-12-10

- HTTP transport: `snapshot` and `audit` accept `--server-url <url>`
  for remote MCP servers. The client speaks streamable HTTP (session
  identifiers and server-sent-events responses included) and falls back
  automatically to the legacy HTTP+SSE transport when a server does not
  accept streamable POSTs.
- Client configuration files may now define remote servers: an entry
  with a `url` (optionally with a `headers` object) is audited over
  HTTP instead of being rejected. Header values are sent with each
  request and are never written into the lockfile — the same rule as
  `env` values for stdio servers.
- Lockfiles for HTTP servers record `server_url` instead of a command,
  so a bare `mcp-lockfile-auditor audit` re-checks the recorded
  endpoint, exactly as it re-runs the recorded command for stdio
  servers.
- Bundled `examples/demo_http_server.py` serves the demo tools over
  streamable HTTP (with a `--changed` rug-pull variant), and
  `examples/example_remote_client_configuration.json` shows the remote
  configuration format.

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
