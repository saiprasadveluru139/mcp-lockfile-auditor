# Changelog

All notable changes to this project are documented here. The format follows
[Keep a Changelog](https://keepachangelog.com/), and versions follow
semantic versioning.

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
