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
        "---\nname: edit-mo-to\ndescription: Main video workflow\n---\n\n# edit-mo-to\nBody.\n",
        encoding="utf-8",
    )
    (root / ".claude" / "skills" / "edit-mo-to" / "reference" / "steps.md").write_text(
        "# steps\n", encoding="utf-8"
    )
    (root / ".claude" / "skills" / "practice-muna" / "SKILL.md").write_text(
        "---\nname: practice-muna\ndescription: Practice workflow\n---\n\n# practice\n",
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
    assert set(res["skills"]) == {"edit-mo-to", "practice-muna"}
    assert set(res["agents"]) == {"editor", "qa"}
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
    assert repo.as_posix() in skill_text

    editor_md = (plugin / "agents" / "editor.md").read_text(encoding="utf-8")
    assert "subagent: true" in editor_md
    assert "mainAgent: false" in editor_md
    assert "call_mcp_tool" in editor_md
    assert "model:" not in editor_md
    assert "maxTurns:" not in editor_md

    qa_md = (plugin / "agents" / "qa.md").read_text(encoding="utf-8")
    assert "tools: [read_file, run_command, manage_task]" in qa_md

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
