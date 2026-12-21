"""Fixes from the final review of the realistic drama film method (each test failed first)."""
import copy
import hashlib
import json
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import director_check as dc  # noqa: E402
import judge_brief as jb  # noqa: E402
import take_check as tc  # noqa: E402

EXF = Path(__file__).resolve().parents[1] / "examples" / "drama_film"


@pytest.fixture
def film(tmp_path):
    job = tmp_path / "job"
    shutil.copytree(EXF, job)
    return job


def _load(p):
    return json.loads(Path(p).read_text(encoding="utf-8"))


# C1: prompts kept outside the video folder ({tmp}/reports/<job>/prompts2.json)

def test_brief_with_external_prompts_lists_them(film, tmp_path):
    ext = tmp_path / "reports" / "prompts2.json"
    ext.parent.mkdir()
    shutil.move(film / "prompts2.json", ext)
    text, inputs = jb.build_brief(film, prompts=[ext])
    assert str(ext) in inputs
    assert hashlib.sha1(ext.read_bytes()).hexdigest() in text
    assert jb.verdict_path(film, ext).name in text


def test_judge_ok_finds_verdict_for_external_prompts(film, tmp_path):
    ext = tmp_path / "reports" / "prompts2.json"
    ext.parent.mkdir()
    shutil.move(film / "prompts2.json", ext)
    (film / "storyboard" / "judge.json").unlink()
    assert dc._judge_ok(film, ext)
    sha = jb.sha1_of(ext)
    jb.verdict_path(film, ext).write_text(json.dumps({"verdict": "GO", "prompts_sha1": sha, "must": []}))
    assert dc._judge_ok(film, ext) is None
    assert dc.check_all(film, prompts=ext)["ok"], dc.check_all(film, prompts=ext)["errors"]


def test_check_all_film_without_prompts_says_so(film):
    (film / "prompts2.json").unlink()
    r = dc.check_all(film)
    assert any("--prompts" in e for e in r["errors"])


# I1: the agent's own `prompts` CLI run loads cast/words.json

def test_cli_prompts_loads_word_locks(film, capsys):
    p = _load(film / "prompts2.json")
    b = _load(film / "storyboard" / "storyboard.json")
    sb2 = next(x for x in b["beats"] if x["id"] == "SB-2")
    sb2["line"] = sb2["direction"]["dialogue"][0]["text"] = "Just my Wanderlink travels."
    (film / "storyboard" / "storyboard.json").write_text(json.dumps(b))
    c2 = next(x for x in p["prompts"] if x.get("beat") == "SB-2")
    c2["dialogue"] = "Just my Wonder-link travels."
    c2["action"] = c2["action"].replace("Just my travels.", "Just my Wonder-link travels.")
    (film / "prompts2.json").write_text(json.dumps(p))
    w = _load(film / "cast" / "words.json")
    w["Wanderlink"]["say"] = "Wonder-link"
    (film / "cast" / "words.json").write_text(json.dumps(w))
    dc.main(["prompts", str(film / "prompts2.json"), "--storyboard", str(film / "storyboard" / "storyboard.json")])
    out = capsys.readouterr().out
    assert "C2: spoken words" not in out


# I2: take_check accepts a hard word heard in one of its `hear` forms

def test_hear_form_counts_as_the_script_word():
    hard = {"Rosabella": {"say": "Rozabella", "hear": ["rosabella", "rozabella"]}}
    r = tc.score_words("I love Rosabella.", tc.tokens("i love rozabella"), tc.tokens("i love rozabella"), hard)
    assert r["verdict"] == "PASS", r


# I3: two scenes on the same set are separate scenes

def test_scenes_sharing_a_set_are_not_pooled(film):
    b = _load(film / "storyboard" / "storyboard.json")
    d = _load(film / "storyboard" / "direction.json")
    for x in b["beats"]:
        x["direction"]["scene_id"] = "S1"
    new = copy.deepcopy(next(x for x in b["beats"] if x["id"] == "SB-2"))
    new["id"] = "SB-7"
    new["direction"].update(scene_id="S2", shot="close-up", start="next morning, Dad alone at the counter",
                            last_frame="Dad smiles at the counter")
    b["beats"].append(new)
    b["scenes"]["S2"] = {"set": "SET-1", "feel": ["calm", "calm"], "turn": "SB-7",
                         "ladder": {"setup": "close-up", "conflict": "close-up", "turn": "close-up"},
                         "line_180": "same", "holds": []}
    b["beats"].append({"id": "SB-7R", "role": "reaction", "line": "",
                       "direction": dict(copy.deepcopy(next(x for x in b["beats"] if x["id"] == "SB-3R")["direction"]),
                                         scene_id="S2")})
    errs = dc.check_storyboard(b, d)["errors"]
    assert not any(e.startswith("SB-7:") and "last_frame" in e for e in errs), errs
    assert not any("tighter than the turn SB-3" in e for e in errs), errs


# I4: product and set words are not blocked

@pytest.mark.parametrize("phrase", ["a sugar-free vitamin stick", "rubs in the hand cream",
                                    "sits on the arm of the sofa", "at the foot of the bed"])
def test_normal_wording_is_not_blocked(film, phrase):
    p = _load(film / "prompts2.json")
    c2 = next(x for x in p["prompts"] if x.get("beat") == "SB-2")
    c2["setting"] = c2["setting"] + ", " + phrase
    r = dc.check_prompts(p, _load(film / "storyboard" / "storyboard.json"), _load(film / "storyboard" / "direction.json"))
    assert not any(e.startswith("C2") and ("negating" in e or "owner" in e) for e in r["errors"]), r["errors"]


def test_appearance_free_still_blocked(film):
    p = _load(film / "prompts2.json")
    c2 = next(x for x in p["prompts"] if x.get("beat") == "SB-2")
    c2["subject"] = c2["subject"] + ", wrinkle-free face"
    r = dc.check_prompts(p, _load(film / "storyboard" / "storyboard.json"), _load(film / "storyboard" / "direction.json"))
    assert any(e.startswith("C2") and "negating" in e for e in r["errors"])


# I5: the floor only widens a genre's shot range

def test_floor_never_narrows_shot_range():
    reg = dc.load_registry()
    lo, hi = dc.shot_range(reg["genres"]["tragedy"], dc.look_floor(reg, "realistic"))
    assert lo == 1.0 and hi == 6.0


# M5 (upgraded): prop states compare normalised text

def test_prop_state_ignores_punctuation_and_case(film):
    p = _load(film / "prompts2.json")
    c2 = next(x for x in p["prompts"] if x.get("beat") == "SB-2")
    c2["action"] = c2["action"].replace("in Dad's right hand.", "IN DAD'S RIGHT  HAND!")
    r = dc.check_prompts(p, _load(film / "storyboard" / "storyboard.json"), _load(film / "storyboard" / "direction.json"))
    assert not any(e.startswith("C2") and "prop state" in e for e in r["errors"]), r["errors"]


# M1 (upgraded): camera side checked per shot inside an in-clip-cuts prompt

def test_camera_side_checked_per_shot(film):
    p = _load(film / "prompts2.json")
    c = next(x for x in p["prompts"] if isinstance(x.get("beats"), list))
    first, second = c["action"].split("Hard cut.")
    c["action"] = ("the officer looks screen-LEFT. " + first
                   + "Hard cut. the camera stands at her RIGHT side, she looks screen-RIGHT. " + second)
    r = dc.check_prompts(p, _load(film / "storyboard" / "storyboard.json"), _load(film / "storyboard" / "direction.json"))
    assert not any("camera side" in e for e in r["errors"]), r["errors"]


# M6 (upgraded): a clip with no audio stream is a silent take, not a crash

def test_clip_without_audio_is_silent(tmp_path):
    clip = tmp_path / "silent.mp4"
    subprocess.run(["ffmpeg", "-v", "error", "-f", "lavfi", "-i", "color=c=black:s=64x64:d=1", "-y", str(clip)], check=True)
    assert tc.has_audio(clip) is False
