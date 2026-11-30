"""Structural validator for the mcp-security-audit Claude plugin.

Checks the things a directory review will reject on:
  - JSON files parse
  - plugin.json required fields + name convention
  - every skill dir has SKILL.md with valid frontmatter (name + description)
  - .mcp.json declares at least one server and every url is https
  - no obvious secrets committed
Exit code 0 = pass, 1 = fail.
"""
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
errors, warnings = [], []


def err(m):
    errors.append(m)


def warn(m):
    warnings.append(m)


def load_json(rel):
    p = os.path.join(ROOT, rel)
    if not os.path.exists(p):
        err("missing file: %s" % rel)
        return None
    try:
        with open(p, encoding="utf-8") as f:
            return json.load(f)
    except json.JSONDecodeError as e:
        err("%s: invalid JSON: %s" % (rel, e))
        return None


# 1. plugin.json
man = load_json(".claude-plugin/plugin.json")
if man:
    for field in ("name", "description", "version", "author", "license"):
        if not man.get(field):
            err("plugin.json: missing required field %r" % field)
    name = man.get("name", "")
    if not re.fullmatch(r"[a-z0-9]+(-[a-z0-9]+)*", name):
        err("plugin.json: name %r must be lowercase-hyphen" % name)
    if len(man.get("description", "")) < 40:
        err("plugin.json: description too short for directory review")
    if len(man.get("description", "")) > 1024:
        err("plugin.json: description exceeds 1024 chars")
    author = man.get("author")
    if isinstance(author, dict) and not author.get("name"):
        err("plugin.json: author.name missing")

# 2. .mcp.json
mcp = load_json(".mcp.json")
if mcp:
    servers = mcp.get("mcpServers") or {}
    if not servers:
        err(".mcp.json: no mcpServers declared")
    for sname, cfg in servers.items():
        url = (cfg or {}).get("url", "")
        if not url.startswith("https://"):
            err(".mcp.json: server %r url must be https, got %r" % (sname, url))
        if cfg.get("type") not in (None, "http", "sse"):
            warn(".mcp.json: server %r has unusual type %r" % (sname, cfg.get("type")))

# 3. skills
skills_dir = os.path.join(ROOT, "skills")
if not os.path.isdir(skills_dir):
    err("no skills/ directory")
else:
    found = 0
    for entry in sorted(os.listdir(skills_dir)):
        smd = os.path.join(skills_dir, entry, "SKILL.md")
        if not os.path.exists(smd):
            err("skills/%s: no SKILL.md" % entry)
            continue
        found += 1
        text = open(smd, encoding="utf-8").read()
        m = re.match(r"^---\n(.*?)\n---\n", text, re.S)
        if not m:
            err("skills/%s/SKILL.md: missing YAML frontmatter" % entry)
            continue
        fm = m.group(1)
        nm = re.search(r"^name:\s*(.+)$", fm, re.M)
        dm = re.search(r"^description:\s*([\s\S]+?)(?=^\w+:|\Z)", fm, re.M)
        if not nm:
            err("skills/%s/SKILL.md: frontmatter has no name" % entry)
        elif nm.group(1).strip() != entry:
            err("skills/%s/SKILL.md: frontmatter name %r != directory name"
                % (entry, nm.group(1).strip()))
        if not dm or len(dm.group(1).strip()) < 60:
            err("skills/%s/SKILL.md: description missing or too short" % entry)
        if len(text) > 20000:
            warn("skills/%s/SKILL.md: %d chars, consider splitting" % (entry, len(text)))
    if found == 0:
        err("skills/: no skills found")

# 4. docs
for rel in ("README.md", "LICENSE"):
    if not os.path.exists(os.path.join(ROOT, rel)):
        err("missing %s" % rel)

# 5. secret scan
SECRET_PATTERNS = [
    (r"sk-[A-Za-z0-9]{20,}", "OpenAI-style key"),
    (r"ghp_[A-Za-z0-9]{30,}", "GitHub PAT"),
    (r"AKIA[0-9A-Z]{16}", "AWS access key"),
    (r"-----BEGIN [A-Z ]*PRIVATE KEY-----", "private key"),
]
for dirpath, _, files in os.walk(ROOT):
    if "/.git" in dirpath:
        continue
    for fn in files:
        if not fn.endswith((".md", ".json", ".py", ".txt", ".yml", ".yaml")):
            continue
        p = os.path.join(dirpath, fn)
        try:
            content = open(p, encoding="utf-8", errors="replace").read()
        except OSError:
            continue
        for pat, label in SECRET_PATTERNS:
            if re.search(pat, content):
                err("%s: possible %s committed" % (os.path.relpath(p, ROOT), label))

print("plugin: %s@%s" % (man.get("name"), man.get("version")) if man else "plugin: ?")
for w in warnings:
    print("  WARN  %s" % w)
for e in errors:
    print("  FAIL  %s" % e)
print("\n%s (%d errors, %d warnings)"
      % ("PASS" if not errors else "FAIL", len(errors), len(warnings)))
sys.exit(0 if not errors else 1)
