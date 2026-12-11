"""The Pixar look (shared by the pixar agent and drama look: pixar), the pixar agent's director modules, and the
flow check that stops an ad from jumping clip to clip."""
import copy
import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import context_pack as cp  # noqa: E402
import director_check as dc  # noqa: E402
import plan_tools as pt  # noqa: E402

EX = Path(__file__).resolve().parents[1] / "examples" / "drama_director"
ROOT = Path(__file__).resolve().parents[4]
BIBLE = ("Style: Pixar-style 3D animated feature-film frame, fully CG-rendered, big expressive eyes. Never photoreal, "
         "never live-action, never a photograph: no skin pores, no film grain.")


def _spec(style="pixar", look=None, **prompt):
    spec = {"style": style, "generator": "google-flow",
            "locks": {"style_bible": BIBLE, "notext": "No text, no letters.", "voice": "SFX only, no dialogue.",
                      "look": "Same 3D look as the start frame.", "pacing": "Mouth matches the pacing."},
            "attach": {"STYLE": "STYLE-REF.png"},
            "prompts": [dict({"id": "SB-1", "kind": "keyframe", "subject": "a grandma in her kitchen",
                              "locks": ["style_bible", "notext"], "attach": ["STYLE"]}, **prompt)]}
    if look:
        spec["look"] = look
    return spec


# --- the look in prompts -------------------------------------------------------

def test_clean_pixar_keyframe_passes():
    assert pt.check_prompts(_spec(), [], None) == []


def test_realism_words_fail_but_negated_ones_pass():
    errs = pt.check_prompts(_spec(subject="a realistic grandma, natural skin texture, shot on 35mm"), [], None)
    assert any("realism words" in e and "realistic" in e and "35mm" in e for e in errs)
    assert pt.realism_hits("never photoreal, no film grain") == []


def test_style_bible_needs_the_never_photoreal_line():
    spec = _spec()
    spec["locks"]["style_bible"] = "Style: Pixar-style 3D animated film, warm light."
    assert any("never photoreal" in e.lower() for e in pt.check_prompts(spec, [], None))


def test_style_bible_renders_first():
    spec = _spec()
    block = pt._block(spec, spec["prompts"][0])
    assert block.splitlines()[0] == BIBLE
    assert block.count(BIBLE) == 1


def test_drama_pixar_look_has_cartoon_locks_and_the_look_check():
    assert pt.REQUIRED_LOCKS["drama:pixar"] == pt.REQUIRED_LOCKS["drama:cartoon"]
    errs = pt.check_prompts(_spec("drama", "pixar", subject="a hyperrealistic man"), [], None)
    assert any("realism words" in e for e in errs)


def test_other_styles_skip_the_pixar_look_check():
    spec = _spec("claymation", subject="realistic clay")
    assert not any("realism words" in e for e in pt.check_prompts(spec, [], None))


# --- packs ----------------------------------------------------------------------

def test_pixar_pack_has_the_look_and_director_modules(tmp_path):
    out = tmp_path / "p.md"
    cp.main(["pixar", "--out", str(out)])
    pack = out.read_text(encoding="utf-8")
    assert "# Pixar look" in pack and "Never photoreal" in pack
    assert "# Director modules (pixar agent)" in pack and "Flow between shots" in pack
    assert "Genre index" in pack


def test_drama_pack_gets_the_pixar_look_only_with_look_pixar():
    assert "# Pixar look" in cp.build_pack("drama", look="pixar")
    assert "# Pixar look" not in cp.build_pack("drama")
    with pytest.raises(SystemExit):
        cp.build_pack("broll", look="pixar")


# --- director checks --------------------------------------------------------------

@pytest.fixture
def direction():
    return json.loads((EX / "direction.json").read_text(encoding="utf-8"))


@pytest.fixture
def board():
    return json.loads((EX / "storyboard.json").read_text(encoding="utf-8"))


def test_direction_accepts_the_pixar_look_and_a_vo_narrator(direction):
    d = copy.deepcopy(direction)
    d["look"] = "pixar"
    d["script"].append({"n": 99, "label": "cta", "character": "VO", "text": "Try it.", "delivery": "warm"})
    errs = dc.check_direction(d)["errors"]
    assert not any("look" in e or "'VO'" in e for e in errs), errs
    d["look"] = "anime"
    assert any("look 'anime'" in e for e in dc.check_direction(d)["errors"])


def test_example_board_flows(board, direction):
    r = dc.check_storyboard(board, direction)
    assert r["ok"], r["errors"]
    assert not any("continuity.in" in w for w in r["warnings"])


def test_a_shot_that_does_not_pick_up_the_last_one_is_a_jump(board, direction):
    sb = copy.deepcopy(board)
    real = [b for b in sb["beats"] if isinstance(b.get("direction"), dict) and not dc._overlay(b)]
    pair = next((a, b) for a, b in zip(real, real[1:]) if a["direction"].get("scene") == b["direction"].get("scene"))
    pair[1]["direction"]["continuity"] = {"in": "", "out": "x"}
    errs = dc.check_storyboard(sb, direction)["errors"]
    assert any(pair[1]["id"] in e and "continuity.in" in e for e in errs)


def test_vo_lines_are_not_checked_as_talking_clips(board, direction):
    sb = copy.deepcopy(board)
    beat = next(b for b in sb["beats"] if (b.get("direction") or {}).get("dialogue"))
    beat["direction"]["dialogue"] = [{"char": "VO", "text": "Narrated line.", "offscreen": True}]
    spec = {"style": "pixar", "locks": {"style_bible": BIBLE},
            "prompts": [{"id": "C1", "beat": beat["id"], "action": "she smiles", "locks": ["style_bible"],
                         "attach": ["x"]}]}
    errs = dc.check_prompts(spec, sb, direction)["errors"]
    assert not any("talking clip" in e or "spoken words" in e for e in errs), errs


def test_another_look_in_the_pixar_style_skips_the_pixar_check():
    spec = _spec(subject="a realistic felt doll")
    spec["look"] = "felt"
    assert not any("realism words" in e for e in pt.check_prompts(spec, [], None))


def test_a_photo_prop_is_not_a_realism_word():
    assert pt.realism_hits("a framed photo of the family on the wall, an old photograph") == []
