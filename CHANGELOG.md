# Changelog

## 0.1.0 — 2026-11-30

First cut.

- Bundles the `mcp-audit` MCP server (`https://web3project.top/mcp`) as an
  HTTP MCP server for Claude Code / Cowork.
- Adds the `audit-mcp-server` skill: resolve target → scan → rank → explain →
  read the tool-description surface → write a verdict report.
- Skill encodes the limits up front: static scan only, no human audit, no
  guarantee of safety, never run the audited server.
- `tests/validate_plugin.py` — structural check (manifest, frontmatter,
  https-only endpoints, secret scan).
- `tests/e2e_scan.py` — real call against the declared endpoint, renders the
  report shape the skill asks for.
