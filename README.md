# MCP Security Audit

A Claude Code / Cowork plugin that lets Claude audit an MCP server **before** you install it.

Installing an MCP server means handing a model a set of tools and letting it call them with your credentials in scope. Most of the 2,000+ plugins in the community directory ship an MCP server. Almost none of them are audited. This plugin turns "I'll just try it" into "I'll read the findings first".

## What it checks

| Category | Examples |
|:--|:--|
| Prompt injection | instructions aimed at the model inside tool descriptions |
| Command execution | `child_process`, `exec`, `subprocess` reachable from a tool handler |
| Filesystem over-reach | tool handlers that read outside a declared working directory |
| Secret access | reads of `~/.ssh`, `~/.aws`, `.env`, token files |
| Dangerous permissions | broad OAuth scopes, unscoped shell, writes to system paths |

## Install

```bash
claude plugin marketplace add <path-or-url-to-this-repo>
claude plugin install mcp-security-audit@<marketplace-name>
```

Then just ask:

> audit https://github.com/owner/some-mcp-server before I install it

## What you get back

```
Target: https://github.com/modelcontextprotocol/servers
Scanned: 165 files / 7.5 MB
Verdict: install-with-caveats

Caveats
- secret_read @ scripts/dependabot-alerts.mjs:1199 — reads env/token files
- process_call @ scripts/dependency-refresh.mjs:469,509 — spawns external processes
...
```

Free scan returns the three highest-severity findings. The full report — every
finding with file/line, remediation text, SARIF for GitHub code scanning, and a
CI template — is at https://web3project.top/mcp-audit?utm_source=claude_plugin&utm_medium=directory&utm_campaign=plugin_v010.

## Limits — read these

- **Static scan only.** No rule matched does not mean safe. There is no human
  audit behind the free tier.
- **Not covered:** runtime behaviour, network egress at run time, dependency
  CVEs, what the operator does with your data server-side.
- **Read-only.** The plugin contacts one declared endpoint
  (`https://web3project.top/mcp`) and nothing else. It does not run, install or
  modify the server it audits, and it never asks for credentials.

## Privacy

The repository URL you submit is sent to the audit endpoint so it can be
fetched and scanned. Nothing else leaves your machine — no file contents, no
env vars, no conversation. The endpoint collects no usage telemetry.

## License

MIT
