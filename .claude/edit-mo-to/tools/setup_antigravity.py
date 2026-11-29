"""Generate or refresh the Antigravity plugin for edit-mo-to on this computer.

Reads this machine's paths from `.claude/edit-mo-to/machine.json` (falling back to platform
defaults from `machine.py`) and builds `~/.gemini/config/plugins/edit-mo-to/` from
`.claude/skills/`, `.claude/agents/`, and `CLAUDE.md`. Read-only on `.claude/` so Claude Code
and Antigravity can share the same Video Editing folder without stepping on each other.

usage:
    .claude/edit-mo-to/run tools/setup_antigravity.py
    python .claude/edit-mo-to/tools/setup_antigravity.py [--root DIR] [--plugin-dir DIR]
                                                         [--mcp-servers DIR] [--node PATH]
                                                         [--capcut-url URL]
"""
from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import sys
from pathlib import Path

TOOLS = Path(__file__).resolve().parent
if str(TOOLS) not in sys.path:
    sys.path.insert(0, str(TOOLS))

SKILLS_TO_SYNC = ("edit-mo-to", "practice-muna")

TOOL_MAP: dict[str, list[str]] = {
    "Read": ["read_file"],
    "Glob": ["read_file"],
    "Grep": ["read_file"],
    "Edit": ["edit_file"],
    "MultiEdit": ["edit_file"],
    "Write": ["write_file"],
    "Bash": ["run_command", "manage_task"],
    "WebSearch": ["search_web"],
    "WebFetch": ["search_web"],
}

ALL_DEFAULT_TOOLS = [
    "read_file",
    "edit_file",
    "write_file",
    "run_command",
    "manage_task",
    "search_web",
]


def _default_paths(root: Path) -> dict[str, str]:
    home = Path.home()
    if sys.platform == "win32":
        py = str(root / ".claude" / "edit-mo-to" / "tools" / ".venv" / "Scripts" / "python.exe")
        drafts = str(home / "AppData/Local/CapCut/User Data/Projects/com.lveditor.draft")
    else:
        py = str(root / ".claude" / "edit-mo-to" / "tools" / ".venv" / "bin" / "python")
        drafts = str(home / "Movies/CapCut/User Data/Projects/com.lveditor.draft")
    return {
        "root": str(root),
        "python": py,
        "mcp_servers": str(home / "mcp-servers"),
        "tmp": str(home / "mcp-servers" / "tmp"),
        "capcut_drafts": drafts,
    }


def load_paths(root: Path, mcp_servers_override: str | None = None) -> dict[str, str]:
    cfg = _default_paths(root)
    machine_json = root / ".claude" / "edit-mo-to" / "machine.json"
    if machine_json.is_file():
        data = json.loads(machine_json.read_text(encoding="utf-8"))
        for key in ("root", "python", "mcp_servers", "tmp", "capcut_drafts"):
            if key in data and data[key]:
                cfg[key] = str(data[key])
    if mcp_servers_override:
        cfg["mcp_servers"] = str(mcp_servers_override)
    return cfg


def _posix(p: str | Path) -> str:
    return Path(p).as_posix()


def _split_frontmatter(text: str) -> tuple[dict[str, str], str]:
    m = re.match(r"^---\r?\n(.*?)\r?\n---\r?\n?(.*)$", text, re.S)
    if not m:
        return {}, text
    raw_fm, body = m.group(1), m.group(2)
    fm: dict[str, str] = {}
    for line in raw_fm.splitlines():
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        if ":" in line:
            k, v = line.split(":", 1)
            fm[k.strip()] = v.strip()
    return fm, body


def _yaml_quote(value: str) -> str:
    escaped = value.replace("\\", "\\\\").replace('"', '\\"')
    return f'"{escaped}"'


def _map_tools(raw_tools: str | None) -> tuple[list[str], list[str]]:
    if not raw_tools:
        return list(ALL_DEFAULT_TOOLS), []
    mapped: list[str] = []
    notes: list[str] = []
    has_mcp = False
    for item in [t.strip() for t in raw_tools.split(",") if t.strip()]:
        if item.startswith("mcp__"):
            has_mcp = True
            continue
        targets = TOOL_MAP.get(item)
        if targets:
            for t in targets:
                if t not in mapped:
                    mapped.append(t)
        else:
            notes.append(f"dropped unknown tool grant: {item}")
    if has_mcp and "call_mcp_tool" not in mapped:
        mapped.append("call_mcp_tool")
        notes.append("mapped mcp__capcut__* grants to call_mcp_tool")
    return mapped, notes


def _runtime_preamble(paths: dict[str, str]) -> str:
    root = _posix(paths["root"])
    mcp_servers = _posix(paths["mcp_servers"])
    tmp = _posix(paths["tmp"])
    capcut_drafts = _posix(paths["capcut_drafts"])
    capcut_check = (
        'tasklist /FI "IMAGENAME eq CapCut.exe"'
        if sys.platform == "win32"
        else "pgrep -x CapCut"
    )
    return (
        "> **Antigravity Runtime Notes (read first):**\n"
        "> - **Mode:** Chat mode only (the Edit Mo To companion app is off). Skip `launch.py`, `job.py`, `wait.py`, and `job.py say`.\n"
        f"> - **Paths:** Resolve `{{root}}` = `{root}`, `{{mcp_servers}}` = `{mcp_servers}`, `{{tmp}}` = `{tmp}`, `{{capcut_drafts}}` = `{capcut_drafts}` (from `{{root}}/.claude/edit-mo-to/machine.json`). If the current workspace is not `{{root}}`, run workflow scripts from `{{root}}`.\n"
        "> - **Clickable ⛔ gates:** At every ⛔ stop with clear choices (B-roll source, generator, model, storyboard yes/no, captions choice, review action), use Antigravity's `ask_question` tool so the editor can click answers instead of typing; display checklists and shot tables in chat right before asking.\n"
        "> - **Live progress:** Use `update_steps` to track the workflow steps so the editor always sees where the video stands.\n"
        "> - **Subagents:** Dispatch agents with `invoke_subagent` using `TypeName` = `ugc`, `broll`, `claymation`, `pixar`, `product-ad`, `drama`, `editor`, `qa`, or `motion-designer` (pass resolved paths, keep `Model: \"inherit\"` unless requested, and skip Claude's `job.py models`).\n"
        f"> - **Auto-check CapCut:** Before asking the editor to quit CapCut at a write gate, check `{capcut_check}` first — only ask them to quit if CapCut is actually running.\n"
        "> - **Prompt sheets & session titles:** After `prompt_sheet.py`, show the shot table and a clickable `file://` link to the generated HTML. Skip Claude's `set_session_title` / `mcp__ccd_session_mgmt__set_session_title` / `/rename` instructions.\n"
        "> - **Updates:** When the editor says `\"update edit-mo-to\"`, run `tools/update.py` as usual — it automatically refreshes this Antigravity plugin after pulling."
    )


def _write_plugin_json(plugin_dir: Path) -> None:
    manifest = {
        "name": "edit-mo-to",
        "displayName": "Edit Mo To",
        "version": "1.0.0",
        "description": (
            "End-to-end client video editing workflow for CapCut (UGC, B-roll, claymation, Pixar, "
            "product ads, drama), with style, editor, QA, and motion-designer agents plus the CapCut MCP server."
        ),
        "suggestedPrompts": [
            "Start a new client video using /edit-mo-to",
            "Run a 10-second practice video with /practice-muna",
            "Update edit-mo-to",
        ],
    }
    (plugin_dir / "plugin.json").write_text(
        json.dumps(manifest, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )


def _write_mcp_config(
    plugin_dir: Path, mcp_servers: Path, node_cmd: str, capcut_url: str
) -> Path:
    launcher = mcp_servers / "capcut-start.mjs"
    config = {
        "mcpServers": {
            "capcut": {
                "command": node_cmd,
                "args": [str(launcher)],
                "env": {
                    "CAPCUT_API_URL": capcut_url,
                },
            }
        }
    }
    (plugin_dir / "mcp_config.json").write_text(
        json.dumps(config, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )
    return launcher


def _sync_skills(claude_dir: Path, plugin_dir: Path, preamble: str) -> list[str]:
    synced: list[str] = []
    skills_dst_root = plugin_dir / "skills"
    for skill_name in SKILLS_TO_SYNC:
        src_dir = claude_dir / "skills" / skill_name
        if not src_dir.is_dir():
            continue
        dst_dir = skills_dst_root / skill_name
        if dst_dir.exists():
            shutil.rmtree(dst_dir)
        shutil.copytree(src_dir, dst_dir)

        skill_md = dst_dir / "SKILL.md"
        fm, body = _split_frontmatter(skill_md.read_text(encoding="utf-8"))
        desc = fm.get("description") or f"Workflow skill {skill_name}"
        header = (
            "---\n"
            f"name: {skill_name}\n"
            f"description: {_yaml_quote(desc)}\n"
            "---\n\n"
            f"{preamble}\n\n"
        )
        skill_md.write_text(header + body.lstrip("\r\n"), encoding="utf-8")
        synced.append(skill_name)
    return synced


def _sync_agents(claude_dir: Path, plugin_dir: Path) -> tuple[list[str], list[str]]:
    synced: list[str] = []
    notes: list[str] = []
    src_dir = claude_dir / "agents"
    dst_dir = plugin_dir / "agents"
    if dst_dir.exists():
        shutil.rmtree(dst_dir)
    dst_dir.mkdir(parents=True, exist_ok=True)
    if not src_dir.is_dir():
        return synced, notes

    for src_file in sorted(src_dir.glob("*.md")):
        fm, body = _split_frontmatter(src_file.read_text(encoding="utf-8"))
        name = fm.get("name") or src_file.stem
        desc = fm.get("description") or f"edit-mo-to subagent {name}"
        tools, tool_notes = _map_tools(fm.get("tools"))
        for n in tool_notes:
            notes.append(f"{name}: {n}")
        out = (
            "---\n"
            f"name: {name}\n"
            f"description: {_yaml_quote(desc)}\n"
            "subagent: true\n"
            "mainAgent: false\n"
            f"tools: [{', '.join(tools)}]\n"
            "---\n\n"
            + body.lstrip("\r\n")
        )
        (dst_dir / f"{name}.md").write_text(out, encoding="utf-8")
        synced.append(name)
    return synced, notes


def _sync_rules(root: Path, plugin_dir: Path, paths: dict[str, str]) -> tuple[str | None, list[str]]:
    src_claude_md = root / "CLAUDE.md"
    if not src_claude_md.is_file():
        return None, []
    lines = src_claude_md.read_text(encoding="utf-8").splitlines()
    kept: list[str] = []
    notes: list[str] = []
    for line in lines:
        if "**Name the session**" in line or "set_session_title" in line:
            notes.append("removed Claude-specific session renaming rule (set_session_title / /rename)")
            continue
        kept.append(line)

    dst_dir = plugin_dir / "rules"
    dst_dir.mkdir(parents=True, exist_ok=True)
    root_posix = _posix(paths["root"])
    rule_content = (
        "---\n"
        "trigger: model_decision\n"
        f'description: {_yaml_quote(f"Workflow rules for edit-mo-to client video editing in {root_posix} and CapCut project builds.")}\n'
        "---\n\n"
        f"> Scope: applies when working on `edit-mo-to`, `/practice-muna`, or video projects under `{root_posix}`.\n\n"
        + "\n".join(kept).strip()
        + "\n"
    )
    rule_path = dst_dir / "edit-mo-to.md"
    rule_path.write_text(rule_content, encoding="utf-8")
    return "rules/edit-mo-to.md", notes


def setup(
    root: Path,
    plugin_dir: Path | None = None,
    mcp_servers: Path | None = None,
    node_cmd: str | None = None,
    capcut_url: str = "http://localhost:9001",
) -> dict:
    root = Path(root).resolve()
    claude_dir = root / ".claude"
    if not claude_dir.is_dir():
        return {"ok": False, "error": f".claude folder not found under {root}"}

    paths = load_paths(root, str(mcp_servers) if mcp_servers else None)
    target = Path(plugin_dir) if plugin_dir else Path.home() / ".gemini" / "config" / "plugins" / "edit-mo-to"
    target.mkdir(parents=True, exist_ok=True)

    resolved_node = node_cmd or shutil.which("node") or "node"
    _write_plugin_json(target)
    launcher = _write_mcp_config(target, Path(paths["mcp_servers"]), resolved_node, capcut_url)

    preamble = _runtime_preamble(paths)
    skills = _sync_skills(claude_dir, target, preamble)
    agents, agent_notes = _sync_agents(claude_dir, target)
    rule, rule_notes = _sync_rules(root, target, paths)

    notes = agent_notes + rule_notes
    if not launcher.is_file():
        notes.append(f"capcut-start.mjs not found at {launcher} yet; finish the CapCut MCP server setup")

    return {
        "ok": True,
        "plugin_dir": _posix(target),
        "root": _posix(paths["root"]),
        "mcp_servers": _posix(paths["mcp_servers"]),
        "node": resolved_node,
        "capcut_launcher": _posix(launcher),
        "capcut_launcher_exists": launcher.is_file(),
        "skills": skills,
        "agents": agents,
        "rule": rule,
        "notes": notes,
    }


def main(argv: list[str]) -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    p = argparse.ArgumentParser(description="Build or refresh the edit-mo-to Antigravity plugin.")
    p.add_argument("--root", default=str(TOOLS.parents[2]), help="Path to the Video Editing repo root")
    p.add_argument("--plugin-dir", default=None, help="Target Antigravity plugin directory")
    p.add_argument("--mcp-servers", default=None, help="Override mcp_servers folder")
    p.add_argument("--node", default=None, help="Override node executable path")
    p.add_argument("--capcut-url", default=os.environ.get("CAPCUT_API_URL", "http://localhost:9001"))
    args = p.parse_args(argv)
    res = setup(
        root=Path(args.root),
        plugin_dir=Path(args.plugin_dir) if args.plugin_dir else None,
        mcp_servers=Path(args.mcp_servers) if args.mcp_servers else None,
        node_cmd=args.node,
        capcut_url=args.capcut_url,
    )
    print(json.dumps(res, indent=1, ensure_ascii=False))
    raise SystemExit(0 if res["ok"] else 1)


if __name__ == "__main__":
    main(sys.argv[1:])
