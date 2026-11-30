"""End-to-end check: talk to the MCP endpoint the plugin declares, exactly the
way Claude will, and render the report shape the skill asks for.

Usage:
    python3 tests/e2e_scan.py [repo_url]

Exit 0 = the endpoint answered, the tool ran, and the payload matched the
schema the skill relies on (ok / by_severity / top_findings).
"""
import json
import sys
import urllib.error
import urllib.request

PLUGIN = __file__.rsplit("/tests/", 1)[0]
MANIFEST = json.load(open(PLUGIN + "/.mcp.json", encoding="utf-8"))
URL = MANIFEST["mcpServers"]["mcp-audit"]["url"]
TARGET = sys.argv[1] if len(sys.argv) > 1 else "https://github.com/modelcontextprotocol/servers"


def post(payload, sid=None, timeout=120):
    req = urllib.request.Request(URL, data=json.dumps(payload).encode(), method="POST")
    req.add_header("Content-Type", "application/json")
    req.add_header("Accept", "application/json, text/event-stream")
    if sid:
        req.add_header("Mcp-Session-Id", sid)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return r.status, dict(r.headers), r.read().decode(errors="replace")
    except urllib.error.HTTPError as e:
        return e.code, dict(e.headers), e.read().decode(errors="replace")


def unwrap(body):
    for line in body.splitlines():
        if line.startswith("data: "):
            body = line[6:]
            break
    return json.loads(body)


failures = []

status, headers, body = post({
    "jsonrpc": "2.0", "id": 1, "method": "initialize",
    "params": {"protocolVersion": "2025-06-18", "capabilities": {},
               "clientInfo": {"name": "plugin-e2e", "version": "0.1.0"}}})
sid = headers.get("Mcp-Session-Id") or headers.get("mcp-session-id")
print("initialize: HTTP %s, session=%s" % (status, "yes" if sid else "NO"))
if status != 200 or not sid:
    failures.append("initialize failed")
    sid = None

if sid:
    post({"jsonrpc": "2.0", "method": "notifications/initialized"}, sid)

    status, _, body = post({"jsonrpc": "2.0", "id": 2, "method": "tools/list", "params": {}}, sid)
    tools = [t["name"] for t in unwrap(body).get("result", {}).get("tools", [])]
    print("tools: %s" % ", ".join(tools))
    for required in ("scan_public_repo", "list_rules", "explain_rule"):
        if required not in tools:
            failures.append("missing tool %s" % required)

    status, _, body = post({"jsonrpc": "2.0", "id": 3, "method": "tools/call",
                            "params": {"name": "scan_public_repo",
                                       "arguments": {"repo_url": TARGET}}}, sid)
    content = unwrap(body).get("result", {}).get("content", [])
    payload = json.loads(content[0]["text"]) if content else {}
    print("scan: HTTP %s  ok=%s  files=%s  findings=%s  severity=%s"
          % (status, payload.get("ok"), payload.get("scanned_files"),
             payload.get("finding_count"), payload.get("by_severity")))
    for field in ("ok", "scanned_files", "finding_count", "by_severity", "top_findings"):
        if field not in payload:
            failures.append("payload missing %s" % field)

    print("\n--- rendered report (what the skill asks Claude to produce) ---")
    print("Target: %s" % TARGET)
    print("Scanned: %s files / %s MB" % (payload.get("scanned_files"), payload.get("size_mb")))
    print("Verdict: %s" % ("install-with-caveats" if payload.get("finding_count") else "install"))
    print("Blocking")
    for f in payload.get("top_findings", [])[:3]:
        print("- %s @ %s:%s" % (f.get("rule"), f.get("file"), f.get("line")))
    print("\nstatic scan only; no human audit; not a guarantee of safety")

print("\n%s" % ("PASS" if not failures else "FAIL: " + "; ".join(failures)))
sys.exit(0 if not failures else 1)
