"""Cast, voice and word locks (realistic film method, stage 6)."""
import copy
import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import director_check as dc  # noqa: E402
import drama_lock as dl  # noqa: E402

EX = Path(__file__).resolve().parents[1] / "examples" / "drama_director"


@pytest.fixture
def job(tmp_path):
    (tmp_path / "storyboard").mkdir()
    (tmp_path / "cast").mkdir()
    d = json.loads((EX / "direction.json").read_text(encoding="utf-8"))
    d["method"] = "film"
    d["hard_words"] = ["Eiffel"]
    (tmp_path / "storyboard" / "direction.json").write_text(json.dumps(d), encoding="utf-8")
    speakers = sorted({r["character"] for r in d["script"] if r.get("character") not in (None, "VO")})
    voices = {c: {"profile": "a plain voice", "ref": f"cast/{c}.mp4", "ref_s": 12.0, "generator": "flow"} for c in speakers}
    (tmp_path / "cast" / "voices.json").write_text(json.dumps(voices), encoding="utf-8")
    product = d["brief"]["product"].split(":")[0].strip()
    wordsj = {"Eiffel": {"say": "Eye-fell", "hear": ["eiffel"], "speaker": speakers[0], "status": "locked"},
              product: {"say": product, "hear": [product.lower()], "speaker": speakers[0], "status": "locked"}}
    (tmp_path / "cast" / "words.json").write_text(json.dumps(wordsj), encoding="utf-8")
    return tmp_path


def _write(job, name, data):
    (job / "cast" / name).write_text(json.dumps(data), encoding="utf-8")


def _read(job, name):
    return json.loads((job / "cast" / name).read_text(encoding="utf-8"))


def test_complete_locks_pass(job):
    r = dl.check(job)
    assert r["ok"], r["errors"]


def test_missing_voice_entry_errors(job):
    v = _read(job, "voices.json")
    v.pop(sorted(v)[0])
    _write(job, "voices.json", v)
    assert any("voices.json" in e for e in dl.check(job)["errors"])


def test_seedance_sample_too_short_errors(job):
    v = _read(job, "voices.json")
    k = sorted(v)[0]
    v[k].update(generator="seedance", ref_s=6.0)
    _write(job, "voices.json", v)
    assert any("9.5" in e for e in dl.check(job)["errors"])


def test_flow_ref_null_warns_until_pilot(job):
    v = _read(job, "voices.json")
    k = sorted(v)[0]
    v[k].update(ref=None, ref_s=None)
    _write(job, "voices.json", v)
    r = dl.check(job)
    assert r["ok"] and any("pilot" in w for w in r["warnings"])


def test_hard_word_needs_entry(job):
    w = _read(job, "words.json")
    w.pop("Eiffel")
    _write(job, "words.json", w)
    assert any("Eiffel" in e for e in dl.check(job)["errors"])


def test_digits_in_lines_warn(job):
    p = job / "storyboard" / "direction.json"
    d = json.loads(p.read_text(encoding="utf-8"))
    row = next(r for r in d["script"] if r.get("character"))
    row["text"] = "It costs 600 dollars."
    p.write_text(json.dumps(d), encoding="utf-8")
    assert any("numbers as words" in w for w in dl.check(job)["warnings"])


def test_hard_word_match_ignores_case_and_punctuation():
    assert dl.normalise("ROZABELLA,") == dl.normalise("Rozabella")
    assert dl.has_word("He said ROZABELLA, twice.", "Rozabella")
    assert not dl.has_word("Rozabellas", "Rozabella")


def _prompt_with_hat_word(spoken):
    board = json.loads((EX / "storyboard.json").read_text(encoding="utf-8"))
    d = json.loads((EX / "direction.json").read_text(encoding="utf-8"))
    p = json.loads((EX / "prompts2.json").read_text(encoding="utf-8"))
    d["method"] = "film"
    sb2 = next(b for b in board["beats"] if b["id"] == "SB-2")
    line = "Just my Eiffel travels."
    sb2["line"] = line
    sb2["direction"]["dialogue"][0]["text"] = line
    c2 = next(x for x in p["prompts"] if x.get("beat") == "SB-2")
    c2["dialogue"] = spoken
    c2["action"] = c2["action"].replace("Just my travels.", spoken)
    words = {"Eiffel": {"say": "Eye-fell", "hear": ["eiffel"], "speaker": "CHAR-1", "status": "locked"}}
    return dc.check_prompts(p, board, d, word_locks=words)


def test_plain_hard_word_in_prompt_errors():
    r = _prompt_with_hat_word("Just my Eiffel travels.")
    assert any("C2" in e and "Eye-fell" in e for e in r["errors"])


def test_locked_spelling_passes_script_match():
    r = _prompt_with_hat_word("Just my Eye-fell travels.")
    assert not any("C2" in e and ("Eye-fell" in e or "differ" in e) for e in r["errors"])


def test_product_name_is_the_name_not_the_description(job):
    p = job / "storyboard" / "direction.json"
    d = json.loads(p.read_text(encoding="utf-8"))
    d["brief"]["product"] = "Zestro: a fictional fizzy vitamin stick"
    p.write_text(json.dumps(d), encoding="utf-8")
    w = _read(job, "words.json")
    w = {k: v for k, v in w.items() if k == "Eiffel"}
    w["Zestro"] = {"say": "Zestro", "hear": ["zestro"], "speaker": "CHAR-1"}
    _write(job, "words.json", w)
    assert dl.check(job)["ok"], dl.check(job)["errors"]
