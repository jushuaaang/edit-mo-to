"""Realistic drama 'film method' checks (spec docs/superpowers/specs/2026-12-22-realistic-drama-film-method-design.md)."""
import copy
import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import director_check as dc  # noqa: E402

EX = Path(__file__).resolve().parents[1] / "examples" / "drama_director"


@pytest.fixture
def direction():
    return json.loads((EX / "direction.json").read_text(encoding="utf-8"))


@pytest.fixture
def board():
    return json.loads((EX / "storyboard.json").read_text(encoding="utf-8"))


def _talk_beat(board):
    return next(x for x in board["beats"] if (x.get("direction") or {}).get("dialogue"))


def _fast_line(board, direction, look):
    b, d = copy.deepcopy(board), copy.deepcopy(direction)
    b["look"] = d["look"] = look
    beat = _talk_beat(b)
    beat["direction"]["duration_s"] = 2.0
    text = "one two three four five six seven"          # 3.5 words/s
    beat["direction"]["dialogue"][0]["text"] = text
    beat["line"] = text
    return dc.check_storyboard(b, d)


# --- Task 1: the look floor ----------------------------------------------------

def test_look_floor_registry():
    reg = dc.load_registry()
    assert dc.look_floor(reg, "realistic")["talk_wps"] == 4.0
    assert dc.look_floor(reg, "realistic")["film_wps"] == 2.9
    assert dc.look_floor(reg, "pixar") is None


def test_realistic_shot_wps_uses_talk_rate(board, direction):
    r = _fast_line(board, direction, "realistic")
    assert not any("words in" in e for e in r["errors"])


def test_pixar_keeps_genre_wps(board, direction):
    r = _fast_line(board, direction, "pixar")
    assert any("words in" in e for e in r["errors"])


def test_profiles_still_complete_with_looks_key():
    assert dc.check_profiles() == []


# --- Task 2: the realistic look module and the supplement template ---------------

def test_context_pack_realistic_look_included():
    import context_pack as cp
    text, names = cp._build("drama", None, "google-flow", cp.ROOT, look="realistic")
    assert "look:realistic" in names
    assert "one face per character" in text
    assert "Hard cut" in text            # the in-clip cuts template for Flow


def test_supplement_transformation_profile_complete():
    reg = dc.load_registry()
    assert reg["genres"]["supplement-transformation"]["family"] == "commercial"
    assert dc.check_profiles() == []


# --- Task 3: world lock + script risks (check_direction) ------------------------

def _film_set(sid="SET-1"):
    return {"id": sid, "name": "Kitchen", "description": "small kitchen", "lighting": "low sun from the window",
            "geometry": "counter left, table right",
            "walls": {"N": "window over the sink", "E": "fridge and back door", "S": "doorway to the hall",
                      "W": "stove and shelf"},
            "floor": "worn oak boards",
            "light": "low warm sun through the north window, frame-left of the table, 3:1, the hall falls to shadow",
            "cameras": [{"id": "K1", "faces": "N", "behind": "ONLY the window over the sink",
                         "not": "NO fridge, NO stove"}]}


def _film(direction, method="film"):
    d = copy.deepcopy(direction)
    d["look"] = "realistic"
    if method:
        d["method"] = method
    d["sets"] = [dict(s, **_film_set(s["id"])) for s in d["sets"]]
    return d


def test_film_direction_with_full_sets_passes(direction):
    r = dc.check_direction(_film(direction))
    assert r["ok"], r["errors"]


def test_film_set_needs_four_walls_floor_light_cameras(direction):
    d = _film(direction)
    s = d["sets"][0]
    del s["walls"]["W"], s["floor"]
    s["cameras"] = []
    errs = dc.check_direction(d)["errors"]
    assert any("walls" in e and "W" in e for e in errs)
    assert any("floor" in e for e in errs)
    assert any("camera" in e for e in errs)


def test_camera_needs_behind_and_not(direction):
    d = _film(direction)
    del d["sets"][0]["cameras"][0]["not"]
    assert any("'not'" in e for e in dc.check_direction(d)["errors"])


def test_mood_light_is_error(direction):
    d = _film(direction)
    d["sets"][0]["light"] = "dramatic moody lighting"
    assert any("light" in e and "physical" in e for e in dc.check_direction(d)["errors"])


def test_old_realistic_job_warns_not_errors(direction):
    d = _film(direction, method=None)
    del d["sets"][0]["floor"]
    r = dc.check_direction(d)
    assert r["ok"]
    assert any("floor" in w for w in r["warnings"])


def test_stock_phrase_without_risk_warns(direction):
    d = _film(direction)
    row = next(x for x in d["script"] if x.get("character"))
    row["text"] = "There's a lot of boxes here."
    r = dc.check_direction(d)
    assert any("a lot of" in w and "script_risks" in w for w in r["warnings"])
    d["script_risks"] = [{"n": row["n"], "risk": "stock", "note": "may drop 'a'"}]
    assert not any("a lot of" in w for w in dc.check_direction(d)["warnings"])


# --- Task 4: beat map, shot table, chains (check_storyboard) ---------------------

def _film_board(board, direction):
    d = _film(direction)
    b = copy.deepcopy(board)
    b["look"] = "realistic"
    main = [x for x in b["beats"] if x.get("role") != "reaction"]
    for i, x in enumerate(b["beats"]):
        dr = x["direction"]
        dr["camera_id"] = "K1"
        dr["eyeline"] = "screen-left"
        dr["others"] = "nobody else moves"
    for i, x in enumerate(main):
        x["direction"]["start"] = f"state {i}"
        x["direction"]["last_frame"] = f"state {i + 1}"
    b["scenes"] = {"S1": {"set": "SET-1", "feel": ["calm", "caught"], "turn": "SB-3",
                          "ladder": {"setup": "medium", "conflict": "medium", "turn": "medium"},
                          "line_180": "CHAR-1 looks screen-left, CHAR-2 screen-right", "holds": []}}
    return b, d


def _film_errs(b, d):
    return dc.check_storyboard(b, d)["errors"]


def test_film_board_baseline_has_no_film_errors(board, direction):
    b, d = _film_board(board, direction)
    errs = [e for e in _film_errs(b, d) if "start" in e or "camera_id" in e or "turn" in e or "chain" in e]
    assert errs == []


def test_start_must_copy_previous_last_frame(board, direction):
    b, d = _film_board(board, direction)
    main = [x for x in b["beats"] if x.get("role") != "reaction"]
    main[2]["direction"]["start"] = "somewhere else"
    assert any(e.startswith(main[2]["id"]) and "start" in e for e in _film_errs(b, d))


def test_overlay_beats_skipped_in_start_chain(board, direction):
    b, d = _film_board(board, direction)
    for x in b["beats"]:
        if x.get("role") == "reaction":
            x["direction"]["start"] = "unrelated"
            x["direction"]["last_frame"] = "unrelated"
    assert not any("start" in e for e in _film_errs(b, d))


def test_camera_id_must_be_registered(board, direction):
    b, d = _film_board(board, direction)
    b["beats"][0]["direction"]["camera_id"] = "Z9"
    assert any("Z9" in e for e in _film_errs(b, d))


def test_tightest_size_only_on_turn(board, direction):
    b, d = _film_board(board, direction)
    main = [x for x in b["beats"] if x.get("role") != "reaction"]
    main[1]["direction"]["shot"] = "ecu"                 # tighter than the turn, before it
    assert any("turn" in e and "tight" in e for e in _film_errs(b, d))


def test_turn_needs_listener_reaction(board, direction):
    b, d = _film_board(board, direction)
    talk = [x for x in b["beats"] if x.get("role") != "reaction" and x["direction"].get("dialogue")]
    b["scenes"]["S1"]["turn"] = talk[-1]["id"]
    b["beats"] = [x for x in b["beats"] if x.get("role") != "reaction"]
    assert any("reaction" in e and talk[-1]["id"] in e for e in _film_errs(b, d))


def test_chain_missing_link_errors(board, direction):
    b, d = _film_board(board, direction)
    main = [x for x in b["beats"] if x.get("role") != "reaction"]
    main[0]["direction"]["chain"] = {"id": "drop", "link": "cause", "sound": "slip"}
    main[1]["direction"]["chain"] = {"id": "drop", "link": "landing", "sound": "clack"}   # motion missing
    assert any("chain" in e and "motion" in e for e in _film_errs(b, d))


def test_prop_teleport_is_error_in_film_method(board, direction):
    b, d = _film_board(board, direction)
    main = [x for x in b["beats"] if x.get("role") != "reaction"]
    main[1]["direction"]["props"] = {"Eiffel Tower hat": "on the counter"}
    assert any("Eiffel Tower hat" in e for e in _film_errs(b, d))


# --- Task 5: prompt lint + in-clip cuts (check_prompts) --------------------------

@pytest.fixture
def prompts():
    return json.loads((EX / "prompts2.json").read_text(encoding="utf-8"))


def _lint(prompts, board, direction, edit=None, generator=None):
    b, d = _film_board(board, direction)
    p = copy.deepcopy(prompts)
    p["look"] = "realistic"
    if generator:
        p["generator"] = generator
    c3 = next(x for x in p["prompts"] if x.get("beat") == "SB-3")
    if edit:
        edit(c3)
    return dc.check_prompts(p, b, d)


def _has(r, *needles, kind="errors"):
    return any(all(n in e for n in needles) for e in r[kind])


def test_polish_word_error(prompts, board, direction):
    r = _lint(prompts, board, direction, lambda c: c.update(subject=c["subject"] + ", cinematic"))
    assert _has(r, "C3", "cinematic")


def test_polish_word_allowed_in_negative(prompts, board, direction):
    r = _lint(prompts, board, direction, lambda c: c.update(negative=c["negative"] + ", cinematic"))
    assert not _has(r, "C3", "cinematic")


def test_negated_feature_error(prompts, board, direction):
    r = _lint(prompts, board, direction, lambda c: c.update(subject=c["subject"] + ", no beard"))
    assert _has(r, "C3", "no beard")


def test_ownerless_hand_error(prompts, board, direction):
    r = _lint(prompts, board, direction, lambda c: c.update(action=c["action"] + " The hand taps the desk."))
    assert _has(r, "C3", "the hand")


def test_owned_hand_passes(prompts, board, direction):
    r = _lint(prompts, board, direction, lambda c: c.update(action=c["action"] + " His right hand taps the desk."))
    assert not _has(r, "C3", "hand")


def test_fingers_count_error(prompts, board, direction):
    r = _lint(prompts, board, direction, lambda c: c.update(action=c["action"] + " She counts on her fingers."))
    assert _has(r, "C3", "fingers")


def test_camera_side_must_match_eyeline(prompts, board, direction):
    r = _lint(prompts, board, direction,
              lambda c: c.update(camera="the camera stands at his LEFT side, he looks screen-RIGHT toward Dad"))
    assert _has(r, "C3", "camera side")


def test_line_word_warns(prompts, board, direction):
    r = _lint(prompts, board, direction, lambda c: c.update(setting=c["setting"] + ", a man waiting in line"))
    assert _has(r, "C3", "line", kind="warnings")


def test_long_flow_prompt_warns(prompts, board, direction):
    r = _lint(prompts, board, direction, lambda c: c.update(setting=c["setting"] + " x" * 600), generator="google-flow")
    assert _has(r, "C3", "characters", kind="warnings")


def test_prop_state_must_be_verbatim(prompts, board, direction):
    b, d = _film_board(board, direction)
    p = copy.deepcopy(prompts)
    p["look"] = "realistic"
    c2 = next(x for x in p["prompts"] if x.get("beat") == "SB-2")
    r = dc.check_prompts(p, b, d)
    has_state = "char-1 right hand" in json.dumps(c2).lower()
    assert _has(r, "C2", "CHAR-1 right hand") != has_state


def test_multi_beat_prompt_checks_every_beat(prompts, board, direction):
    b, d = _film_board(board, direction)
    p = copy.deepcopy(prompts)
    p["look"] = "realistic"
    c3 = next(x for x in p["prompts"] if x.get("beat") == "SB-3")
    c4 = next(x for x in p["prompts"] if x.get("beat") == "SB-4")
    p["prompts"].remove(c4)
    c3.pop("beat")
    c3["beats"] = ["SB-3", "SB-4"]
    c3["action"] = c3["action"] + " Hard cut. " + c4["action"]
    c3["dialogue"] = (c3.get("dialogue") or "") + " " + (c4.get("dialogue") or "")
    r = dc.check_prompts(p, b, d)
    assert not _has(r, "SB-4", "no clip prompt", kind="warnings")
    assert _has(r, "C3", "last_frame")          # the beats' LAST FRAME text is not in the action yet
    c3["action"] += " LAST FRAME: state 3. LAST FRAME: state 5."
    sb4 = next(x for x in b["beats"] if x["id"] == "SB-4")
    sb3 = next(x for x in b["beats"] if x["id"] == "SB-3")
    c3["action"] += f" LAST FRAME: {sb3['direction']['last_frame']}. LAST FRAME: {sb4['direction']['last_frame']}."
    r = dc.check_prompts(p, b, d)
    assert not _has(r, "C3", "last_frame")
    c3["action"] = c3["action"].replace("Hard cut.", "")
    assert _has(dc.check_prompts(p, b, d), "C3", "Hard cut")


def test_three_speakers_error(prompts, board, direction):
    b, d = _film_board(board, direction)
    p = copy.deepcopy(prompts)
    p["look"] = "realistic"
    talk = [x["id"] for x in b["beats"] if x.get("role") != "reaction" and x["direction"].get("dialogue")]
    spk = {}
    for bid in talk:
        sp = next(x for x in b["beats"] if x["id"] == bid)["direction"]["dialogue"][0]["char"]
        spk.setdefault(sp, bid)
    if len(spk) < 3:
        pytest.skip("example has fewer than three speakers")
    chosen = list(spk.values())[:3]
    first = next(x for x in p["prompts"] if x.get("beat") == chosen[0])
    first.pop("beat")
    first["beats"] = chosen
    r = dc.check_prompts(p, b, d)
    assert _has(r, first["id"], "speakers")


# --- Task 9: agent and skill wiring ---------------------------------------------

CLAUDE_DIR = Path(__file__).resolve().parents[3]


def _read(rel):
    return (CLAUDE_DIR / rel).read_text(encoding="utf-8")


def test_drama_agent_runs_the_film_method():
    t = _read("agents/drama.md")
    for s in ("looks/realistic.md", "take_check.py", "Hard cut", "drama_lock.py", "judge_brief.py", '"method": "film"'):
        assert s in t, s


def test_edit_mo_to_skill_has_the_film_gates():
    t = _read("skills/edit-mo-to/SKILL.md")
    for s in ("--look realistic", "judge", "pilot", "drama_lock.py"):
        assert s in t, s


def test_edit_lahat_skill_film_method():
    t = _read("skills/edit-lahat/SKILL.md")
    assert "realistic drama" in t and "music: null" in t and "pilot" in t


# --- Task 10: the worked film-method example --------------------------------------

EX_FILM = Path(__file__).resolve().parents[1] / "examples" / "drama_film"


def test_film_example_passes_all():
    import drama_lock
    r = dc.check_all(EX_FILM)
    assert r["ok"], r["errors"]
    assert drama_lock.check(EX_FILM)["ok"]
    d = json.loads((EX_FILM / "storyboard" / "direction.json").read_text(encoding="utf-8"))
    assert d["method"] == "film"
    p = json.loads((EX_FILM / "prompts2.json").read_text(encoding="utf-8"))
    assert any(isinstance(x.get("beats"), list) for x in p["prompts"])
