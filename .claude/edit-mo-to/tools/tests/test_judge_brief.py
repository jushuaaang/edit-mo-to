"""The fresh outside judge before credits (realistic film method, stage 7)."""
import json
import shutil
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import director_check as dc  # noqa: E402
import judge_brief as jb  # noqa: E402

EX = Path(__file__).resolve().parents[1] / "examples" / "drama_director"


@pytest.fixture
def job(tmp_path):
    sb = tmp_path / "storyboard"
    sb.mkdir()
    d = json.loads((EX / "direction.json").read_text(encoding="utf-8"))
    d["method"] = "film"
    (sb / "direction.json").write_text(json.dumps(d), encoding="utf-8")
    shutil.copy(EX / "storyboard.json", sb / "storyboard.json")
    shutil.copy(EX / "prompts2.json", tmp_path / "prompts2.json")
    return tmp_path


def _verdict(job, **kw):
    v = {"verdict": "GO", "prompts_sha1": jb.sha1_of(job / "prompts2.json"), "must": [], "should": [], "not_checked": []}
    v.update(kw)
    (job / "storyboard" / "judge.json").write_text(json.dumps(v), encoding="utf-8")


def test_brief_lists_only_files(job):
    text, inputs = jb.build_brief(job)
    assert str(job / "prompts2.json") in inputs
    assert str(job / "storyboard" / "storyboard.json") in inputs
    assert "judge.json" in text and "MUST" in text
    assert "fresh" in text.lower()


def test_missing_verdict_blocks(job):
    assert "judge" in (dc._judge_ok(job, job / "prompts2.json") or "")


def test_fix_verdict_blocks(job):
    _verdict(job, verdict="FIX", must=["SB-3 camera side"])
    assert "MUST" in (dc._judge_ok(job, job / "prompts2.json") or "")


def test_stale_go_blocks(job):
    _verdict(job)
    p = job / "prompts2.json"
    p.write_text(p.read_text(encoding="utf-8") + "\n ", encoding="utf-8")
    assert "stale" in (dc._judge_ok(job, p) or "")


def test_go_with_matching_sha_passes(job):
    _verdict(job)
    assert dc._judge_ok(job, job / "prompts2.json") is None


def test_check_all_reports_missing_judge_for_film_jobs(job):
    r = dc.check_all(job)
    assert any("judge" in e for e in r["errors"])
