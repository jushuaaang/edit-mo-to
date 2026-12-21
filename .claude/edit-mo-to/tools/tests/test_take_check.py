"""Per-clip take choice (realistic film method, stage 9): the scoring rules, without loading any model."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import take_check as tc  # noqa: E402

LINE = "Just my travels to Paris."


def _h(text):
    return tc.tokens(text)


def test_all_words_heard_passes():
    assert tc.score_words(LINE, _h("just my travels to paris"), _h("Just my travels to Paris"), {})["verdict"] == "PASS"


def test_missing_word_in_both_fails():
    r = tc.score_words(LINE, _h("just my travels"), _h("just my travels"), {})
    assert r["verdict"] == "FAIL" and "paris" in r["missing"]


def test_missing_in_one_model_checks():
    r = tc.score_words(LINE, _h("just my travels to paris"), _h("just my travels to"), {})
    assert r["verdict"] == "CHECK"


def test_added_word_in_both_fails():
    r = tc.score_words(LINE, _h("i just my travels to paris"), _h("i just my travels to paris"), {})
    assert r["verdict"] == "FAIL" and "i" in r["added"]


def test_fillers_ignored():
    r = tc.score_words(LINE, _h("uh just my travels to paris"), _h("um just my travels to paris oh"), {})
    assert r["verdict"] == "PASS"


def test_line_said_twice_fails():
    r = tc.score_words("Hello there.", _h("hello there hello there"), _h("hello there hello there"), {})
    assert r["verdict"] == "FAIL"


def test_hard_word_needs_hear_form():
    hard = {"Rosabella": {"say": "Rozabella", "hear": ["rosabella"]}}
    line = "Try Rosabella today."
    ok = tc.score_words(line, _h("try rosabella today"), _h("try rosabella today"), hard)
    bad = tc.score_words(line, _h("try rose abella today"), _h("try rosella today"), hard)
    assert ok["verdict"] == "PASS"
    assert bad["verdict"] == "FAIL" and bad["hard_missing"] == ["Rosabella"]


def test_dollar_digits_normalised():
    assert tc.tokens("$600") == ["six", "hundred", "dollars"]
    assert tc.score_words("Six hundred dollars.", _h("$600."), _h("six hundred dollars"), {})["verdict"] == "PASS"


def test_voice_thresholds():
    assert tc.score_voice(0.62, {"CHAR-2": 0.20}, 2.0) == "PASS"
    assert tc.score_voice(0.38, {"CHAR-2": 0.20}, 2.0) == "CHECK"
    assert tc.score_voice(0.62, {"CHAR-2": 0.20}, 0.7) == "CHECK"     # under 1 s: too short to judge
    assert tc.score_voice(0.25, {"CHAR-2": 0.10}, 2.0) == "FAIL"
    assert tc.score_voice(None, {}, 2.0) == "SKIP"


def test_closer_to_other_character_fails():
    assert tc.score_voice(0.50, {"CHAR-2": 0.58}, 2.0) == "FAIL"


def test_silent_take_skips_speech_checks():
    assert tc.score_words("", [], ["you"], {})["verdict"] == "PASS"
    assert tc.score_words("", _h("thank you"), _h("thank you"), {})["verdict"] == "CHECK"


def test_verdict_combines_parts():
    assert tc.verdict({"words": "PASS", "voice": "SKIP", "lips": "PASS"}) == "PASS"
    assert tc.verdict({"words": "PASS", "voice": "CHECK", "lips": "PASS"}) == "CHECK"
    assert tc.verdict({"words": "FAIL", "voice": "PASS", "lips": "CHECK"}) == "FAIL"


def test_lip_lag_grades():
    assert tc.score_lips(0.0, 30) == "PASS"
    assert tc.score_lips(2 / 30, 30) == "CHECK"
    assert tc.score_lips(-3 / 30, 30) == "FAIL"
    assert tc.score_lips(None, 30) == "SKIP"
