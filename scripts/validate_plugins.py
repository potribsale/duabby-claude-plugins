#!/usr/bin/env python3
"""Check the marketplace and plugin files of this repository.

Run from the repository root:  python3 scripts/validate_plugins.py
Exits 1 and lists every problem found, or 0 when everything is fine.

Checks:
  * every *.json file in the repo is valid JSON;
  * .claude-plugin/marketplace.json has the required fields and unique plugin names;
  * each listed plugin's folder has .claude-plugin/plugin.json whose name and
    version match the marketplace entry, and whose icon file exists;
  * .mcp.json (if present) lists servers with a type and a url or command;
  * every skills/<name>/SKILL.md has YAML frontmatter with `name` equal to the
    folder name (kebab-case, <= 64 chars) and a non-empty `description`
    (<= 1024 chars, no angle brackets).
"""
import json
import os
import re
import sys
from pathlib import Path

try:
    import yaml
except ImportError:  # pragma: no cover
    sys.exit("PyYAML is required: pip install pyyaml")

ROOT = Path(__file__).resolve().parent.parent
KEBAB = re.compile(r"^[a-z0-9]+(-[a-z0-9]+)*$")
SEMVER = re.compile(r"^\d+\.\d+\.\d+(?:-[0-9A-Za-z.-]+)?(?:\+[0-9A-Za-z.-]+)?$")

errors: list[str] = []


def err(path: Path, msg: str) -> None:
    errors.append(f"{path.relative_to(ROOT)}: {msg}")


def load_json(path: Path):
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError) as e:
        err(path, f"invalid JSON: {e}")
        return None


def check_all_json() -> None:
    for path in sorted(ROOT.rglob("*.json")):
        if ".git" in path.parts or "node_modules" in path.parts:
            continue
        load_json(path)


def check_skill(skill_md: Path) -> None:
    text = skill_md.read_text(encoding="utf-8")
    m = re.match(r"^---\r?\n(.*?)\r?\n---\r?\n", text, re.S)
    if not m:
        err(skill_md, "missing YAML frontmatter (file must start with '---')")
        return
    try:
        meta = yaml.safe_load(m.group(1))
    except yaml.YAMLError as e:
        err(skill_md, f"frontmatter is not valid YAML: {e}")
        return
    if not isinstance(meta, dict):
        err(skill_md, "frontmatter must be a YAML mapping")
        return

    folder = skill_md.parent.name
    name = meta.get("name")
    if not isinstance(name, str) or not name.strip():
        err(skill_md, "frontmatter 'name' is missing or empty")
    else:
        if not KEBAB.match(name):
            err(skill_md, f"name '{name}' must be kebab-case (a-z, 0-9, '-')")
        if len(name) > 64:
            err(skill_md, f"name is {len(name)} chars, max 64")
        if name != folder:
            err(skill_md, f"name '{name}' must match folder name '{folder}'")

    desc = meta.get("description")
    if not isinstance(desc, str) or not desc.strip():
        err(skill_md, "frontmatter 'description' is missing or empty")
    else:
        if len(desc) > 1024:
            err(skill_md, f"description is {len(desc)} chars, max 1024")
        if "<" in desc or ">" in desc:
            err(skill_md, "description must not contain angle brackets")

    if not text[m.end():].strip():
        err(skill_md, "skill body is empty")


def check_mcp(mcp_path: Path) -> None:
    data = load_json(mcp_path)
    if data is None:
        return
    servers = data.get("mcpServers") if isinstance(data, dict) else None
    if not isinstance(servers, dict) or not servers:
        err(mcp_path, "'mcpServers' must be a non-empty object")
        return
    for sname, cfg in servers.items():
        if not isinstance(cfg, dict):
            err(mcp_path, f"server '{sname}' must be an object")
            continue
        stype = cfg.get("type", "stdio")
        if stype in ("http", "sse"):
            url = cfg.get("url")
            if not isinstance(url, str) or not url.startswith("https://"):
                err(mcp_path, f"server '{sname}' needs an https 'url'")
        elif stype == "stdio":
            if not cfg.get("command"):
                err(mcp_path, f"server '{sname}' needs a 'command'")
        else:
            err(mcp_path, f"server '{sname}' has unknown type '{stype}'")


def check_plugin(entry: dict, mp_path: Path) -> None:
    pname = entry.get("name")
    source = entry.get("source")
    if not isinstance(source, str):
        # Remote sources (github/url objects) are not checked here.
        return
    pdir = (ROOT / source).resolve()
    if not pdir.is_dir():
        err(mp_path, f"plugin '{pname}': source folder '{source}' not found")
        return
    pj_path = pdir / ".claude-plugin" / "plugin.json"
    if not pj_path.is_file():
        err(mp_path, f"plugin '{pname}': {pj_path.relative_to(ROOT)} not found")
        return
    pj = load_json(pj_path)
    if not isinstance(pj, dict):
        return

    if pj.get("name") != pname:
        err(pj_path, f"name '{pj.get('name')}' differs from marketplace entry '{pname}'")
    if not isinstance(pj.get("name"), str) or not KEBAB.match(pj.get("name", "")):
        err(pj_path, "name must be kebab-case")
    version = pj.get("version")
    if version is not None and not (isinstance(version, str) and SEMVER.match(version)):
        err(pj_path, f"version '{version}' is not semver (X.Y.Z)")
    if "version" in entry and entry["version"] != version:
        err(mp_path, f"plugin '{pname}': version {entry['version']} differs from plugin.json {version}")
    if "description" in entry and "description" in pj and entry["description"] != pj["description"]:
        err(mp_path, f"plugin '{pname}': description differs from plugin.json")
    icon = pj.get("icon")
    if isinstance(icon, str) and not (pdir / icon).is_file():
        err(pj_path, f"icon file '{icon}' not found")

    mcp = pdir / ".mcp.json"
    if mcp.is_file():
        check_mcp(mcp)

    skills_dir = pdir / "skills"
    if skills_dir.is_dir():
        for sub in sorted(p for p in skills_dir.iterdir() if p.is_dir()):
            skill_md = sub / "SKILL.md"
            if skill_md.is_file():
                check_skill(skill_md)
            else:
                err(sub, "skill folder has no SKILL.md")


def check_marketplace() -> None:
    mp_path = ROOT / ".claude-plugin" / "marketplace.json"
    if not mp_path.is_file():
        errors.append(".claude-plugin/marketplace.json not found")
        return
    mp = load_json(mp_path)
    if not isinstance(mp, dict):
        return
    if not isinstance(mp.get("name"), str) or not KEBAB.match(mp.get("name", "")):
        err(mp_path, "'name' must be a kebab-case string")
    owner = mp.get("owner")
    if not isinstance(owner, dict) or not owner.get("name"):
        err(mp_path, "'owner.name' is required")
    plugins = mp.get("plugins")
    if not isinstance(plugins, list) or not plugins:
        err(mp_path, "'plugins' must be a non-empty list")
        return
    seen = set()
    for entry in plugins:
        if not isinstance(entry, dict) or not entry.get("name") or not entry.get("source"):
            err(mp_path, "each plugin needs 'name' and 'source'")
            continue
        if entry["name"] in seen:
            err(mp_path, f"duplicate plugin name '{entry['name']}'")
        seen.add(entry["name"])
        check_plugin(entry, mp_path)


def main() -> int:
    check_all_json()
    check_marketplace()
    if errors:
        print(f"Found {len(errors)} problem(s):")
        in_ci = os.environ.get("GITHUB_ACTIONS") == "true"
        for e in errors:
            # In GitHub Actions, emit an annotation so it shows on the PR.
            print(f"::error::{e}" if in_ci else f"  - {e}")
        return 1
    print("All plugin and marketplace checks passed.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
