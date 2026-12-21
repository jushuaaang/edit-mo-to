import copy
import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import context_pack as cp  # noqa: E402
import director_check as dc  # noqa: E402
import plan_tools as pt  # noqa: E402
import storyboard as sbm  # noqa: E402

EX = Path(__file__).resolve().parents[1] / "examples" / "drama_director"
ROOT = Path(__file__).resolve().parents[4]


@pytest.fixture
def direction():
    return json.loads((EX / "direction.json").read_text(encoding="utf-8"))


@pytest.fixture
def board():
    return json.loads((EX / "storyboard.json").read_text(encoding="utf-8"))


def _beat(board, bid):
    return next(b for b in board["beats"] if b["id"] == bid)


# --- genre profiles -----------------------------------------------------------

def test_every_genre_profile_has_all_twelve_dimensions_and_rules():
    assert dc.check_profiles() == []


def test_registry_covers_the_requested_genres():
    reg = dc.load_registry()
    wanted = {"family-drama", "romantic-drama", "emotional-drama", "inspirational-drama", "social-drama", "tragedy",
              "melodrama", "sitcom-90s", "sitcom-modern", "romcom", "situational-comedy", "slapstick", "dark-comedy",
              "workplace-comedy", "physical-comedy", "psychological-thriller", "mystery", "suspense", "crime-drama",
              "horror", "survival-thriller", "cinematic-product", "emotional-brand", "comedy-ad", "lifestyle",
              "documentary-ad", "story-product"}
    assert wanted <= set(reg["genres"])
    for g in reg["genres"].values():
        assert not any(b in m for m in g["moves"] for b in reg["banned_moves"])   # no genre allows a push-in or zoom
        assert g["hook_s"] <= 2.0                                                   # editor: the hook lands by 2 s


def test_profile_check_catches_a_missing_dimension(tmp_path):
    d = tmp_path / "director"
    (d / "genres").mkdir(parents=True)
    reg = {"families": {"x": {"name": "X", "file": "genres/x.md"}},
           "genres": {"g1": {"family": "x", "shot_s": [1, 2], "wps": 2, "pause_s": 1, "hook_s": 2, "moves": ["static"]}}}
    (d / "genres.json").write_text(json.dumps(reg), encoding="utf-8")
    lines = [f"- **{k}:** something long enough here" for k in dc.DIMENSIONS if k != "Sound"] + ["- **Rules:** a real rule here"]
    (d / "genres" / "x.md").write_text("# X\n\n### g1\n" + "\n".join(lines), encoding="utf-8")
    errs = dc.check_profiles(director=d)
    assert errs == ["g1: dimension 'Sound' missing or empty"]


# --- direction (treatment) ---------------------------------------------------

def test_example_direction_passes(direction):
    r = dc.check_direction(direction)
    assert r["ok"], r["errors"]
    assert r["stats"]["spoken_words"] == 20


def test_unsourced_feature_is_an_error(direction):
    direction["brief"]["features"].append({"text": "clinically proven", "source": "assumed"})
    r = dc.check_direction(direction)
    assert any("never invent" in e for e in r["errors"])


def test_failed_critique_blocks_and_open_warns(direction):
    direction["critique"]["genre"]["pass"] = False
    direction["critique"]["story"]["pass"] = "open"
    r = dc.check_direction(direction)
    assert any("critique.genre failed" in e for e in r["errors"])
    assert any("critique.story is open" in w for w in r["warnings"])


def test_dialogue_over_the_genre_budget_is_an_error(direction):
    direction["duration_s"] = 6
    direction["acts"] = [{"name": "all", "start_s": 0, "end_s": 6, "purpose": "x"}]
    r = dc.check_direction(direction)   # 20 words in 6 s = 3.33/s > sitcom-90s 3.0/s
    assert any("over sitcom-90s's 3.0/s" in e for e in r["errors"])


def test_acts_with_a_gap_and_unknown_genre(direction):
    direction["acts"][1]["start_s"] = 4.5
    direction["genre"] = "space-opera"
    r = dc.check_direction(direction)
    assert any("unknown genre 'space-opera'" in e for e in r["errors"])
    assert any("expected 3.8 s" in e for e in r["errors"])


def test_ad_format_must_be_commercial(direction):
    direction["ad_format"] = "horror"
    assert any("commercial-family" in e for e in dc.check_direction(direction)["errors"])


def test_script_character_must_exist(direction):
    direction["script"][0]["character"] = "CHAR-9"
    assert any("CHAR-9" in e for e in dc.check_direction(direction)["errors"])


def test_vague_phrases_warn(direction):
    direction["sets"][0]["lighting"] = "make it cinematic with a 90s vibe"
    w = dc.check_direction(direction)["warnings"]
    assert any("'make it cinematic'" in x for x in w) and any("'90s vibe'" in x for x in w)


# --- directed storyboard -------------------------------------------------------

def test_example_storyboard_passes(board, direction):
    r = dc.check_storyboard(board, direction)
    assert r["ok"], r["errors"]
    assert r["stats"]["total_s"] == 11.5


def test_zoom_is_banned_in_every_genre(board, direction):
    _beat(board, "SB-6")["direction"]["movement"] = "crash zoom"
    assert any("never allowed" in e for e in dc.check_storyboard(board, direction)["errors"])
    reg = dc.load_registry()
    assert all("zoom" not in m for g in reg["genres"].values() for m in g["moves"] + g["dialogue_moves"])


def test_reaction_overlay_adds_no_screen_time(board, direction):
    r = dc.check_storyboard(board, direction)
    assert r["ok"] and r["stats"]["total_s"] == 11.5 and r["stats"]["shots"] == 7   # SB-3R is 1.0 s, on the overlay
    _beat(board, "SB-3R").pop("role")
    _beat(board, "SB-3R")["direction"].pop("overlay")
    assert dc.check_storyboard(board, direction)["stats"]["total_s"] == 12.5


def test_movement_is_one_vocabulary_word(board, direction):
    _beat(board, "SB-2")["direction"]["movement"] = "static locked-off camera, no zoom, no push-in"
    errs = dc.check_storyboard(board, direction)["errors"]
    assert any("SB-2: movement" in e and "one word from the vocabulary" in e for e in errs)
    _beat(board, "SB-2")["direction"]["movement"] = "Static"
    assert dc.check_storyboard(board, direction)["ok"]


def test_side_is_the_first_named(board, direction):
    assert dc._side("right facing left") == "right" and dc._side("left, behind Dad") == "left"
    assert dc._side("center frame") == "centre" and dc._side("") is None


def test_held_pause_within_genre_limit(board, direction):
    _beat(board, "SB-3")["direction"]["hold_s"] = 1.2   # sitcom-90s pause_s 0.7
    assert any("hold_s 1.2 s is over sitcom-90s's pause_s 0.7 s" in e for e in dc.check_storyboard(board, direction)["errors"])


def test_camera_moves_follow_the_genre(board, direction):
    d = _beat(board, "SB-2")["direction"]
    d["movement"] = "pan"                 # sitcom-90s is a static multi-cam genre
    assert any("not in sitcom-90s's camera language" in e for e in dc.check_storyboard(board, direction)["errors"])
    board["genre"] = direction["genre"] = "emotional-drama"
    d["movement"] = "slow-push"           # emotional drama may push in slowly, even on a line
    r = dc.check_storyboard(board, direction)
    assert any("SB-2: movement 'slow-push' needs move_intent" in e for e in r["errors"])
    d["move_intent"] = "close the distance as his bravado cracks"
    r = dc.check_storyboard(board, direction)
    assert not any(e.startswith("SB-2: ") and "slow-push" in e for e in r["errors"])
    assert any("SB-2: slow-push: generate the dolly-in natively" in w for w in r["warnings"])
    assert any("SB-2: 'slow-push' while speaking" in w for w in r["warnings"])


def test_dialogue_moves_are_per_genre(board, direction):
    board["genre"] = direction["genre"] = "romcom"
    d = _beat(board, "SB-2")["direction"]
    d["movement"], d["move_intent"] = "slow-track", "follow him to the counter"
    assert any("'slow-track' on a dialogue shot: romcom allows static" in e for e in dc.check_storyboard(board, direction)["errors"])
    s6 = _beat(board, "SB-6")["direction"]
    s6["movement"], s6["move_intent"] = "slow-track", "reveal the charm"
    assert not any(e.startswith("SB-6") for e in dc.check_storyboard(board, direction)["errors"])


def test_two_speakers_in_one_shot(board, direction):
    d = _beat(board, "SB-1")["direction"]
    d["dialogue"].append({"char": "CHAR-1", "text": "Nope."})
    assert any("one speaker per clip" in e for e in dc.check_storyboard(board, direction)["errors"])


def test_words_per_shot_budget(board, direction):
    _beat(board, "SB-5")["direction"]["duration_s"] = 1.2   # 6 words in 1.2 s = 5/s, over the realistic floor's 4.0
    errs = dc.check_storyboard(board, direction)["errors"]
    assert any(e.startswith("SB-5: 6 words in 1.2 s") for e in errs)


def test_side_swap_needs_axis_change(board, direction):
    _beat(board, "SB-2")["direction"]["screen_direction"]["CHAR-1"] = "right, facing left"
    errs = dc.check_storyboard(board, direction)["errors"]
    assert any("CHAR-1 is camera-right but camera-left in SB-1" in e for e in errs)
    _beat(board, "SB-2")["direction"]["axis_change"] = "Dad walks around the counter"
    errs = dc.check_storyboard(board, direction)["errors"]
    assert not any("camera-right but" in e for e in errs)


def test_script_is_law_on_the_board(board, direction):
    d = _beat(board, "SB-3")["direction"]
    d["dialogue"][0]["text"] = "All of these?"
    errs = dc.check_storyboard(board, direction)["errors"]
    assert any("differs from the script at word" in e and "these" in e for e in errs)


def test_total_length_against_target(board, direction):
    board["duration_s"] = 20
    assert any("the target is 20 s" in e for e in dc.check_storyboard(board, direction)["errors"])


def test_listener_and_speaker_performance_fields(board, direction):
    p = _beat(board, "SB-1")["direction"]["performance"]
    p[0].pop("before")                  # the speaker needs before/after
    p.pop(2)                            # CHAR-3 is in frame with no direction
    errs = dc.check_storyboard(board, direction)["errors"]
    assert any("performance of CHAR-2 missing before" in e for e in errs)
    assert any("no performance for CHAR-3" in e for e in errs)


def test_missing_direction_object(board, direction):
    del _beat(board, "SB-4")["direction"]
    assert "SB-4: no direction (engines/storyboard.md)" in dc.check_storyboard(board, direction)["errors"]


def test_laughs_warn_outside_laugh_genres(board, direction):
    board["genre"] = "emotional-drama"
    w = dc.check_storyboard(board, direction)["warnings"]
    assert any("no laugh track" in x for x in w)


def test_cli_storyboard_finds_direction_beside_it(capsys):
    rc = dc.main(["storyboard", str(EX / "storyboard.json")])
    out = json.loads(capsys.readouterr().out)
    assert rc == 0 and out["ok"]


# --- context pack and storyboard page ----------------------------------------

def test_drama_pack_loads_only_the_chosen_profiles():
    pack = cp.build_pack("drama", root=ROOT, genres=["sitcom-90s", "comedy-ad"])
    assert "### sitcom-90s" in pack and "### comedy-ad" in pack
    assert "### slapstick" not in pack and "### horror" not in pack
    assert "# Story architecture" in pack and "# Self-critique and quality control" in pack
    assert "Scoped exceptions" in pack and '"wps": 3.0' in pack


def test_drama_pack_without_genre_has_the_index():
    pack = cp.build_pack("drama", root=ROOT)
    assert "# Genre index" in pack and "`sitcom-90s`" in pack and "### sitcom-90s" not in pack


def test_genre_is_drama_only_and_must_exist():
    with pytest.raises(SystemExit):
        cp.build_pack("ugc", root=ROOT, genres=["sitcom-90s"])
    with pytest.raises(SystemExit):
        cp.build_pack("drama", root=ROOT, genres=["nope"])


def test_storyboard_page_shows_direction(board):
    rows = "".join(sbm.direction_rows(_beat(board, "SB-3")["direction"]))
    assert "Camera" in rows and "medium · eye-level · static · 1.6 s" in rows
    assert "deadpan" in rows and "laugh: big" in rows
    assert sbm.direction_rows(None) == []


def test_banned_move_in_free_text_but_not_as_a_negative(board, direction):
    _beat(board, "SB-2")["shot"]["camera"] = "slow push-in on his face"
    assert any("SB-2: shot.camera asks for 'push-in'" in e for e in dc.check_storyboard(board, direction)["errors"])
    _beat(board, "SB-2")["shot"]["camera"] = "static, no zoom, never a push-in"
    assert dc.check_storyboard(board, direction)["ok"]


def test_offscreen_voice_needs_no_place_in_frame(board, direction):
    d = _beat(board, "SB-2")["direction"]
    d["dialogue"][0]["offscreen"] = True
    d["characters"] = []
    d["screen_direction"] = {}
    assert not any("not in the shot's characters" in e for e in dc.check_storyboard(board, direction)["errors"])


def test_ad_format_widens_shot_length(board, direction):
    _beat(board, "SB-3")["direction"]["duration_s"] = 1.1   # under sitcom-90s 1.2, inside comedy-ad 1.0
    _beat(board, "SB-6")["direction"]["duration_s"] = 2.0
    w = dc.check_storyboard(board, direction)["warnings"]
    assert not any(x.startswith("SB-3: 1.1 s is outside") for x in w)



# --- static readiness checks ----------------------------------------------------

def test_est_must_match_duration_and_running_time(board, direction):
    _beat(board, "SB-2")["est"] = "2:00–4:00"
    errs = dc.check_storyboard(board, direction)["errors"]
    assert any("SB-2: est 2:00–4:00 is 2.0 s long but duration_s is 1.8 s" in e for e in errs)
    _beat(board, "SB-2")["est"] = "2:10–4:04"
    assert any("SB-2: est starts at 2:10, the shots before it end at 2:00" in e for e in dc.check_storyboard(board, direction)["errors"])
    assert dc.parse_est("1:02:15–1:03:00") == (62.5, 63.0) and dc.parse_est("soon") is None


def test_one_prop_action_per_shot(board, direction):
    pf = _beat(board, "SB-2")["direction"]["performance"][0]
    pf["doing"] = "pats the suitcase, then lifts the hat"
    assert any("chains actions" in e for e in dc.check_storyboard(board, direction)["errors"])
    pf["doing"], pf["prop_action"] = "pats the suitcase", ["pats the suitcase", "lifts the hat"]
    assert any("2 prop actions" in e for e in dc.check_storyboard(board, direction)["errors"])


def test_prop_jump_between_shots_is_a_continuity_error(board, direction):
    _beat(board, "SB-2")["direction"]["props"] = {"Eiffel Tower hat": "CHAR-1 left hand"}
    errs = dc.check_storyboard(board, direction)["errors"]
    assert any("'Eiffel Tower hat' is 'CHAR-1 left hand' but 'CHAR-1 right hand' in SB-1" in e for e in errs)
    _beat(board, "SB-2")["direction"]["performance"][0]["prop_action"] = "swaps the Eiffel Tower hat to his left hand"
    errs = dc.check_storyboard(board, direction)["errors"]
    assert not any(e.startswith("SB-2") and "Eiffel Tower hat" in e for e in errs)
    assert any(e.startswith("SB-5: 'Eiffel Tower hat'") for e in errs)   # and it is back in his right hand later


def test_unknown_prop_warns(board, direction):
    _beat(board, "SB-2")["direction"]["props"]["golden trophy"] = "counter"
    assert any("prop 'golden trophy' is not in SET-1" in w for w in dc.check_storyboard(board, direction)["warnings"])


def test_time_of_day_conflict(board, direction):
    _beat(board, "SB-3")["direction"]["lighting"] = "blue night light from the window"
    assert any("SB-3: lighting says ['night'] but SET-1 is ['day']" in e for e in dc.check_storyboard(board, direction)["errors"])


def test_eyeline_away_warns(board, direction):
    _beat(board, "SB-1")["direction"]["screen_direction"]["CHAR-2"] = "right, facing right"
    assert any("CHAR-2 is camera-right facing right" in w for w in dc.check_storyboard(board, direction)["warnings"])


def test_missing_transition(board, direction):
    _beat(board, "SB-2")["transition"] = ""
    assert any("SB-2: transition into the next shot missing" in e for e in dc.check_storyboard(board, direction)["errors"])


def test_product_must_be_in_the_story_not_only_at_the_end(board, direction):
    direction["brief"]["product"] = "Zorblax travel tags"     # no line names it now
    for b in board["beats"]:
        b["direction"].pop("product", None)
    assert any("never enters the story" in e for e in dc.check_storyboard(board, direction)["errors"])
    _beat(board, "SB-6")["direction"]["product"] = True     # at 10:00 of 11.5 s
    assert any("an unrelated skit with a pack shot at the end" in e for e in dc.check_storyboard(board, direction)["errors"])


def test_listeners_must_react_in_comedy(board, direction):
    for b in board["beats"]:
        for pf in b["direction"].get("performance") or []:
            if pf["char"] not in {x["char"] for x in b["direction"].get("dialogue") or []}:
                pf["face"] = ""
    board["beats"] = [b for b in board["beats"] if b.get("role") != "reaction"]
    errs = dc.check_storyboard(board, direction)["errors"]
    assert any("reaction moment(s) for 5 dialogue shots" in e for e in errs)


def test_genre_light_language_and_first_shot(board, direction):
    _beat(board, "SB-2")["direction"]["lighting"] = "moody low-key single source, deep shadows"
    _beat(board, "SB-1")["direction"]["shot"] = "close-up"
    w = dc.check_storyboard(board, direction)["warnings"]
    assert any("SB-2: lighting" in x and "sitcom-90s's light language" in x for x in w)
    assert any("sitcom-90s usually opens on establishing or wide, not close-up" in x for x in w)


def test_wardrobe_must_reach_the_keyframe_prompt(board, direction):
    _beat(board, "SB-2")["prompt"] = "A man at an airport counter grins. Static camera."
    assert any("SB-2: keyframe prompt does not describe CHAR-1's wardrobe" in w
               for w in dc.check_storyboard(board, direction)["warnings"])


def test_no_footage_claims_before_footage(board, direction):
    board["critique"]["production"]["notes"] = "all clips look clean and lips match"
    assert any("claims footage passed" in e for e in dc.check_storyboard(board, direction)["errors"])


# --- prompts --------------------------------------------------------------------

@pytest.fixture
def prompts():
    return json.loads((EX / "prompts2.json").read_text(encoding="utf-8"))


def test_example_prompts_pass(prompts, board, direction):
    r = dc.check_prompts(prompts, board, direction)
    assert r["ok"], r["errors"]
    assert r["stats"]["beats_covered"] == 6


def test_prompt_words_must_match_the_board(prompts, board, direction):
    p = next(x for x in prompts["prompts"] if x["beat"] == "SB-3")
    p["action"] = p["action"].replace("All of them?", "All of these?")
    p["dialogue"] = "All of these?"
    assert any("differ from SB-3's line" in e for e in dc.check_prompts(prompts, board, direction)["errors"])


def test_talking_prompt_needs_voice_pacing_and_windows(prompts, board, direction):
    p = next(x for x in prompts["prompts"] if x["beat"] == "SB-2")
    p["locks"] = [k for k in p["locks"] if k not in ("pacing",) and not k.startswith("voice_")]
    p["action"] = "He says: \"Just my travels.\""
    errs = dc.check_prompts(prompts, board, direction)["errors"]
    assert any("without second windows" in e for e in errs)
    assert any("without the 'pacing' lock" in e for e in errs)
    assert any("no voice_<name> lock" in e for e in errs)


def test_prompt_camera_and_product_attach(prompts, board, direction):
    p = next(x for x in prompts["prompts"] if x["beat"] == "SB-5")
    p["camera"] = "slow push-in toward him"
    p["attach"] = []
    errs = dc.check_prompts(prompts, board, direction)["errors"]
    assert any("camera asks for 'push-in'" in e for e in errs)
    assert any("product shot without the real product photo" in e for e in errs)


def test_cli_all_runs_every_check(capsys):
    rc = dc.main(["all", str(EX)])
    out = json.loads(capsys.readouterr().out)
    assert rc == 0 and out["ok"] and set(out["checks"]) == {"direction", "storyboard", "prompts"}


def test_example_prompts_also_pass_plan_tools(prompts):
    script = (EX / "script.txt").read_text(encoding="utf-8").splitlines()
    assert pt.check_prompts(prompts, script, None) == []    # the reaction overlay shares its line without a cut point


def test_storyboard_page_shows_character_names_with_ids(board):
    names = sbm.character_names(board, EX)              # from direction.json beside the board
    assert names["CHAR-1"] == "Dad"
    rows = "".join(sbm.direction_rows(_beat(board, "SB-1")["direction"], names))
    assert "Officer (CHAR-2)" in rows and "Dad (CHAR-1), Officer (CHAR-2), Teen (CHAR-3)" in rows
    assert "CHAR-9" in sbm._who("CHAR-9", names)       # an unknown id still shows



def test_naming_the_product_mid_story_counts(board, direction):
    for b in board["beats"]:
        b["direction"].pop("product", None)
    _beat(board, "SB-6")["direction"]["product"] = True       # seen only at the end, but "the charms" are named in SB-4
    errs = dc.check_storyboard(board, direction)["errors"]
    assert not any("pack shot at the end" in e or "never enters" in e for e in errs)


# --- false positives the checks must not raise ----------------------------------

def test_footage_claim_regex_only_catches_visual_verdicts():
    for ok in ("one speaker per clip, word budget passes", "clip prompts passed check-prompts",
               "clips are 4 s minimum, so trim", "every take is x1"):
        assert not dc.FOOTAGE_CLAIM.search(ok), ok
    for bad in ("all clips look clean", "the faces came out sharp", "lips match the voice", "takes passed visual QC"):
        assert dc.FOOTAGE_CLAIM.search(bad), bad


def test_negated_moves_are_not_requests():
    banned = dc.load_registry()["banned_moves"]
    for ok in ("never a digital zoom", "static, no zoom, never a crash zoom", "without any zoom on his face"):
        assert dc._banned_in(ok, banned) is None, ok
    assert dc._banned_in("static camera, zoom on his face", banned) == "zoom"


def test_chained_actions_heuristic():
    for one in ("stands before the counter", "pats the suitcase and grins", "pours the coffee"):
        assert not dc.chained_actions(one), one
    for many in ("pour, then click the lid", "slides the mug across, pulls out a chair, sits", "opens; drinks"):
        assert dc.chained_actions(many), many


def test_dry_run_prop_chains_are_caught(board, direction):
    s6 = _beat(board, "SB-6")["direction"]
    s6["description"] = "the coffee pours in, then the lid clicks shut"
    p = _beat(board, "SB-5")["direction"]["performance"][0]
    p["doing"] = "slides the mug across, pulls out a chair, sits"
    errs = dc.check_storyboard(board, direction)["errors"]
    assert any("SB-6: insert description chains actions" in e for e in errs)
    assert any("SB-5: CHAR-1 doing chains actions" in e for e in errs)


def test_one_character_ad_needs_no_reaction_ratio(board, direction):
    direction["characters"] = direction["characters"][:1]
    for b in board["beats"]:
        d = b["direction"]
        d["characters"] = [c for c in d.get("characters") or [] if c == "CHAR-1"]
        d["performance"] = [x for x in d.get("performance") or [] if x["char"] == "CHAR-1"]
        d["dialogue"] = [x for x in d.get("dialogue") or [] if x["char"] == "CHAR-1"]
        d["screen_direction"] = {k: v for k, v in (d.get("screen_direction") or {}).items() if k == "CHAR-1"}
    errs = dc.check_storyboard(board, {**direction, "script": []})["errors"]
    assert not any("reaction moment" in e for e in errs)


# --- a moving beat end to end ---------------------------------------------------

def test_moving_beat_prompt(prompts, board, direction):
    board["genre"] = direction["genre"] = "emotional-drama"
    d = _beat(board, "SB-5")["direction"]
    d["movement"], d["move_intent"] = "slow-push", "close in as his pride returns"
    p = next(x for x in prompts["prompts"] if x["beat"] == "SB-5")
    p["camera"] = "slow smooth dolly-in on Dad, no zoom, framing stays medium"
    r = dc.check_prompts(prompts, board, direction)
    assert any("C5: SB-5 moves (slow-push) but the prompt or a lock also says static" in e for e in r["errors"])  # look lock
    prompts["locks"]["look"] = prompts["locks"]["look"].replace(" Static locked-off camera, no zoom, no camera move.", "")
    r = dc.check_prompts(prompts, board, direction)
    assert not any(e.startswith("C5") for e in r["errors"]), r["errors"]
    assert not any("C5: SB-5 plans 'slow-push' but the camera line" in w for w in r["warnings"])
    sb = dc.check_storyboard(board, direction)
    assert not any(e.startswith("SB-5") and "move" in e for e in sb["errors"])   # only the word rate differs by genre


def test_pack_limits_carry_dialogue_moves_and_checks():
    pack = cp.build_pack("drama", root=ROOT, genres=["sitcom-90s"])
    assert '"dialogue_moves": ["static"]' in pack and '"needs_laughs": true' in pack


def test_sound_dialogue_none_on_a_spoken_shot(board, direction):
    _beat(board, "SB-4")["direction"]["sound"]["dialogue"] = "none"
    assert any("SB-4: sound.dialogue says none" in e for e in dc.check_storyboard(board, direction)["errors"])
