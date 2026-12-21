"""Generate or refresh the Antigravity plugin for edit-mo-to on this computer.

Reads this machine's paths from `.claude/edit-mo-to/machine.json` (falling back to platform
defaults from `machine.py`) and builds `~/.gemini/config/plugins/edit-mo-to/` from
`.claude/skills/`, `.claude/agents/`, and `CLAUDE.md`. Read-only on `.claude/` so Claude Code
and Antigravity can share the same Video Editing folder without stepping on each other.

Antigravity-only enhancements applied during generation (Claude Code files stay untouched):
  - Strips turned-off companion-app boilerplate from generated SKILL.md files (~40-50% fewer tokens)
  - Adds Antigravity runtime notes (flash/inherit model tiering, batched clickable ask_question
    gates, live update_steps checklist, auto CapCut check, fast-path first builds, optional
    image-generator storyboards, and native Gemini video/audio inspection)
  - Grants write_file to all style agents for clean JSON writing
  - Injects Creative Craft & Watchability guidance into style agents and Viewer Gut-Check +
    native multimodal video/audio QA into the qa agent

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
STYLE_AGENTS = {"broll", "claymation", "drama", "pixar", "product-ad", "ugc"}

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

# Line prefixes that start companion-app-only blocks in SKILL.md (stripped in Antigravity chat mode)
_APP_BLOCK_STARTERS = (
    "- **Switching to the app mid-way**",
    "- **Open the GUI",
    "**Picking a video up mid-way",
    "- **GUI (app mode only).",
    "   - **Brief from the app:**",
    "- **App mode:**",
    "- **App mode** (`/edit-mo-to-app`",
)

_APP_SECTION_HEADINGS = (
    "## Generate for me (only where turned on)",
    "## Before step 1 (app mode)",
)

STYLE_CRAFT_SECTION = """
## Creative Craft & Watchability (Antigravity)
Follow these craft rules whenever the client brief does not override them:
- **0–1.5s Visual Hook & Hook Variety:** Open every hook with an immediate visual pattern-interrupt (mid-motion action, split-screen contrast, prop reveal, or bold kinetic stat/badge) so viewers stop scrolling before finishing line 1. Across multi-hook timelines, vary the visual format (e.g., H1 proof/before-after, H2 tight UGC pain-point close-up, H3 bold claim + motion card), not just the opening sentence.
- **Dynamic Pacing Curve & 3–5s Visual Shifts:** Shape cut rhythm to the story — faster in the 0–5s hook (1.2–2.0s), steadier in the middle (2.5–4.0s with subtle 1.0→1.12x emphasis punch-ins and J/L cuts), and tight again on the product reveal/CTA. Never let a talking head sit static past ~3.5s without a motivated shift (punch-in, B-roll cutaway, or speaker-cutout graphic).
- **Sound Design & Music Arc:** Plan an energy lift at the problem→solution / product reveal turn instead of flat background music. Layer purposeful SFX beyond transition whooshes (subtle risers into reveals, crisp micro-pops on UI/stat cards, light foley under AI B-roll) and preserve natural 0.10–0.15s micro-breaths before punchlines.
- **Visual Cohesion & Emotional Storytelling:** Keep one consistent Visual Mood/Lighting Lock across AI and client clips (e.g., cool/flat for the problem → warm/bright for the solution). Prefer relatable visual contrast and micro-stories over literal 1:1 B-roll. Focus motion graphics on 3–5 peak moments (hook claim, mechanism/proof, offer/CTA) and use speaker cutout (text behind host) on 1–2 hero lines.
""".strip()

QA_MULTIMODAL_SECTION = """
## Antigravity Viewer Gut-Check & Multimodal QA
- **Viewer Gut-Check (watchability, not just rule compliance):** At `script`, `prompts`, and `build` gates, add a brief `watchability` check covering: (1) does 0–3s visually stop the scroll, (2) are there any flat/boring stretches >3.5s without a visual shift, (3) does the product reveal feel earned with an energy/audio lift, and (4) does the CTA land cleanly? Flag real watchability weak spots as `OPEN` suggestions with concrete fixes (never override explicit brief rules).
- **Native Video & Audio Inspection:** You can read `.mp4`, `.mov`, and `.mp3` files directly via `read_file`. Use contact sheets for fast overview, and inspect actual video/audio directly on flagged AI clips (`qc_clips.py` FLAGs), lip-sync talking clips, and rendered HyperFrames `.mov` overlays to catch AI morphing, hand/face jitter, lip-sync drift, and clipped entrances/exits that static thumbnails miss.
""".strip()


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


def _map_tools(raw_tools: str | None, agent_name: str = "") -> tuple[list[str], list[str]]:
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
    if agent_name in STYLE_AGENTS and "write_file" not in mapped:
        mapped.append("write_file")
        notes.append("added write_file for clean prompts2.json / plan2.json writes")
    if has_mcp and "call_mcp_tool" not in mapped:
        mapped.append("call_mcp_tool")
        notes.append("mapped mcp__capcut__* grants to call_mcp_tool")
    return mapped, notes


def _strip_app_mode_bloat(body: str) -> tuple[str, int]:
    """Remove companion-app-only sections/bullets from SKILL.md for Antigravity chat mode."""
    lines = body.splitlines()
    out: list[str] = []
    skip_section = False
    skip_indent_gt: int | None = None
    removed_chars = 0

    for line in lines:
        stripped = line.lstrip()
        indent = len(line) - len(stripped)

        if skip_section:
            if stripped.startswith("## "):
                skip_section = False
            else:
                removed_chars += len(line) + 1
                continue

        if any(stripped.startswith(h) for h in _APP_SECTION_HEADINGS):
            skip_section = True
            removed_chars += len(line) + 1
            continue

        if skip_indent_gt is not None:
            if not stripped or indent > skip_indent_gt:
                removed_chars += len(line) + 1
                continue
            skip_indent_gt = None

        if any(line.startswith(prefix) for prefix in _APP_BLOCK_STARTERS):
            skip_indent_gt = indent
            removed_chars += len(line) + 1
            continue

        out.append(line)

    cleaned = re.sub(r"\n{3,}", "\n\n", "\n".join(out)).strip() + "\n"
    return cleaned, removed_chars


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
        "> - **Mode:** Chat mode only (companion app instructions stripped to save tokens). Skip `launch.py`, `job.py`, `wait.py`, and `job.py say`.\n"
        f"> - **Paths:** Resolve `{{root}}` = `{root}`, `{{mcp_servers}}` = `{mcp_servers}`, `{{tmp}}` = `{tmp}`, `{{capcut_drafts}}` = `{capcut_drafts}` (from `{{root}}/.claude/edit-mo-to/machine.json`). If the current workspace is not `{{root}}`, run workflow scripts from `{{root}}`.\n"
        "> - **Batched clickable ⛔ gates:** Use Antigravity's `ask_question` tool at ⛔ stops with clear choices, batching related questions (e.g., B-roll source + generator + model) into one clickable screen; display checklists and shot tables in chat right above.\n"
        "> - **Live progress:** Use `update_steps` to track workflow phases so the editor always sees where the video stands.\n"
        "> - **Subagent model tiering:** Dispatch via `invoke_subagent` with `TypeName` = `ugc`, `broll`, `claymation`, `pixar`, `product-ad`, `drama`, `editor`, `qa`, or `motion-designer` (skip Claude's `job.py models`). Use `Model: \"flash\"` for mechanical runs (`editor` and delta `qa`) and `Model: \"inherit\"` for creative/visual runs (style agents, `motion-designer`, full visual `qa`). Fan out multi-hook timelines in parallel.\n"
        "> - **Native video & audio inspection:** In Step 2 (reference videos), watch the reference `.mp4`/`.mov` directly with `read_file` to judge real cut rhythm, camera energy, motion easing, and audio pacing. In Step 7, inspect flagged AI clips, lip-sync clips, and rendered HyperFrames `.mov` overlays directly with `read_file`.\n"
        "> - **Optional in-chat storyboards:** At Step 3 (`Storyboard first?`), offer via `ask_question` to auto-generate `CHAR-n` / `SB-n` images using Antigravity's built-in `image-generator` subagent, or generate them externally from the prompt sheet.\n"
        f"> - **Auto-check CapCut & fast-path first builds:** Before asking the editor to quit CapCut at a write gate, check `{capcut_check}` first — only ask if CapCut is actually running. For straightforward first builds (no patching/recovery), you may run `build_project.py build` + `qa_check.py build` directly, reserving `editor` for revisions, patches, and error recovery.\n"
        "> - **Creative quality bar:** Enforce a scroll-stopping 0–1.5s visual hook, dynamic pacing curve (no static talking heads >3.5s), problem→solution music/SFX arc, consistent visual mood across clips, and a Viewer Gut-Check before CapCut.\n"
        "> - **Prompt sheets & updates:** After `prompt_sheet.py`, show the shot table and a clickable `file://` link to the generated HTML. Skip Claude's `set_session_title` / `/rename`. On `\"update edit-mo-to\"`, run `tools/update.py` (it auto-refreshes this plugin)."
    )


def _write_plugin_json(plugin_dir: Path) -> None:
    manifest = {
        "name": "edit-mo-to",
        "displayName": "Edit Mo To",
        "version": "1.1.0",
        "description": (
            "End-to-end client video editing workflow for CapCut (UGC, B-roll, claymation, Pixar, "
            "product ads, drama), enhanced for Antigravity with Gemini multimodal QA, creative craft "
            "rules, model tiering, and the CapCut MCP server."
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


CLAUDE_ONLY = "edit-lahat"   # Claude Code only (editor 2026-12-22): never exported to Antigravity
CLAUDE_ONLY_NOTE = ("- **edit-lahat is Claude Code only.** It is not available in Antigravity: if the editor asks for "
                    "it here, say so and offer `/edit-mo-to` instead; never read or follow `.claude/skills/edit-lahat/`.")


def _strip_claude_only(body: str) -> str:
    """Drop every markdown section whose heading names a Claude-Code-only skill, up to the next heading of the
    same or a higher level."""
    out, skip_level = [], None
    for line in body.splitlines(keepends=True):
        m = re.match(r"^(#{1,6})\s", line)
        if m:
            level = len(m.group(1))
            if skip_level is not None and level <= skip_level:
                skip_level = None
            if skip_level is None and CLAUDE_ONLY in line.lower():
                skip_level = level
                continue
        if skip_level is None:
            out.append(line)
    return "".join(out)


def _sync_skills(claude_dir: Path, plugin_dir: Path, preamble: str) -> tuple[list[str], int]:
    synced: list[str] = []
    total_trimmed = 0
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
        cleaned_body, trimmed = _strip_app_mode_bloat(_strip_claude_only(body))
        total_trimmed += trimmed
        desc = fm.get("description") or f"Workflow skill {skill_name}"
        header = (
            "---\n"
            f"name: {skill_name}\n"
            f"description: {_yaml_quote(desc)}\n"
            "---\n\n"
            f"{preamble}\n\n"
        )
        skill_md.write_text(header + cleaned_body.lstrip("\r\n"), encoding="utf-8")
        synced.append(skill_name)
    return synced, total_trimmed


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
        tools, tool_notes = _map_tools(fm.get("tools"), agent_name=name)
        for n in tool_notes:
            notes.append(f"{name}: {n}")

        extra_section = ""
        if name in STYLE_AGENTS:
            extra_section = "\n\n" + STYLE_CRAFT_SECTION + "\n"
        elif name == "qa":
            extra_section = "\n\n" + QA_MULTIMODAL_SECTION + "\n"

        out = (
            "---\n"
            f"name: {name}\n"
            f"description: {_yaml_quote(desc)}\n"
            "subagent: true\n"
            "mainAgent: false\n"
            f"tools: [{', '.join(tools)}]\n"
            "---\n\n"
            + _strip_claude_only(body).lstrip("\r\n").rstrip()
            + extra_section
            + ("\n" if not extra_section else "")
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
        if CLAUDE_ONLY in line.lower():
            notes.append("removed the Claude-Code-only edit-lahat rule")
            continue
        kept.append(line)
    kept.append(CLAUDE_ONLY_NOTE)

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
    skills, trimmed_chars = _sync_skills(claude_dir, target, preamble)
    agents, agent_notes = _sync_agents(claude_dir, target)
    rule, rule_notes = _sync_rules(root, target, paths)

    notes = agent_notes + rule_notes
    if trimmed_chars:
        notes.append(f"stripped {trimmed_chars} chars of disabled companion-app boilerplate from skills")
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
        "app_bloat_chars_stripped": trimmed_chars,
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
