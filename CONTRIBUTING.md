# Contributing to mcp-lockfile-auditor

Thanks for your interest. This project is new and small; contributions of
every size are welcome.

## Development setup

```bash
git clone https://github.com/saiprasadveluru139/mcp-lockfile-auditor.git
cd mcp-lockfile-auditor
pip install -e ".[dev]"
python -m pytest
```

The test suite covers stable hashing, the lockfile model, the audit
comparison and warning rules, and end-to-end snapshot/audit runs against
the bundled demo servers. All tests must pass before a change is merged.

## Trying your change end to end

```bash
mcp-lockfile-auditor snapshot --out /tmp/mcp.lock.json -- python3 examples/demo_server.py
mcp-lockfile-auditor audit --lockfile /tmp/mcp.lock.json -- python3 examples/demo_server.py
mcp-lockfile-auditor audit --lockfile /tmp/mcp.lock.json -- python3 examples/demo_server_changed.py
```

The first audit passes; the second fails and names the changes. If your
change alters either outcome on purpose, say so in the pull request and
update the tests and changelog.

## Ground rules

- **Names are written out in full.** Class names, field names, functions,
  and variables use complete descriptive words a new reader understands
  without a glossary — no cryptic abbreviations or single-letter names in
  public code.
- **The lockfile format is a public contract.** Lockfiles are committed to
  other people's repositories. Any format change needs a format-version
  bump, a migration note in the changelog, and a test that the old version
  is either still readable or rejected with a clear error.
- **No new runtime dependencies** without a discussion first; the tool's
  promise is that it installs anywhere Python 3.11+ runs.
- **Never call a tool during an audit.** The auditor only reads
  `tools/list`; executing an untrusted server's tools would defeat the
  purpose.

## Reporting bugs

Use the bug report template. If you can, include the lockfile (check it
for anything you do not want public first — it contains tool descriptions
and schemas verbatim) and the exact audit output.
