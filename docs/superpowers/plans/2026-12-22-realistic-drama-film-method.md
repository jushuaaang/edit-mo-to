# Realistic Drama Film Method Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Make every `look: realistic` drama job pass a before-credits chain (script, world, shot table, props, board, locks, prompt lint, fresh judge, pilot) and match the six reference films' floor, on Flow or Seedance.

**Architecture:** Fold the LO pack into the existing drama path: a new look module `director/looks/realistic.md` (loaded by `context_pack.py --look realistic`), realistic-only checks added to `director_check.py` (keyed on `look == "realistic"` so pixar/cartoon/old jobs are untouched), two small new tools (`drama_lock.py` for voices/words, `take_check.py` for per-clip take choice, `judge_brief.py` for the fresh judge), and agent/skill wiring.

**Tech Stack:** Python 3 (tools venv), pytest, JSON plans, markdown agent/skill files; faster-whisper (installed), speechbrain (to add) for voice similarity.

**Spec:** `docs/superpowers/specs/2026-12-22-realistic-drama-film-method-design.md` (read it first). Source rules: the LO pack (scratchpad copy `/private/tmp/claude-501/s/700093636378/scratchpad/drive_dl/pack/LO Skills Pack/skills/`, read-only; never run its scripts or `install.py`). Background: `docs/james-movie-sop-study.md` (local only).

## Global Constraints

- Every new check runs only when `look == "realistic"` (default look is realistic, so key on the effective look of the job, and on the presence of the new fields for back-compat where noted). Pixar, cartoon, UGC and other styles: no behaviour change.
- `director_check.py all tools/examples/drama_director` keeps passing (the sitcom example); the full test suite keeps passing.
- Floor numbers (spec §5): shot median ~1.5-2.0 s; film speech 2.3-2.8 w/s; while talking up to ~4.0 w/s; hook first line ≤ `hook_s` = 2.0 s (unchanged); reaction takes ~1.5 s; master -14 LUFS, true peak ≤ -1 dBTP; no score unless the brief asks.
- Kept everywhere: no zoom / crop / punch-in, no slow-mo fixes, clips x1, approve before generating, no repeated shots, no dissolves for smoothing.
- Committed text is in our own words: no other team's names, client, job codes or costs. Source tags look like `(LO pack v2026-12-09, film-craft §2b)` or `(reference film 3)`.
- Seedance-only rules are WARNINGS on Flow; generator-independent rules are ERRORS (spec "Calls made after the builder check").
- Flow prompts stay compact (Subject / Setting / Action / Camera / Style + short locks); never paste the pack's long lock blocks.
- Do not commit or push unless the editor asks (session rule). Run tests with `cd "{root}/.claude/edit-mo-to/tools" && ./.venv/bin/python -m pytest <file> -q`.

## Review Focus

1. An old realistic job folder with no `scenes`, `walls`, `cameras` fields: must still pass `check_all` with WARNINGS only until the job opts in (`"method": "film"` in direction.json); a job with `"method": "film"` gets ERRORS. → Task 3 `test_old_realistic_job_warns_not_errors`.
2. A prompt with in-clip cuts (`beats: ["SB-3","SB-4"]`) must check every beat's line and START/LAST, not only the first. → Task 5 `test_multi_beat_prompt_checks_every_beat`.
3. A hard word inside a quoted line but with punctuation/case ("Rozabella," / "ROZABELLA") must match the locked spelling. → Task 7 `test_hard_word_match_ignores_case_and_punctuation`.
4. A judge verdict written before the last edit of `prompts2.json` must block (stale GO), including when only the mtime changed. → Task 6 `test_stale_go_blocks`.
5. A take with no speech (insert, silent reaction) must not fail the word/voice checks. → Task 8 `test_silent_take_skips_speech_checks`.

---

### Task 1: Look-scoped floor + rule changes

**Files:**
- Modify: `.claude/edit-mo-to/director/genres.json` (new top-level key `looks`)
- Modify: `.claude/edit-mo-to/tools/director_check.py` (`_genre` / wps / shot_s use the look floor)
- Modify: `.claude/edit-mo-to/preferences.md` (Drama, realistic look lines 81, 102, 104)
- Modify: `.claude/edit-mo-to/my-preferences.md` (line 13 scoped "except realistic drama"; line 65 punch-in scoped out of realistic drama; dated note)
- Modify: `.claude/edit-mo-to/director/README.md` (scoped-exceptions table: realistic rows)
- Test: `.claude/edit-mo-to/tools/tests/test_director_check.py`

**Interfaces:**
- Produces: `genres.json["looks"]["realistic"] = {"shot_s": [1.0, 3.0], "talk_wps": 4.0, "film_wps": 2.9, "reaction_s": [1.0, 2.0], "wide_share": [0.05, 0.15], "lufs": -14, "true_peak": -1}`; `director_check.look_floor(reg: dict, look: str) -> dict | None`.
- Rule: for `look == "realistic"`, the per-shot wps check uses `talk_wps`, the whole-script wps uses `film_wps`, and `shot_s` warnings use the floor's `shot_s` instead of the genre's.

- [ ] **Step 1: Write the failing tests**

```python
def test_realistic_shot_wps_uses_talk_rate(board, direction):
    b = copy.deepcopy(board); d = copy.deepcopy(direction); d["look"] = b["look"] = "realistic"
    beat = next(x for x in b["beats"] if x.get("direction", {}).get("dialogue"))
    beat["direction"]["duration_s"] = 2.0
    beat["direction"]["dialogue"][0]["text"] = beat["line"] = "one two three four five six seven"  # 3.5 w/s
    r = dc.check_storyboard(b, d)
    assert not any("words in" in e for e in r["errors"])

def test_pixar_keeps_genre_wps(board, direction):
    # same 3.5 w/s line on look pixar still errors at the genre's wps
    ...
    assert any("words in" in e for e in r["errors"])

def test_look_floor_registry():
    assert dc.look_floor(dc.load_registry(), "realistic")["talk_wps"] == 4.0
    assert dc.look_floor(dc.load_registry(), "pixar") is None
```

- [ ] **Step 2: Run, expect FAIL** (`look_floor` undefined).
- [ ] **Step 3: Implement** `look_floor` and use it at the two wps sites (lines ~247 and ~352) and the `shot_s` warning; add the `looks` key to genres.json; make `check_profiles` ignore it.
- [ ] **Step 4: Edit the rule files** exactly as the spec §7 says: preferences.md realistic lines replaced by the floor (dirty singles / over-the-shoulder as default dialogue coverage, wides 5-15 % purposeful, shots ~1.5-2 s, no score unless the brief asks, master -14 LUFS); my-preferences.md line 13 → "Drama (not realistic): every shot ..." and line 65 → "(not realistic drama)"; add `[editor 2026-12-22: realistic drama follows the reference films]`. README exceptions table: add the realistic rows.
- [ ] **Step 5: Run the whole `test_director_check.py` and `test_pixar_director.py`, expect PASS.**

### Task 2: Realistic look module + engine and genre ports

**Files:**
- Create: `.claude/edit-mo-to/director/looks/realistic.md`
- Modify: `.claude/edit-mo-to/director/engines/cinematography.md`, `continuity.md`, `sound-edit.md`, `critique.md`, `story.md`
- Modify: `.claude/edit-mo-to/director/genres.json` + `genres/commercial.md` (new `### supplement-transformation` profile, family commercial)
- Test: `.claude/edit-mo-to/tools/tests/test_context_pack.py`, `test_director_check.py`

**Interfaces:**
- Produces: `context_pack.py drama --look realistic` includes `looks/realistic.md` (existing `_look` mechanism); genre id `supplement-transformation` with all 12 dimensions + Rules.

Content of `looks/realistic.md` (sections, each rule with its source tag; Seedance-only rules marked `[Seedance-proven: A/B on Flow]`):
1. The bar: one film, one set, one face per character; film-level verdict first.
2. The floor numbers (Task 1 values) and what the reference films do (story template from spec §4, coverage mix, captions, sound).
3. The pre-credit chain (spec §1 table) with the gate phrase for each stage.
4. Prompt rules (spec §2): the compact block order for Flow, the write/never-write table, traps.
5. In-clip cuts on Flow (editor's "test in pilot"): prompt form "Shot 1 … Hard cut. Shot 2 …" with each beat's START / LAST FRAME, 2-3 cuts per 8 s clip; fallback one clip per board shot.
6. Seedance path (spec §6).
7. Take choice (stage 9) and what a FAIL means.
Engines get the film-craft items listed in spec §3, each as 1-3 lines pointing to `looks/realistic.md` for detail (don't duplicate).

- [ ] **Step 1: Failing tests:** `test_context_pack_realistic_look_included` (pack text contains "one face per character" and "look:realistic" in names); `test_supplement_transformation_profile_complete` (`dc.check_profiles() == []` and the id in the registry with family commercial).
- [ ] **Step 2: Run, expect FAIL.**
- [ ] **Step 3: Write the files.**
- [ ] **Step 4: Run both test files, expect PASS.**

### Task 3: World lock + script risks (check_direction)

**Files:**
- Modify: `.claude/edit-mo-to/tools/director_check.py` (`check_direction`)
- Modify: `.claude/edit-mo-to/director/engines/continuity.md` (schema lines)
- Test: `.claude/edit-mo-to/tools/tests/test_director_film.py` (new)

**Interfaces:**
- Opt-in: `direction["method"] == "film"` (written by the drama agent for every new realistic job). Without it on a realistic job, the new checks are warnings; with it, errors.
- New `sets[]` fields: `walls: {"N": str, "E": str, "S": str, "W": str}`, `floor: str`, `light: str` (physical words), `cameras: [{"id": str, "faces": "N|E|S|W", "behind": str, "not": str}]`, optional `world_map: str` (exteriors).
- New top-level `script_risks: [{"n": int, "risk": "grammar|clipped|stock|shout|hard_word", "note": str}]`.
- `check_direction` errors (film method): a set missing any of the four walls, `floor`, `light`, or ≥1 camera; a camera without `behind` or `not`; `light` containing a mood word from `reg["vague_phrases"]` or "dramatic"/"moody"; a script row containing a phrase from a small stock-phrase list (`"a lot of"`, `"get it"`, `"kind of"`) or a line starting with a verb with no subject and no `script_risks` entry for that row → warning "flag to the editor".

- [ ] **Step 1: Failing tests** `test_film_set_needs_four_walls_floor_light_cameras`, `test_camera_needs_behind_and_not`, `test_mood_light_is_error`, `test_old_realistic_job_warns_not_errors` (example direction with look realistic and no `method`: same findings as warnings, `ok` true), `test_stock_phrase_without_risk_warns`.
- [ ] **Step 2: Run, expect FAIL.**
- [ ] **Step 3: Implement** a `_film_sets(d, reg, sink)` helper where `sink` is `errors` or `warnings` by opt-in.
- [ ] **Step 4: Run, expect PASS; run the full director tests.**

### Task 4: Beat map, shot table and prop plan (check_storyboard)

**Files:**
- Modify: `.claude/edit-mo-to/tools/director_check.py` (`check_storyboard` / `_extra_storyboard_checks`)
- Modify: `.claude/edit-mo-to/director/engines/storyboard.md` (fields)
- Test: `.claude/edit-mo-to/tools/tests/test_director_film.py`

**Interfaces:**
- New top-level `scenes: {"<scene id>": {"set": "SET-n", "feel": [start, end], "turn": "SB-n", "ladder": {"setup": size, "conflict": size, "turn": size}, "line_180": str, "holds": ["phrase:seconds"]}}`.
- New per-beat `direction` fields: `camera_id` (one of the set's camera ids), `eyeline` ("screen-left"|"screen-right"|"down"|"off"), `others` (str), `start` (str), `last_frame` (str), optional `chain` (`{"id": str, "link": "cause|motion|landing|notice|attempt|help|completion|reaction", "sound": str}`).
- Errors (film method): beat missing camera_id/eyeline/start/last_frame; `camera_id` not registered on its set; `start` of beat n ≠ `last_frame` of the previous non-overlay beat in the same scene (normalised whitespace/case); the turn beat's shot not the tightest size used in the scene, or a tighter size used before the turn (order: wide < medium < mcu < close-up < ecu; inserts/pov/reaction ignored); a beat whose dialogue the beat map marks as the turn without a following `reaction` beat; a prop whose place changes between consecutive beats without a `prop_action` that names the prop (TELEPORT, today a warning → error under film method); an action chain id missing links between its first and last link present.
- Warning: insert share < 5 % of beats; wide/establishing share > 15 %.

- [ ] **Step 1: Failing tests** `test_start_must_copy_previous_last_frame`, `test_camera_id_must_be_registered`, `test_tightest_size_only_on_turn`, `test_turn_needs_listener_reaction`, `test_prop_teleport_is_error_in_film_method`, `test_chain_missing_link_errors`, `test_overlay_beats_skipped_in_start_chain`.
- [ ] **Step 2: Run, expect FAIL.**
- [ ] **Step 3: Implement** `_film_board(beats, sb, direction, reg, sink)`.
- [ ] **Step 4: Run, expect PASS.**

### Task 5: Prompt lint for realistic (check_prompts) + in-clip cuts

**Files:**
- Modify: `.claude/edit-mo-to/tools/director_check.py` (`check_prompts`)
- Modify: `.claude/edit-mo-to/tools/plan_tools.py` only if `check-prompts` rejects a `beats` list (keep `beat` working)
- Test: `.claude/edit-mo-to/tools/tests/test_director_film.py`

**Interfaces:**
- A prompt may carry `"beats": ["SB-3", "SB-4"]` (in-clip cuts) instead of `"beat"`; `covered` and every per-beat check run for each listed beat; the prompt's `action` must contain "Hard cut" between beats and each beat's `last_frame` text.
- Errors (generator-independent, realistic): polish words (`cinematic`, `85mm`/`85 mm`, `rim light`, `hyper-detailed`, `hyperreal`, `pores and sweat`) outside `negative`; a negated feature in subject/action (`\b(no|without|never a?)\s+(smile|beard|moustache|mustache|glasses|hat|tattoo|freckles)\b` or `-free\b`); an ownerless body part (`\bthe (hand|hands|arm|finger|fingers)\b` not preceded within 3 words by a character name or "his/her/their"); more than 2 distinct speakers across the prompt's beats; a speaker without `voice_<name>` lock (exists); a beat prop state (from `props`) missing word for word from the prompt text; camera side ≠ eyeline side (`at (his|her) (LEFT|RIGHT) side` with `screen-(RIGHT|LEFT)` of the other side); "counts on (his|her) fingers".
- Warnings (Seedance-proven, Flow unverified): `\b(in line|queue|joins the line)\b`; a soft/blurred background phrase without "empty"; a shouted-line word (`shouts|screams|yells|panicking`) in a dialogue beat; prompt text > 900 characters on Flow (`generator` flow) → "may be policy-blocked".

- [ ] **Step 1: Failing tests** `test_polish_word_error`, `test_negated_feature_error`, `test_ownerless_hand_error`, `test_three_speakers_error`, `test_prop_state_must_be_verbatim`, `test_camera_side_must_match_eyeline`, `test_line_word_warns_on_flow`, `test_multi_beat_prompt_checks_every_beat`, `test_long_flow_prompt_warns`.
- [ ] **Step 2: Run, expect FAIL.**
- [ ] **Step 3: Implement** `_film_prompt_lint(p, beats, sb, direction, look, generator, errors, warnings)`.
- [ ] **Step 4: Run, expect PASS; run `plan_tools.py check-prompts` on a two-beat spec to confirm it accepts `beats`.**

### Task 6: Fresh outside judge

**Files:**
- Create: `.claude/edit-mo-to/tools/judge_brief.py`
- Modify: `.claude/edit-mo-to/tools/director_check.py` (`check_all` / `check_prompts` read the verdict)
- Modify: `.claude/agents/qa.md` (new gate `judge`)
- Test: `.claude/edit-mo-to/tools/tests/test_judge_brief.py`

**Interfaces:**
- `judge_brief.py <video_folder>` → writes `<video_folder>/storyboard/judge_BRIEF.md` listing only file paths (brief, direction.json, storyboard.json, prompts2.json, cast/words.json, cast/voices.json if present) and the checklist from the LO pack `outside-judge.md` rewritten in our words; prints `{"brief": path, "inputs": [...]}`. Function `build_brief(folder: Path) -> tuple[str, list[str]]`.
- Verdict file `<video_folder>/storyboard/judge.json`: `{"verdict": "GO"|"FIX", "prompts_sha1": str, "must": [str], "should": [str], "not_checked": [str]}`. Use the sha1 of prompts2.json (not mtime) so a touched-but-unchanged file isn't stale and an edited one is.
- `director_check` (realistic + film method, when prompts2.json exists): error if judge.json missing, verdict FIX, `must` non-empty, or `prompts_sha1` ≠ current sha1.
- qa.md gate `judge`: dispatched FRESH (never a fork), reads only the brief, writes judge.json with the sha1 that `judge_brief.py --sha1 <prompts2.json>` prints.

- [ ] **Step 1: Failing tests** `test_brief_lists_only_files`, `test_missing_verdict_blocks`, `test_fix_verdict_blocks`, `test_stale_go_blocks`, `test_go_with_matching_sha_passes`.
- [ ] **Step 2: Run, expect FAIL.**
- [ ] **Step 3: Implement** `build_brief`, `sha1_of(path) -> str`, and the verdict check `_judge_ok(folder: Path, prompts: Path) -> str | None` (returns the error text or None).
- [ ] **Step 4: Run, expect PASS.**

### Task 7: Cast, voice and word locks

**Files:**
- Create: `.claude/edit-mo-to/tools/drama_lock.py`
- Modify: `.claude/edit-mo-to/tools/director_check.py` (prompt lint uses words.json)
- Test: `.claude/edit-mo-to/tools/tests/test_drama_lock.py`

**Interfaces:**
- `cast/words.json`: `{"<script word>": {"say": str, "hear": [str], "speaker": str, "status": "locked"|"watch"}}`.
- `cast/voices.json`: `{"<CHAR-n>": {"profile": str, "ref": "<path to reference clip or sample>", "ref_s": float, "generator": "flow"|"seedance"}}`.
- `drama_lock.py check <video_folder>` → `{"ok", "errors", "warnings"}`: every speaking character in direction.json has a voices.json entry; Seedance refs `ref_s >= 9.5`; Flow refs may be `null` until the pilot (warning "set after the pilot"); every word in `direction["hard_words"]` (new list; the product name is always included) has a words.json entry; numbers in script lines written as digits → warning "write numbers as words".
- `normalise(word: str) -> str` (lowercase, strip punctuation) shared with `director_check` for the prompt rule: a hard word appearing in a prompt's dialogue in its plain spelling instead of `say` → error.

- [ ] **Step 1: Failing tests** `test_missing_voice_entry_errors`, `test_seedance_sample_too_short_errors`, `test_flow_ref_null_warns_until_pilot`, `test_hard_word_needs_entry`, `test_plain_hard_word_in_prompt_errors`, `test_hard_word_match_ignores_case_and_punctuation`, `test_digits_in_lines_warn`.
- [ ] **Step 2: Run, expect FAIL.**
- [ ] **Step 3: Implement.**
- [ ] **Step 4: Run, expect PASS.**

### Task 8: Take choice checks (per clip, right after render)

**Files:**
- Create: `.claude/edit-mo-to/tools/take_check.py`
- Modify: `.claude/edit-mo-to/tools/requirements.txt` (add `speechbrain`)
- Test: `.claude/edit-mo-to/tools/tests/test_take_check.py`

**Interfaces:**
- `take_check.py <clip.mp4> --video-folder <vf> --beat SB-n [--beats SB-3,SB-4] [--speaker CHAR-n]` → `{"verdict": "PASS"|"CHECK"|"FAIL", "words": {...}, "voice": {...}, "lips": {...}}`.
- Words: transcribe with faster-whisper `small.en` and `medium.en`, no initial prompt; FAIL if a script word is missing in both, an extra word appears in both, a line appears twice, or a `words.json` hard word is not in any `hear` form; fillers (oh, uh, um) ignored on both sides; "$600" reads as "six hundred dollars".
- Voice: speaker embedding (speechbrain ECAPA) cosine vs `voices.json` ref; PASS ≥ 0.45, CHECK 0.30-0.45 or line < 1 s, FAIL < 0.30 or closer to another character's ref. Skipped (PASS, `"skipped": "no ref yet"`) when the ref is null.
- Lips: call existing `lip_sync.py lag`; |lag| ≥ 3 frames at 24/30 fps → FAIL, 2 → CHECK.
- Silent takes (no dialogue in the beat(s)): words and voice skipped, only "no invented speech" (any word heard by both models → CHECK).
- Pure functions to test without models: `score_words(script: str, heard_a: list[str], heard_b: list[str], hard: dict) -> dict`, `score_voice(sim_self: float, sim_others: dict[str, float], dur_s: float) -> str`, `verdict(parts: dict) -> str`.

- [ ] **Step 1: Failing tests** on the pure functions: `test_missing_word_in_both_fails`, `test_missing_in_one_model_checks`, `test_hard_word_needs_hear_form`, `test_dollar_digits_normalised`, `test_voice_thresholds`, `test_closer_to_other_character_fails`, `test_silent_take_skips_speech_checks`.
- [ ] **Step 2: Run, expect FAIL.**
- [ ] **Step 3: Implement**; model loading lazy, behind the CLI only.
- [ ] **Step 4: Run, expect PASS. Then `./.venv/bin/python -m pip install speechbrain` and one manual run on any existing drama clip to see real output.**

### Task 9: Agent and skill wiring

**Files:**
- Modify: `.claude/agents/drama.md` (realistic look section rewritten around the chain; voices; Flow in-clip-cut template; Seedance template pointer; dialogue clean-up loudness -14 LUFS; Clip QC adds `take_check.py`)
- Modify: `.claude/agents/qa.md` (judge gate; film-level verdict first at the build gate)
- Modify: `.claude/skills/edit-mo-to/SKILL.md` (realistic drama: dispatch with `--look realistic` and `method: film`; gate order script → world/board → cast/voice/words → prompts + lint + judge → ⛔ approve → pilot (~30 s) → ⛔ editor approves pilot → rest)
- Modify: `.claude/skills/edit-lahat/SKILL.md` (same chain; pilot self-gated by the QA build gate; realistic drama `music: null` unless the brief asks; Seedance through the existing Higgsfield loop with references/extension)
- Modify: `.claude/edit-mo-to/director/README.md` (step mapping rows for the new stages)
- Test: `.claude/edit-mo-to/tools/tests/test_edit_lahat_skill.py`, `test_context_pack.py`

- [ ] **Step 1: Failing tests:** edit-lahat skill text contains "music: null" for realistic drama and "pilot"; edit-mo-to skill contains "--look realistic" and "judge"; drama.md contains "take_check.py" and "Hard cut".
- [ ] **Step 2: Run, expect FAIL.**
- [ ] **Step 3: Edit the files.**
- [ ] **Step 4: Run the full suite (`-q`), expect PASS.**

### Task 10: Worked example + pilot acceptance

**Files:**
- Create: `.claude/edit-mo-to/tools/examples/drama_film/` (`direction.json`, `storyboard.json`, `prompts2.json`, `cast/words.json`, `cast/voices.json`, `storyboard/judge.json`) — a fictional supplement brand, `supplement-transformation` format, ~45 s pilot length, 2 sets, 3 characters, one in-clip-cut prompt.
- Test: `.claude/edit-mo-to/tools/tests/test_director_film.py`

- [ ] **Step 1: Failing test** `test_film_example_passes_all`: `dc.check_all(EX_FILM)["ok"] is True` and `drama_lock.check(EX_FILM)["ok"] is True`.
- [ ] **Step 2: Run, expect FAIL** (no folder).
- [ ] **Step 3: Write the example** until both pass.
- [ ] **Step 4: Full suite PASS.**
- [ ] **Step 5 (manual, needs the editor's OK and credits): pilot on Joshua's own Flow (Pro). Budget: the editor has 50 credits (Omni 1.1 Flash ≈ 7 cr per 4 s clip on past jobs; read the real cost in Flow before submitting).** Run `/edit-mo-to` on a real or test realistic drama brief through the chain to the pilot (sheets and keyframes are free Flow images). Generate a ~15 s pilot of at most 3-4 clips (x1, Omni 1.1 Flash): one clip carries the in-clip-cuts test (2-3 hard cuts), the others are one-shot clips; keep ~20 credits for retries. State the total before submitting. Measure it like the reference films (shot median, w/s, first-line time, LUFS) and compare side by side with 2 reference films; record whether Flow held the in-clip cuts. If not, switch `looks/realistic.md` §5 to the one-clip-per-shot fallback.
