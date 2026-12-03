"""/edit-lahat (autopilot edit-mo-to) is documented: the skill names the edit-lahat tools, stays chat only,
and CLAUDE.md and the qa agent know about it (edit-lahat plan, Task 6)."""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
SKILL = ROOT / ".claude" / "skills" / "edit-lahat" / "SKILL.md"
QA = ROOT / ".claude" / "agents" / "qa.md"


def _text(p: Path) -> str:
    return p.read_text(encoding="utf-8")


def test_skill_exists_with_its_name():
    assert SKILL.is_file()
    head = _text(SKILL).split("---")[1]
    assert "\nname: edit-lahat\n" in head


def test_skill_names_the_autopilot_tools():
    s = _text(SKILL)
    for needle in ("takes.py", "--strict", "qa_check.py timelines", "--from-clips", "captions_style", "x1"):
        assert needle in s, needle


def test_skill_is_chat_only():
    s = _text(SKILL)
    for needle in ("job.py gate", "wait.py"):
        assert needle not in s, needle


def test_claude_md_mentions_edit_lahat():
    assert "/edit-lahat" in _text(ROOT / "CLAUDE.md")


def test_qa_has_an_edit_lahat_section():
    q = _text(QA)
    assert "edit-lahat" in q and "qa_check.py timelines" in q


def test_editor_has_an_edit_lahat_section_with_from_clips():
    e = _text(ROOT / ".claude" / "agents" / "editor.md")
    assert "## edit-lahat" in e
    sec = e.split("## edit-lahat", 1)[1].split("\n## ", 1)[0]
    assert "`edit-lahat: true`" in sec and "--from-clips" in sec


def test_skill_puts_the_music_in_plan2():
    s = _text(SKILL)
    assert '"volume": 0.1' in s and "edit-lahat: true" in s


def test_qa_fails_a_timeline_without_music():
    sec = _text(QA).split("## edit-lahat", 1)[1].split("\n## ", 1)[0]
    assert "no music" in sec


def test_skill_collects_takes_by_name_and_qcs_only_that_file():
    s = _text(SKILL)
    for needle in ("--only", "--batch", "_t<n>", "-r<k>"):
        assert needle in s, needle


def test_skill_has_no_separate_add_captions_dispatch():
    s = _text(SKILL)
    assert "action: add-captions" not in s
    assert "no separate add-captions dispatch" in s
