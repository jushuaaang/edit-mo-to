import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import setup_antigravity as sa


def _make_fake_repo(root: Path, mcp_servers: Path) -> None:
    (root / ".claude" / "skills" / "edit-mo-to" / "reference").mkdir(parents=True)
    (root / ".claude" / "skills" / "practice-muna").mkdir(parents=True)
    (root / ".claude" / "agents").mkdir(parents=True)
    (root / ".claude" / "edit-mo-to").mkdir(parents=True)

    (root / ".claude" / "skills" / "edit-mo-to" / "SKILL.md").write_text(
        "---\nname: edit-mo-to\ndescription: Main video workflow\n---\n\n"
        "# edit-mo-to\n"
        "- **Chat mode**: keep this line.\n"
        "- **GUI (app mode only).** Drop this whole block.\n"
        "  - **Gates:** app gate details.\n"
        "  - **Inbox:** app inbox details.\n"
        "- **Language:** keep this rule.\n"
        "## The 12 steps\n"
        "1. Brief.\n"
        "   - **Brief from the app:** drop this sub-bullet.\n"
        "2. Study the brief.\n"
        "## Generate for me (only where turned on)\n"
        "Drop this whole section.\n",
        encoding="utf-8",
    )
    (root / ".claude" / "skills" / "edit-mo-to" / "reference" / "steps.md").write_text(
        "# steps\n", encoding="utf-8"
    )
    (root / ".claude" / "skills" / "practice-muna" / "SKILL.md").write_text(
        "---\nname: practice-muna\ndescription: Practice workflow\n---\n\n"
        "# practice\n"
        "## Before step 1 (app mode)\n"
        "App only instructions.\n"
        "## The practice\n"
        "Keep this section.\n",
        encoding="utf-8",
    )
    (root / ".claude" / "agents" / "editor.md").write_text(
        "---\nname: editor\ndescription: Builds CapCut drafts\ntools: Read, Write, Bash, mcp__capcut__capcut_create_draft\nmodel: sonnet\nmaxTurns: 40\n---\n\nEditor body.\n",
        encoding="utf-8",
    )
    (root / ".claude" / "agents" / "qa.md").write_text(
        "---\nname: qa\ndescription: Checks builds\ntools: Read, Grep, Glob, Bash\nmodel: sonnet\n---\n\nQA body.\n",
        encoding="utf-8",
    )
    (root / ".claude" / "agents" / "ugc.md").write_text(
        "---\nname: ugc\ndescription: UGC style agent\ntools: Read, Grep, Glob, Bash\nmodel: inherit\n---\n\nUGC body.\n",
        encoding="utf-8",
    )
    (root / "CLAUDE.md").write_text(
        "# Video Editing workflow\n- Keep things clean.\n- **Name the session** via set_session_title.\n",
        encoding="utf-8",
    )
    (root / ".claude" / "edit-mo-to" / "machine.json").write_text(
        json.dumps(
            {
                "root": str(root),
                "mcp_servers": str(mcp_servers),
                "tmp": str(mcp_servers / "tmp"),
                "capcut_drafts": str(root / "drafts"),
            }
        ),
        encoding="utf-8",
    )
    mcp_servers.mkdir(parents=True, exist_ok=True)
    (mcp_servers / "capcut-start.mjs").write_text("// launcher\n", encoding="utf-8")


def test_setup_generates_valid_plugin_bundle(tmp_path):
    repo = tmp_path / "Video Editing"
    mcp = tmp_path / "mcp-servers"
    plugin = tmp_path / "plugins" / "edit-mo-to"
    _make_fake_repo(repo, mcp)

    res = sa.setup(root=repo, plugin_dir=plugin, node_cmd="/usr/local/bin/node")
    assert res["ok"] is True
    assert res["capcut_launcher_exists"] is True
    assert res["app_bloat_chars_stripped"] > 0
    assert set(res["skills"]) == {"edit-mo-to", "practice-muna"}
    assert set(res["agents"]) == {"editor", "qa", "ugc"}
    assert res["rule"] == "rules/edit-mo-to.md"

    manifest = json.loads((plugin / "plugin.json").read_text(encoding="utf-8"))
    assert manifest["name"] == "edit-mo-to"
    assert len(manifest["suggestedPrompts"]) == 3

    mcp_cfg = json.loads((plugin / "mcp_config.json").read_text(encoding="utf-8"))
    capcut = mcp_cfg["mcpServers"]["capcut"]
    assert capcut["command"] == "/usr/local/bin/node"
    assert capcut["args"] == [str(mcp / "capcut-start.mjs")]
    assert capcut["env"] == {"CAPCUT_API_URL": "http://localhost:9001"}

    assert (plugin / "skills" / "edit-mo-to" / "reference" / "steps.md").is_file()
    skill_text = (plugin / "skills" / "edit-mo-to" / "SKILL.md").read_text(encoding="utf-8")
    assert "Antigravity Runtime Notes" in skill_text
    assert 'Model: "flash"' in skill_text
    assert "image-generator" in skill_text
    assert repo.as_posix() in skill_text
    assert "keep this line" in skill_text and "keep this rule" in skill_text
    assert "2. Study the brief." in skill_text
    assert "Drop this whole block" not in skill_text
    assert "app gate details" not in skill_text
    assert "Brief from the app" not in skill_text
    assert "Drop this whole section" not in skill_text

    practice_text = (plugin / "skills" / "practice-muna" / "SKILL.md").read_text(encoding="utf-8")
    assert "Keep this section." in practice_text
    assert "App only instructions." not in practice_text

    editor_md = (plugin / "agents" / "editor.md").read_text(encoding="utf-8")
    assert "subagent: true" in editor_md
    assert "mainAgent: false" in editor_md
    assert "call_mcp_tool" in editor_md
    assert "model:" not in editor_md
    assert "maxTurns:" not in editor_md

    qa_md = (plugin / "agents" / "qa.md").read_text(encoding="utf-8")
    assert "tools: [read_file, run_command, manage_task]" in qa_md
    assert "Antigravity Viewer Gut-Check & Multimodal QA" in qa_md

    ugc_md = (plugin / "agents" / "ugc.md").read_text(encoding="utf-8")
    assert "write_file" in ugc_md
    assert "Creative Craft & Watchability (Antigravity)" in ugc_md

    rule_md = (plugin / "rules" / "edit-mo-to.md").read_text(encoding="utf-8")
    assert "trigger: model_decision" in rule_md
    assert "set_session_title" not in rule_md
    assert "Keep things clean." in rule_md


def test_setup_warns_when_capcut_launcher_missing(tmp_path):
    repo = tmp_path / "Video Editing"
    mcp = tmp_path / "mcp-servers"
    plugin = tmp_path / "plugins" / "edit-mo-to"
    _make_fake_repo(repo, mcp)
    (mcp / "capcut-start.mjs").unlink()

    res = sa.setup(root=repo, plugin_dir=plugin, node_cmd="node")
    assert res["ok"] is True
    assert res["capcut_launcher_exists"] is False
    assert any("capcut-start.mjs not found" in n for n in res["notes"])


def test_edit_lahat_is_claude_code_only(tmp_path):
    repo = tmp_path / "Video Editing"
    mcp = tmp_path / "mcp-servers"
    plugin = tmp_path / "plugins" / "edit-mo-to"
    _make_fake_repo(repo, mcp)
    (repo / ".claude" / "skills" / "edit-lahat").mkdir(parents=True)
    (repo / ".claude" / "skills" / "edit-lahat" / "SKILL.md").write_text(
        "---\nname: edit-lahat\ndescription: Autopilot\n---\n\n# edit-lahat\n", encoding="utf-8")
    (repo / "CLAUDE.md").write_text(
        "# Video Editing workflow\n- Keep things clean.\n"
        "- **/edit-lahat** is autopilot edit-mo-to (`.claude/skills/edit-lahat/SKILL.md`): Claude does it all.\n"
        "- Name its sessions the same as `/edit-mo-to`.\n", encoding="utf-8")
    (repo / ".claude" / "agents" / "qa.md").write_text(
        "---\nname: qa\ndescription: Checks builds\ntools: Read, Bash\n---\n\nQA body.\n"
        "## edit-lahat (autopilot)\nOnly when the dispatch says `edit-lahat: true`.\n1. Music: FAIL.\n"
        "## Output\nKeep the output rules.\n", encoding="utf-8")

    res = sa.setup(root=repo, plugin_dir=plugin, node_cmd="/usr/local/bin/node")
    assert res["ok"] is True
    assert "edit-lahat" not in res["skills"]
    assert not (plugin / "skills" / "edit-lahat").exists()

    rule_md = (plugin / "rules" / "edit-mo-to.md").read_text(encoding="utf-8")
    assert "skills/edit-lahat/SKILL.md" not in rule_md
    assert "Keep things clean." in rule_md
    assert "edit-lahat is Claude Code only" in rule_md

    qa_md = (plugin / "agents" / "qa.md").read_text(encoding="utf-8")
    assert "edit-lahat: true" not in qa_md
    assert "Keep the output rules." in qa_md
    assert "QA body." in qa_md
