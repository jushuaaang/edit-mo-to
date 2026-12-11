"""Director checks for the drama and pixar agents: the treatment (direction.json) and the directed storyboard.

usage:
    director_check.py genres                          list the genre ids (and check every profile is complete)
    director_check.py direction <direction.json>
    director_check.py storyboard <storyboard.json> [--direction <direction.json>]
    director_check.py prompts <prompts2.json> --storyboard <storyboard.json> [--direction <direction.json>]
    director_check.py all <folder> [--prompts <prompts2.json>]   every check that has its files (folder or folder/storyboard)
prints {"ok", "errors", "warnings", "stats"}; exit 1 when there are errors.

The rules and numbers live in .claude/edit-mo-to/director/ (genres.json, the genre profiles, engines/*.md).
This tool checks only what a machine can: required fields, genre limits (words per second, shot length,
camera moves), timing against the target length, one speaker per shot, sides per set, the script covered
word for word, and the five-category critique. The creative judgement stays with the agent and QA.
"""
import argparse
import json
import re
import sys
from pathlib import Path

DIRECTOR = Path(__file__).resolve().parent.parent / "director"
DIMENSIONS = ("Visual identity", "Camera", "Lighting", "Grade", "Performance", "Behaviour", "Dialogue",
              "Structure", "Editing", "Sound", "Emotion", "Ending")
SHOTS = ("establishing", "wide", "medium", "mcu", "close-up", "ecu", "ots", "two-shot", "reaction", "pov", "insert")
CRITIQUE = ("story", "genre", "directing", "advertising", "production")
SOURCES = ("brief", "product page", "client file", "editor")
BRIEF_KEYS = ("product", "audience", "objective", "usp", "emotion", "action", "brand_personality")
STORY_KEYS = ("premise", "logline", "conflict", "stakes", "turn", "resolution", "product_role", "cta")
CHAR_KEYS = ("name", "role", "personality", "motivation", "speech", "body", "face", "wardrobe", "hair")
SET_KEYS = ("name", "description", "lighting", "geometry")
BEAT_KEYS = ("duration_s", "scene", "description", "shot", "angle", "movement", "framing", "composition",
             "lighting", "background", "focus", "blocking", "purpose", "performance", "sound")
SOUND_KEYS = ("dialogue", "ambience", "foley", "sfx", "music", "silence")
PERF_KEYS = ("doing", "feeling", "intent", "face", "body")
SPEAKER_KEYS = ("delivery", "before", "after")
DURATION_TOL = 0.10       # the shots' total may differ from the target length by 10 %
LOOKS = ("realistic", "cartoon", "pixar")   # drama looks; the pixar agent's treatment is always "pixar"
NARRATOR = "VO"          # script and board speaker id of a voice-over narrator (no sheet, never on screen)
AVG_WPS = 2.5             # the contract's average speaking rate
WORD = re.compile(r"[\w']+", re.UNICODE)


def words(text) -> list[str]:
    return [w.lower().strip("'") for w in WORD.findall(str(text or "")) if w.strip("'")]


def load_registry(director: Path = DIRECTOR) -> dict:
    return json.loads((director / "genres.json").read_text(encoding="utf-8"))


def profile_sections(path: Path) -> tuple[str, dict[str, str]]:
    """A family file -> (its base text before the first `### `, {genre id: its `###` block})."""
    base, secs, name, buf = [], {}, None, []
    for line in path.read_text(encoding="utf-8").splitlines():
        m = re.match(r"###\s+(\S+)\s*$", line)
        if m:
            if name:
                secs[name] = "\n".join(buf).rstrip()
            name, buf = m.group(1), [line]
        elif name:
            buf.append(line)
        else:
            base.append(line)
    if name:
        secs[name] = "\n".join(buf).rstrip()
    return "\n".join(base).rstrip(), secs


def check_profiles(reg: dict | None = None, director: Path = DIRECTOR) -> list[str]:
    """Every registered genre has its profile with all 12 dimensions and Rules, none empty."""
    reg = reg or load_registry(director)
    errors, cache = [], {}
    for gid, g in reg["genres"].items():
        fam = reg["families"].get(g.get("family"))
        if not fam:
            errors.append(f"{gid}: unknown family {g.get('family')!r}")
            continue
        if fam["file"] not in cache:
            cache[fam["file"]] = profile_sections(director / fam["file"])[1]
        block = cache[fam["file"]].get(gid)
        if not block:
            errors.append(f"{gid}: no `### {gid}` profile in {fam['file']}")
            continue
        for dim in (*DIMENSIONS, "Rules"):
            m = re.search(rf"^- \*\*{re.escape(dim)}:\*\*\s*(.*)$", block, re.M)
            if not m or len(m.group(1).strip()) < 10:
                errors.append(f"{gid}: dimension {dim!r} missing or empty")
        for k in ("shot_s", "wps", "pause_s", "hook_s", "moves"):
            if k not in g:
                errors.append(f"{gid}: genres.json has no {k}")
    return errors


def _empty(v) -> bool:
    return v is None or (isinstance(v, (str, list, dict)) and not v)


def _strings(obj):
    if isinstance(obj, str):
        yield obj
    elif isinstance(obj, dict):
        for v in obj.values():
            yield from _strings(v)
    elif isinstance(obj, list):
        for v in obj:
            yield from _strings(v)


def _vague(obj, reg: dict, where: str) -> list[str]:
    found = set()
    for s in _strings(obj):
        low = s.lower()
        for p in reg.get("vague_phrases", []):
            if re.search(rf"(?<![\w-]){re.escape(p)}(?![\w-])", low):
                found.add(p)
    return [f"{where}: vague phrase {p!r}: replace it with the concrete decision (light source, lens, blocking, delivery)"
            for p in sorted(found)]


def _genre(reg: dict, gid, errors: list, label: str = "genre") -> dict | None:
    if _empty(gid):
        errors.append(f"{label} missing (one of: {', '.join(reg['genres'])})")
        return None
    g = reg["genres"].get(gid)
    if not g:
        errors.append(f"unknown {label} {gid!r} (director_check.py genres lists them)")
    return g


def _critique(c, errors: list, warnings: list, where: str) -> None:
    check_footage_claims(c, where, errors)
    if not isinstance(c, dict):
        errors.append(f"{where}: no critique (engines/critique.md: story, genre, directing, advertising, production)")
        return
    for cat in CRITIQUE:
        e = c.get(cat)
        if not isinstance(e, dict) or "pass" not in e:
            errors.append(f"{where}: critique.{cat} missing (needs pass and notes)")
            continue
        if _empty(e.get("notes")):
            errors.append(f"{where}: critique.{cat} has no notes (say what was checked)")
        if e["pass"] == "open":
            warnings.append(f"{where}: critique.{cat} is open: {e.get('notes', '')}")
        elif e["pass"] is not True:
            errors.append(f"{where}: critique.{cat} failed: revise the material, re-check, and log it in revisions "
                          f"(or ask the editor) — {e.get('notes', '')}")


def check_direction(d: dict, reg: dict | None = None) -> dict:
    reg = reg or load_registry()
    errors, warnings = [], []
    g = _genre(reg, d.get("genre"), errors)
    if d.get("ad_format"):
        af = _genre(reg, d["ad_format"], errors, "ad_format")
        if af and af["family"] != "commercial":
            errors.append(f"ad_format {d['ad_format']!r} must be a commercial-family genre")
    if d.get("look", "realistic") not in LOOKS:
        errors.append(f"look {d.get('look')!r}: one of {', '.join(LOOKS)}")
    dur = d.get("duration_s")
    if not isinstance(dur, (int, float)) or dur <= 0:
        errors.append("duration_s missing (the target length in seconds)")
        dur = None

    brief = d.get("brief") or {}
    for k in BRIEF_KEYS:
        if _empty(brief.get(k)):
            errors.append(f"brief.{k} missing (engines/brand.md)")
    feats = brief.get("features")
    if _empty(feats):
        errors.append("brief.features missing: list the product's real features with their source")
    for i, f in enumerate(feats or [], 1):
        if not isinstance(f, dict) or _empty(f.get("text")):
            errors.append(f"brief.features[{i}]: needs text and source")
        elif f.get("source") not in SOURCES:
            errors.append(f"brief.features[{i}] {f['text']!r}: source must be one of {', '.join(SOURCES)} "
                          "(never invent a claim; unsourced ones go in brief.unknowns)")

    story = d.get("story") or {}
    for k in STORY_KEYS:
        if _empty(story.get(k)):
            errors.append(f"story.{k} missing (engines/story.md)")

    acts = d.get("acts") or []
    if not acts:
        errors.append("acts missing: allocate the time (start_s, end_s, purpose per act)")
    elif dur:
        t = 0.0
        for a in acts:
            if abs(float(a.get("start_s", -1)) - t) > 0.05:
                errors.append(f"act {a.get('name')!r} starts at {a.get('start_s')} s, expected {round(t, 2)} s (no gaps)")
            if _empty(a.get("purpose")):
                errors.append(f"act {a.get('name')!r} has no purpose")
            t = float(a.get("end_s", t))
        if abs(t - dur) > 0.1:
            errors.append(f"acts end at {t} s, the ad is {dur} s")

    chars = d.get("characters") or []
    ids = [c.get("id") for c in chars]
    if len(set(ids)) != len(ids):
        errors.append("characters: duplicate id")
    for c in chars:
        for k in CHAR_KEYS:
            if _empty(c.get(k)):
                errors.append(f"{c.get('id')}: {k} missing (engines/performance.md)")
    sets = d.get("sets") or []
    if not sets:
        errors.append("sets missing: at least one SET-n with its continuity details")
    for s in sets:
        for k in SET_KEYS:
            if _empty(s.get(k)):
                errors.append(f"{s.get('id')}: {k} missing (engines/continuity.md)")

    script = d.get("script") or []
    if not script:
        errors.append("script missing (one row per line: n, label, character, text)")
    spoken = 0
    for row in script:
        ch = row.get("character")
        if ch is not None and ch != NARRATOR and ch not in ids:
            errors.append(f"script line {row.get('n')}: character {ch!r} is not in characters "
                          f"(a voice-over narrator is {NARRATOR!r})")
        if _empty(row.get("text")):
            errors.append(f"script line {row.get('n')}: no text")
        if ch is not None:
            spoken += len(words(row.get("text")))
    stats = {"duration_s": dur, "spoken_words": spoken, "characters": len(chars), "lines": len(script)}
    if dur and g:
        need = round(spoken / dur, 2)
        stats["words_per_s"] = need
        if spoken > g["wps"] * dur:
            errors.append(f"script has {spoken} spoken words for {dur} s ({need}/s): over {d['genre']}'s "
                          f"{g['wps']}/s. Cut lines or show them as action (engines/dialogue.md)")
        elif spoken > AVG_WPS * dur * 0.9:
            warnings.append(f"script is dense ({need} words/s): leave room for reactions and the product moment")
    if len(chars) > 2 and dur and dur <= 15:
        warnings.append(f"{len(chars)} characters in {dur} s: engines/story.md suggests 1–2")

    dec = d.get("decisions")
    if not isinstance(dec, dict):
        errors.append("decisions missing ({made, alternatives, questions})")
    _critique(d.get("critique"), errors, warnings, "direction")
    warnings += _vague({k: d.get(k) for k in ("story", "characters", "sets", "script")}, reg, "direction")
    return {"ok": not errors, "errors": errors, "warnings": warnings, "stats": stats}


def _side(v) -> str | None:
    """The frame side a screen_direction names first ("right, facing left" -> right)."""
    m = re.search(r"\b(left|right|centre|center)\b", str(v or "").lower())
    return None if not m else ("centre" if m.group(1) == "center" else m.group(1))


def _banned_in(text, banned: list[str]) -> str | None:
    """A banned move asked for in free text; 'no zoom', 'never a digital zoom', 'without any push-in' are fine
    (a negation anywhere earlier in the same clause)."""
    low = str(text or "").lower()
    for x in banned:
        for m in re.finditer(re.escape(x), low):
            clause = re.split(r"[.;:,\n(]", low[:m.start()])[-1]
            if not re.search(r"\b(no|never|not|without|avoid|nor)\b", clause):
                return x
    return None


def _overlay(b: dict) -> bool:
    """A reaction laid on the overlay track over a speaker's line: no screen time of its own."""
    dr = b.get("direction") or {}
    return bool(dr.get("overlay")) or b.get("role") == "reaction"


def check_storyboard(sb: dict, direction: dict | None = None, reg: dict | None = None) -> dict:
    reg = reg or load_registry()
    direction = direction or {}
    errors, warnings = [], []
    gid = sb.get("genre") or direction.get("genre")
    g = _genre(reg, gid, errors)
    af = reg["genres"].get(sb.get("ad_format") or direction.get("ad_format") or "")
    target = sb.get("duration_s") or direction.get("duration_s")
    char_ids = {c.get("id") for c in direction.get("characters") or []} or None
    set_ids = {s.get("id") for s in direction.get("sets") or []} or None
    moves = set((g or {}).get("moves", ["static"])) | set((af or {}).get("moves", []))
    dlg_moves = set((g or {}).get("dialogue_moves", ["static"]))
    all_moves = {m for x in reg["genres"].values() for m in x.get("moves", [])}
    banned = reg.get("banned_moves", [])
    push_words = reg.get("push_words", [])

    total, spoken, sides, run, last_setup = 0.0, 0, {}, [], None
    board_tokens: list[tuple[str, str]] = []
    beats = sb.get("beats") or []
    if not beats:
        errors.append("storyboard has no beats")
    for b in beats:
        bid = b.get("id", "?")
        dr = b.get("direction")
        if not isinstance(dr, dict):
            errors.append(f"{bid}: no direction (engines/storyboard.md)")
            continue
        for k in BEAT_KEYS:
            if k == "performance" and not dr.get("characters"):
                continue   # an insert or empty plate: nobody to direct
            if _empty(dr.get(k)):
                errors.append(f"{bid}: direction.{k} missing")
        dur = dr.get("duration_s") if isinstance(dr.get("duration_s"), (int, float)) else 0
        if not _overlay(b):
            total += dur
        if dr.get("shot") and dr["shot"] not in SHOTS:
            errors.append(f"{bid}: shot {dr['shot']!r} is not one of {', '.join(SHOTS)}")
        if dr.get("shot") == "ots" and (sb.get("look") or direction.get("look", "realistic")) == "realistic":
            warnings.append(f"{bid}: ots on the realistic look: only as a dirty single (a sliver of shoulder), never a back in the foreground")
        mv = str(dr.get("movement") or "").strip().lower()
        spoken_all = dr.get("dialogue") or []
        dialogue = [x for x in spoken_all if x.get("char") != NARRATOR]   # on-screen speech; a VO line is laid in the edit
        speakers = {x.get("char") for x in dialogue}
        if len(speakers) > 1:
            errors.append(f"{bid}: {len(speakers)} speakers in one shot: one speaker per clip, split it")
        if mv and mv not in all_moves:
            errors.append(f"{bid}: movement {dr['movement']!r}: one word from the vocabulary: {', '.join(sorted(all_moves))} "
                          "(zoom, crash zoom, punch-in and digital zoom are never allowed: cut to a tighter native shot)")
        elif mv and mv != "static":
            if mv not in moves:
                errors.append(f"{bid}: movement {mv!r} is not in {gid}'s camera language ({', '.join(sorted(moves))})")
            elif dialogue and mv not in dlg_moves:
                errors.append(f"{bid}: {mv!r} on a dialogue shot: {gid} allows {', '.join(sorted(dlg_moves))} while someone speaks")
            if _empty(dr.get("move_intent")):
                errors.append(f"{bid}: movement {mv!r} needs move_intent (what the move does for the story or emotion)")
            if dialogue and mv in dlg_moves:
                warnings.append(f"{bid}: {mv!r} while speaking: lip-sync and continuity risk (field runs used static); check the clip by eye")
            if mv == "slow-push":
                warnings.append(f"{bid}: slow-push: generate the dolly-in natively, never a crop; earlier field push-ins came out soft (drama.md Field rules)")
        n = sum(len(words(x.get("text"))) for x in spoken_all)
        spoken += n
        for x in spoken_all:
            board_tokens += [(x.get("char"), w) for w in words(x.get("text"))]
        if g and dur:
            if n > g["wps"] * dur + 1e-9:
                errors.append(f"{bid}: {n} words in {dur} s ({round(n / dur, 2)}/s): over {gid}'s {g['wps']}/s; "
                              "lengthen the shot or split the line")
            hold = dr.get("hold_s")
            if isinstance(hold, (int, float)) and hold > g["pause_s"] + 1e-9:
                errors.append(f"{bid}: hold_s {hold} s is over {gid}'s pause_s {g['pause_s']} s")
            lo, hi = g["shot_s"]
            if af:   # an ad format widens the usual range (its product moments are often shorter)
                lo, hi = min(lo, af["shot_s"][0]), max(hi, af["shot_s"][1])
            if not lo <= dur <= hi and dr.get("shot") not in ("insert", "reaction"):
                warnings.append(f"{bid}: {dur} s is outside the usual {lo}–{hi} s shot length ({gid}"
                                f"{' + ' + str(sb.get('ad_format') or direction.get('ad_format')) if af else ''})")
        if spoken_all and b.get("line") and words(b["line"]) != words(" ".join(x.get("text", "") for x in spoken_all)):
            warnings.append(f"{bid}: line and direction.dialogue differ")
        in_frame = dr.get("characters") or []
        for ch in in_frame:
            if char_ids is not None and ch not in char_ids:
                errors.append(f"{bid}: character {ch!r} is not in direction.json characters")
        for sp in {x.get("char") for x in dialogue if not x.get("offscreen") and x.get("char") != NARRATOR}:
            if sp not in in_frame:
                errors.append(f"{bid}: speaker {sp!r} is not in the shot's characters")
        if set_ids is not None and dr.get("scene") and dr["scene"] not in set_ids:
            errors.append(f"{bid}: scene {dr['scene']!r} is not in direction.json sets")
        perf = {p.get("char"): p for p in dr.get("performance") or []}
        for ch in in_frame:
            p = perf.get(ch)
            if not p:
                errors.append(f"{bid}: no performance for {ch} (doing, feeling, intent, face, body)")
                continue
            need = PERF_KEYS + (SPEAKER_KEYS if ch in speakers else ())
            miss = [k for k in need if _empty(p.get(k))]
            if miss:
                errors.append(f"{bid}: performance of {ch} missing {', '.join(miss)}")
        snd = dr.get("sound") or {}
        miss = [k for k in SOUND_KEYS if k not in snd]
        if miss:
            errors.append(f"{bid}: sound missing {', '.join(miss)} (use \"none\" where there is none)")
        if str(snd.get("laugh") or "none").lower() not in ("none", "no", "") and g and not g.get("laughs"):
            warnings.append(f"{bid}: laughter planned but {gid} has no laugh track (genres.json laughs)")
        # sides per set (180-degree line)
        sd = dr.get("screen_direction")
        if in_frame and not isinstance(sd, dict):
            errors.append(f"{bid}: screen_direction missing ({{character: 'left, facing right'}})")
        elif isinstance(sd, dict):
            for ch, v in sd.items():
                side, key = _side(v), (dr.get("scene"), ch)
                if side in ("left", "right"):
                    if key in sides and sides[key][0] != side and not dr.get("axis_change"):
                        errors.append(f"{bid}: {ch} is camera-{side} but camera-{sides[key][0]} in {sides[key][1]} "
                                      "(same set): keep sides or write axis_change with the reason")
                    sides[key] = (side, bid)
        setup = (dr.get("scene"), dr.get("shot"), dr.get("angle"), tuple(in_frame), tuple(sorted(speakers, key=str)))
        run = run + [bid] if setup == last_setup else [bid]
        last_setup = setup
        if len(run) == 3:
            warnings.append(f"{run[0]}–{bid}: three shots in a row with the same setup: change size, angle or cut to a reaction")
        for where, text in (("shot.camera", (b.get("shot") or {}).get("camera")), ("visual", b.get("visual")),
                            ("prompt", b.get("prompt"))):
            hit = _banned_in(text, banned) or (None if mv == "slow-push" else _banned_in(text, push_words))
            if hit:
                errors.append(f"{bid}: {where} asks for {hit!r}: zoom and crop are never allowed, and a push-in only on a "
                              "slow-push beat in a genre that has it (write 'no zoom' only as a negative)")
        warnings += _vague({"prompt": b.get("prompt"), "visual": b.get("visual"), "direction": dr}, reg, bid)
    if beats and g:
        first = (beats[0].get("direction") or {}).get("duration_s") or 0
        if first > g["hook_s"] and not (beats[0].get("direction") or {}).get("dialogue"):
            warnings.append(f"{beats[0].get('id')}: a {first} s silent opener: the hook must land by {g['hook_s']} s ({gid}); "
                            "fine only when the conflict is visible in it")
    if isinstance(target, (int, float)) and target > 0:
        if abs(total - target) > target * DURATION_TOL:
            errors.append(f"shots add up to {round(total, 2)} s, the target is {target} s (±{int(DURATION_TOL * 100)} %)")
    else:
        errors.append("duration_s (target length) missing on the storyboard and direction.json")

    script = [r for r in direction.get("script") or [] if r.get("character") is not None]
    if script:
        script_tokens = [(r["character"], w) for r in script for w in words(r.get("text"))]
        if board_tokens != script_tokens:
            i = next((i for i, (a, b) in enumerate(zip(board_tokens, script_tokens)) if a != b),
                     min(len(board_tokens), len(script_tokens)))
            got = board_tokens[i] if i < len(board_tokens) else "(end of board)"
            want = script_tokens[i] if i < len(script_tokens) else "(end of script)"
            errors.append(f"board dialogue differs from the script at word {i + 1}: got {got}, script has {want} "
                          "(script is law: every line verbatim, in order, by its character)")
    _extra_storyboard_checks(beats, sb, direction, reg, g, gid, errors, warnings)
    _critique(sb.get("critique"), errors, warnings, "storyboard")
    stats = {"shots": len(beats), "total_s": round(total, 2), "target_s": target, "spoken_words": spoken}
    return {"ok": not errors, "errors": errors, "warnings": warnings, "stats": stats}

# --- static production-readiness checks (no footage needed) -----------------------------------------------

FPS = 30
TIME_WORDS = {"dawn": "dawn", "sunrise": "dawn", "morning": "day", "day": "day", "daylight": "day", "midday": "day",
              "afternoon": "day", "noon": "day", "golden hour": "dusk", "sunset": "dusk", "dusk": "dusk",
              "evening": "night", "night": "night", "midnight": "night", "moonlight": "night"}
STOP = {"with", "over", "under", "and", "the", "a", "an", "of", "in", "on", "at", "his", "her", "their", "its", "plain",
        "shirt", "short", "long", "small", "big", "light", "dark", "one", "two", "into", "from", "that", "this"}
MULTI_ACTION = re.compile(r"\b(then|and then|after that)\b|;|\+")
FOOTAGE_CLAIM = re.compile(r"\b(footage|clips?|takes?|renders?|frames?|faces?|lips?)\b[^.]{0,40}\b(look(s|ed)? (good|clean|right|"
                           r"great|natural|fine|sharp)|(is|are|came out) (clean|sharp|natural)|passed (visual|qc|clip qc|by eye)|"
                           r"(match|matches|matched|in sync|synced) (the )?(voice|words|audio|lines?))\b", re.I)
MOVE_WORDS = {"slow-push": ("dolly-in", "dolly in", "push-in", "push in", "slow push"), "slow-track": ("track",),
              "tracking": ("track",), "handheld-soft": ("handheld", "hand-held"), "handheld": ("handheld", "hand-held"),
              "slow-pan": ("pan",), "pan": ("pan",), "whip-pan": ("whip",), "snap-pan": ("snap", "whip"),
              "slider": ("slider", "lateral"), "orbit-slow": ("orbit", "arc"), "crane-up": ("crane", "rises", "boom")}
STATIC_WORDS = re.compile(r"\b(static|locked-off|locked off|no camera move|tripod)\b", re.I)


def chained_actions(text) -> bool:
    """'pours, then clicks the lid' or 'slides the mug, pulls a chair, sits': more than one action in one shot."""
    t = str(text or "")
    if MULTI_ACTION.search(t):
        return True
    return len([x for x in re.split(r",|\band\b", t) if x.strip()]) >= 3


def _tc(t: str) -> float | None:
    """'s:ff' or 'm:ss:ff' (30 fps) -> seconds."""
    parts = [int(x) for x in t.split(":")]
    if len(parts) == 2:
        return parts[0] + parts[1] / FPS
    if len(parts) == 3:
        return parts[0] * 60 + parts[1] + parts[2] / FPS
    return None


def parse_est(est) -> tuple[float, float] | None:
    m = re.match(r"\s*(\d+(?::\d+){1,2})\s*[–—-]\s*(\d+(?::\d+){1,2})\s*$", str(est or ""))
    if not m:
        return None
    a, b = _tc(m.group(1)), _tc(m.group(2))
    return None if a is None or b is None else (a, b)


def fmt_tc(sec: float) -> str:
    f = round(sec * FPS)
    s, ff = divmod(f, FPS)
    return f"{s}:{ff:02d}" if s < 60 else f"{s // 60}:{s % 60:02d}:{ff:02d}"


def _times(text) -> set[str]:
    low = str(text or "").lower()
    return {v for k, v in TIME_WORDS.items() if re.search(rf"\b{re.escape(k)}\b", low)}


def _key_words(text) -> set[str]:
    return {w for w in words(text) if len(w) > 3 and w not in STOP}


def _facing(v) -> str | None:
    m = re.search(r"facing\s+(?:camera-)?(left|right)", str(v or "").lower())
    return m.group(1) if m else None


def _gchecks(reg: dict, g: dict | None) -> dict:
    if not g:
        return {}
    out = dict(reg.get("family_checks", {}).get(g.get("family"), {}))
    out.update(g.get("checks") or {})
    return out


def _extra_storyboard_checks(beats, sb, direction, reg, g, gid, errors, warnings):
    chars = {c.get("id"): c for c in direction.get("characters") or []}
    sets = {x.get("id"): x for x in direction.get("sets") or []}
    checks = _gchecks(reg, g)
    af = reg["genres"].get(sb.get("ad_format") or direction.get("ad_format") or "") or {}
    t = 0.0
    prev = {}            # scene -> (beat id, props state, prop actions)
    flow_prev = None     # the last on-screen (non-overlay) beat, for the flow check
    product_at, dialogue_beats, reactions, laughs = None, 0, 0, 0
    product_words = _key_words(str((direction.get("brief") or {}).get("product") or "")) - {"collectible", "country"}
    real = [b for b in beats if isinstance(b.get("direction"), dict)]
    for i, b in enumerate(real):
        bid, dr = b.get("id", "?"), b["direction"]
        dur = dr.get("duration_s") if isinstance(dr.get("duration_s"), (int, float)) else 0
        overlay = _overlay(b)
        # time labels match the planned durations
        est = parse_est(b.get("est"))
        if b.get("est") and est is None:
            errors.append(f"{bid}: est {b['est']!r} is not s:ff–s:ff")
        elif est:
            if abs((est[1] - est[0]) - dur) > 1 / FPS + 1e-6:
                errors.append(f"{bid}: est {b['est']} is {round(est[1] - est[0], 2)} s long but duration_s is {dur} s")
            if not overlay and abs(est[0] - t) > 1 / FPS + 1e-6:
                errors.append(f"{bid}: est starts at {fmt_tc(est[0])}, the shots before it end at {fmt_tc(t)}")
        elif not b.get("est"):
            warnings.append(f"{bid}: no est (write {fmt_tc(t)}–{fmt_tc(t + dur)})")
        # one prop action per character per shot
        for pf in dr.get("performance") or []:
            acts = pf.get("prop_action")
            if isinstance(acts, list) and len(acts) > 1:
                errors.append(f"{bid}: {pf.get('char')} has {len(acts)} prop actions: one per shot (split the shot)")
            for field in ("doing", "prop_action"):
                v = pf.get(field)
                if isinstance(v, str) and chained_actions(v):
                    errors.append(f"{bid}: {pf.get('char')} {field} chains actions ({v!r}): one prop action per shot")
        if not dr.get("characters") and chained_actions(dr.get("description")):
            errors.append(f"{bid}: insert description chains actions ({dr.get('description')!r}): one action per shot")
        # prop continuity within a scene
        props = dr.get("props") or {}
        acted = " ".join(str(pf.get("prop_action") or "") + " " + str(pf.get("doing") or "")
                         for pf in dr.get("performance") or []).lower()
        scene = dr.get("scene")
        if scene in prev and not overlay:
            pid, pprops, pacted = prev[scene]
            for prop, where in props.items():
                if prop in pprops and str(pprops[prop]).lower() != str(where).lower():
                    hit = prop.lower() in acted or prop.lower() in pacted or dr.get("continuity_change")
                    if not hit:
                        errors.append(f"{bid}: {prop!r} is {where!r} but {pprops[prop]!r} in {pid} with no action that moves "
                                      "it (continuity)")
        if props and set_known(sets, scene):
            known = " ".join(map(str, sets[scene].get("props") or [])).lower() + " " + " ".join(
                str(chars[c].get("accessories", "")) + " " + str(chars[c].get("wardrobe", "")) for c in chars).lower()
            for prop in props:
                if not (_key_words(prop) & set(words(known))):
                    warnings.append(f"{bid}: prop {prop!r} is not in {scene}'s props or a character's accessories")
        if not overlay:
            prev[scene] = (bid, {**(prev.get(scene, (None, {}, ""))[1]), **props}, acted)
        # time of day / lighting conflicts with the set
        st = sets.get(scene) or {}
        set_time = _times(st.get("time_of_day")) | _times(st.get("lighting"))
        beat_time = _times(dr.get("lighting"))
        if set_time and beat_time and not (beat_time & set_time):
            errors.append(f"{bid}: lighting says {sorted(beat_time)} but {scene} is {sorted(set_time)} (conflict)")
        # eyelines: two people in frame should face each other
        sd = dr.get("screen_direction") if isinstance(dr.get("screen_direction"), dict) else {}
        if len(sd) >= 2:
            for ch, v in sd.items():
                side, face = _side(v), _facing(v)
                if side in ("left", "right") and face and face == side:
                    warnings.append(f"{bid}: {ch} is camera-{side} facing {face}, away from the others (eyeline)")
        # wardrobe and identity in the keyframe prompt
        if b.get("prompt"):
            low = set(words(b["prompt"]))
            for ch in dr.get("characters") or []:
                ward = _key_words(chars.get(ch, {}).get("wardrobe"))
                if ward and not (ward & low):
                    warnings.append(f"{bid}: keyframe prompt does not describe {ch}'s wardrobe ({chars[ch].get('wardrobe')})")
        snd = dr.get("sound") if isinstance(dr.get("sound"), dict) else {}
        if dr.get("dialogue") and str(snd.get("dialogue", "")).strip().lower() in ("none", "no", "-"):
            errors.append(f"{bid}: sound.dialogue says none but the shot has a line (conflicting instructions)")
        # transitions
        if i < len(real) - 1 and _empty(b.get("transition")):
            errors.append(f"{bid}: transition into the next shot missing (hard cut, match cut, J/L cut, overlay, sting…)")
        # flow between shots (continuity.md): each shot picks up from the one before; scene changes are signposted
        if not overlay:
            last = flow_prev
            flow_prev = b
            if last is not None:
                cont = dr.get("continuity") if isinstance(dr.get("continuity"), dict) else {}
                same_scene = (last.get("direction") or {}).get("scene") == dr.get("scene")
                if _empty(cont.get("in")):
                    (errors if same_scene else warnings).append(
                        f"{bid}: continuity.in missing: what it picks up from {last.get('id')} (pose, prop, emotion, "
                        "movement); without it the cut feels like a jump (continuity.md Flow)")
                if not same_scene and dr.get("shot") not in ("establishing", "wide") \
                        and str(last.get("transition") or "").strip().lower() in ("hard cut", "cut", "hard-cut"):
                    warnings.append(f"{last.get('id')}→{bid}: scene change on a plain hard cut: signpost it (establishing "
                                    "shot, match cut, transition shot or a whoosh / sound bridge)")
        # product integration
        said = set(words(" ".join(x.get("text", "") for x in dr.get("dialogue") or [])))
        named = bool(product_words & said)
        if (dr.get("product") or named) and product_at is None and not overlay:
            product_at = (t, bid, i)
            shot = b.get("shot") or {}
            if shot.get("type") == "ai" and b.get("prompt") and "attach" not in b["prompt"].lower():
                warnings.append(f"{bid}: AI product shot: attach the real product photo and keep the label exactly as in it")
        if dialogue_beats is not None and dr.get("dialogue") and not overlay:
            dialogue_beats += 1
        talkers = {x.get("char") for x in dr.get("dialogue") or []}
        listeners = [pf for pf in dr.get("performance") or [] if pf.get("char") not in talkers and pf.get("face")]
        if overlay or dr.get("shot") == "reaction" or (talkers and listeners):
            reactions += 1
        if str((dr.get("sound") or {}).get("laugh") or "none").lower() not in ("none", "no", ""):
            laughs += 1
        if not overlay:
            t += dur
    target = sb.get("duration_s") or direction.get("duration_s") or t
    if real and direction:
        if product_at is None:
            errors.append("no shot shows (product: true) or names the product: it never enters the story (engines/brand.md)")
        else:
            at, pbid, idx = product_at
            if target and at > 0.75 * target:
                errors.append(f"{pbid}: the product first appears at {fmt_tc(at)} of {target} s: an unrelated skit with a pack "
                              "shot at the end; bring it into the story's mechanism earlier")
            if idx == 0 and not (checks.get("product_first_ok") or (af.get("checks") or {}).get("product_first_ok")):
                warnings.append(f"{pbid}: product in the first shot: the need should come a beat before the product")
    # genre authenticity (static)
    if g and real:
        first = real[0]["direction"].get("shot")
        if checks.get("first_shot") and first not in checks["first_shot"]:
            warnings.append(f"{real[0].get('id')}: {gid} usually opens on {' or '.join(checks['first_shot'])}, not {first}")
        kw = checks.get("lighting_any") or []
        if kw:
            for b in real:
                dr = b["direction"]
                if (b.get("shot") or {}).get("type") == "client" or not dr.get("lighting"):
                    continue
                if not any(k in str(dr["lighting"]).lower() for k in kw):
                    warnings.append(f"{b.get('id')}: lighting {dr['lighting']!r} has none of {gid}'s light language "
                                    f"({', '.join(kw[:6])}…)")
        ratio = checks.get("min_reactions", 0)
        if ratio and dialogue_beats and len(chars) >= 2 and reactions / dialogue_beats < ratio:
            (errors if g.get("family") == "comedy" else warnings).append(f"only {reactions} reaction moment(s) for {dialogue_beats} dialogue shots: {gid} needs listeners "
                          f"reacting (≥ {ratio} per line): add reaction overlays or listener performance")
        if checks.get("needs_laughs") and not laughs:
            warnings.append(f"{gid}: no laugh planned in sound.laugh; the profile places laughs after punchlines")


def set_known(sets: dict, scene) -> bool:
    return bool(sets) and scene in sets


def check_footage_claims(crit, where: str, errors: list) -> None:
    """Treatment and storyboard come before any footage: they may never claim clips passed."""
    if not isinstance(crit, dict) or crit.get("footage") not in (None, "none", "not generated"):
        return
    for cat in CRITIQUE:
        notes = str((crit.get(cat) or {}).get("notes") or "")
        if FOOTAGE_CLAIM.search(notes):
            errors.append(f"{where}: critique.{cat} claims footage passed ({notes[:60]!r}) but no footage exists yet: "
                          "score what is planned, mark visual checks open")


def check_prompts(spec: dict, sb: dict, direction: dict | None = None, reg: dict | None = None) -> dict:
    """The drama clip and keyframe prompts against the directed board, before anything is generated."""
    reg = reg or load_registry()
    direction = direction or {}
    errors, warnings = [], []
    beats = {b.get("id"): b for b in sb.get("beats") or []}
    gid = sb.get("genre") or direction.get("genre")
    g = reg["genres"].get(gid) or {}
    look = spec.get("look") or sb.get("look") or direction.get("look") or "realistic"
    locks = spec.get("locks") or {}
    chars = {c.get("id"): c for c in direction.get("characters") or []}
    banned = reg.get("banned_moves", [])
    push_words = reg.get("push_words", [])
    covered = set()
    for p in spec.get("prompts") or []:
        pid = p.get("id", "?")
        kind = p.get("kind", "video")
        if kind in ("client", "character"):
            continue
        bid = p.get("beat")
        if not bid:
            warnings.append(f"{pid}: no 'beat' (the SB-n it films): it cannot be checked against the board")
            continue
        b = beats.get(bid)
        if not b:
            errors.append(f"{pid}: beat {bid!r} is not on the storyboard")
            continue
        covered.add(bid)
        dr = b.get("direction") or {}
        text = " ".join(str(p.get(k) or "") for k in ("subject", "setting", "action", "camera", "look", "dialogue"))
        low = text.lower()
        plocks = p.get("locks") or []
        for k in plocks:
            if k not in locks and k not in (p.get("lock_overrides") or {}):
                errors.append(f"{pid}: lock {k!r} has no text in locks")
        if kind == "video" and MULTI_ACTION.search(str(p.get("action") or "").split(" says")[0]):
            warnings.append(f"{pid}: action may chain several actions: one prop action per clip")
        if kind == "video":
            dlg = [x for x in dr.get("dialogue") or [] if x.get("char") != NARRATOR]   # the VO is laid in the edit
            if dlg:
                want = " ".join(x.get("text", "") for x in dlg)
                said = p.get("dialogue") or " ".join(re.findall(r'"([^"]+)"', str(p.get("action") or "")))
                if words(said) != words(want):
                    errors.append(f"{pid}: spoken words {said!r} differ from {bid}'s line {want!r} (script is law)")
                if not re.search(r"\d+(\.\d+)?\s*[–-]\s*\d+(\.\d+)?\s*s", str(p.get("action") or "")):
                    errors.append(f"{pid}: talking clip without second windows in action (0.0–1.6s: … says: \"…\")")
                for need in ("voice", "pacing"):
                    if need not in plocks:
                        errors.append(f"{pid}: talking clip without the {need!r} lock")
                spk = dlg[0].get("char")
                if not any(k.startswith("voice_") for k in plocks):
                    errors.append(f"{pid}: no voice_<name> lock for the speaker {spk}")
                cta = str(b.get("line", "")) and any(r.get("label") == "cta" and words(r.get("text")) == words(want)
                                                     for r in direction.get("script") or [])
                neg = str(p.get("negative") or "").lower()
                if look == "realistic" and not cta and "camera" not in neg and "never at the camera" not in low \
                        and "off-camera" not in low:
                    warnings.append(f"{pid}: no eyeline guard (\"looking at the camera\" in negative, or \"looking at <other>, "
                                    "never at the camera\")")
            elif dr.get("characters"):
                if "mouth closed" not in low and "speaking" not in str(p.get("negative") or "").lower():
                    warnings.append(f"{pid}: silent shot with people: say \"mouth closed\" or put talking in the negative")
            mv = str(dr.get("movement") or "static").lower()
            cam = str(p.get("camera") or "").lower()
            hit = _banned_in(cam, banned) or (None if mv == "slow-push" else _banned_in(cam, push_words))
            if hit:
                errors.append(f"{pid}: camera asks for {hit!r}, which {bid} ({mv}) does not allow")
            if mv == "static" and not STATIC_WORDS.search(cam):
                warnings.append(f"{pid}: {bid} is static but the camera line does not lock it (\"static locked-off camera\")")
            if mv != "static":
                said_move = any(w in cam for w in MOVE_WORDS.get(mv, (mv.replace("-", " "),)))
                if not said_move:
                    warnings.append(f"{pid}: {bid} plans {mv!r} but the camera line does not say it")
                lock_txt = " ".join(str((p.get("lock_overrides") or {}).get(k) or locks.get(k, "")) for k in plocks)
                if STATIC_WORDS.search(cam) or STATIC_WORDS.search(lock_txt):
                    errors.append(f"{pid}: {bid} moves ({mv}) but the prompt or a lock also says static/locked-off: "
                                  "take the camera lock out of the look lock for moving shots")
            gl = p.get("gen_len_s")
            if isinstance(gl, (int, float)) and isinstance(dr.get("duration_s"), (int, float)) and gl + 1e-9 < dr["duration_s"]:
                errors.append(f"{pid}: gen_len_s {gl} s is shorter than {bid}'s {dr['duration_s']} s")
            n = (dr.get("n") or 0)
            if isinstance(n, (int, float)) and n > 1 and not p.get("attach"):
                warnings.append(f"{pid}: a follow-on shot with nothing attached (master frame or previous last frame)")
        if dr.get("product") and not p.get("attach"):
            errors.append(f"{pid}: product shot without the real product photo attached")
        for ch in dr.get("characters") or []:
            ward = _key_words(chars.get(ch, {}).get("wardrobe"))
            locked = " ".join(str(locks.get(k, "")) for k in plocks).lower()
            if ward and not (ward & set(words(low + " " + locked))):
                warnings.append(f"{pid}: {ch}'s wardrobe is not in the prompt or its locks ({chars[ch].get('wardrobe')})")
        warnings += _vague({"prompt": text}, reg, pid)
    for bid, b in beats.items():
        if (b.get("shot") or {}).get("type") == "ai" and bid not in covered:
            warnings.append(f"{bid}: AI shot with no clip prompt (prompts need 'beat': '{bid}')")
    if spec.get("style") not in (None, "drama", "pixar"):
        warnings.append(f"style {spec.get('style')!r}: these checks are written for drama and pixar")
    return {"ok": not errors, "errors": errors, "warnings": warnings,
            "stats": {"prompts": len(spec.get("prompts") or []), "beats_covered": len(covered), "beats": len(beats)}}


def check_all(folder: Path, prompts: Path | None = None, reg: dict | None = None) -> dict:
    """Every director check whose files exist: the pre-generation gate in one call."""
    reg = reg or load_registry()
    base = folder / "storyboard" if (folder / "storyboard" / "storyboard.json").exists() else folder
    d, sbp = base / "direction.json", base / "storyboard.json"
    prompts = prompts or next((x for x in (folder / "prompts2.json", base / "prompts2.json") if x.exists()), None)
    direction = _load(str(d)) if d.exists() else None
    checks = {}
    if direction is not None:
        checks["direction"] = check_direction(direction, reg)
    if sbp.exists():
        checks["storyboard"] = check_storyboard(_load(str(sbp)), direction, reg)
        if prompts and Path(prompts).exists():
            checks["prompts"] = check_prompts(_load(str(prompts)), _load(str(sbp)), direction, reg)
    errors = [f"{k}: {e}" for k, r in checks.items() for e in r["errors"]]
    warnings = [f"{k}: {w}" for k, r in checks.items() for w in r["warnings"]]
    if not checks:
        errors.append(f"no direction.json or storyboard.json in {folder}")
    return {"ok": not errors, "errors": errors, "warnings": warnings, "checks": {k: r["stats"] for k, r in checks.items()}}


def _load(p: str) -> dict:
    return json.loads(Path(p).read_text(encoding="utf-8"))


def main(argv: list[str]) -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("genres")
    d = sub.add_parser("direction")
    d.add_argument("file")
    s = sub.add_parser("storyboard")
    s.add_argument("file")
    s.add_argument("--direction", help="direction.json (default: the one beside the storyboard, if any)")
    pr = sub.add_parser("prompts")
    pr.add_argument("file")
    pr.add_argument("--storyboard", required=True)
    pr.add_argument("--direction")
    al = sub.add_parser("all")
    al.add_argument("folder")
    al.add_argument("--prompts", help="the drama prompts2.json (default: prompts2.json in the folder, if any)")
    a = ap.parse_args(argv)
    reg = load_registry()
    if a.cmd == "genres":
        errs = check_profiles(reg)
        out = {"ok": not errs, "errors": errs,
               "genres": {k: f"{v['name']} ({v['family']})" for k, v in reg["genres"].items()}}
    elif a.cmd == "direction":
        out = check_direction(_load(a.file), reg)
    elif a.cmd == "prompts":
        dpath = a.direction or (Path(a.storyboard).parent / "direction.json")
        direction = _load(str(dpath)) if Path(dpath).exists() else None
        out = check_prompts(_load(a.file), _load(a.storyboard), direction, reg)
    elif a.cmd == "all":
        out = check_all(Path(a.folder), Path(a.prompts) if a.prompts else None, reg)
    else:
        dpath = a.direction or (Path(a.file).parent / "direction.json")
        direction = _load(str(dpath)) if Path(dpath).exists() else None
        out = check_storyboard(_load(a.file), direction, reg)
        if direction is None:
            out["warnings"].insert(0, "no direction.json: characters, sets and script coverage not checked")
    print(json.dumps(out, ensure_ascii=False, indent=1))
    return 0 if out["ok"] else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
