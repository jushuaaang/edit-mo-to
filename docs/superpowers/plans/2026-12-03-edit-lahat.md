# edit-lahat Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** A new `/edit-lahat` skill that runs a client video from brief to a finished, captioned, music-mixed CapCut project with Claude making every decision and generating the AI clips, plus the tools it needs for strict clip QC, a retry cap, captions from the clips' own audio, and an every-timeline check.

**Architecture:** edit-lahat is a new skill that reuses the edit-mo-to agents (style agents, `editor`, `qa`) and tools; it removes the gates instead of forking the pipeline. New tool code is small and lives next to the existing tools in `.claude/edit-mo-to/tools/`: a takes ledger (`takes.py`), a `--strict` mode in `qc_clips.py`, a from-clips caption path in `captions.py` / `build_project.py`, a text-style field in `capcut_project.segments`, and a `timelines` command in `qa_check.py`. One task finds and fixes, at the source, why later timelines drifted in past jobs.

**Tech Stack:** Python 3 (stdlib, Pillow, numpy via librosa), pytest, VectCutAPI/CapCut drafts, Claude in Chrome for Google Flow / Higgsfield.

**Spec:** `docs/superpowers/specs/2026-12-03-edit-lahat-design.md`

## Global Constraints

- Stops are exactly: start (account + model, + voice for VO-led styles), script (only when the brief has none), login wall, review. Nothing else asks the editor, except quitting CapCut when it is running at build time (asked once, after all other work).
- The start answer approves this video's clip credits, Suno music and the named voice. It replaces "approve before generating" for edit-lahat only; `/edit-mo-to` is unchanged.
- Max 3 takes per clip (1 + 2 retries), then build with the best take and flag it. No per-video budget.
- Site: Google Flow by default; Higgsfield when the editor says so. x1 outputs, shortest length, reuse takes first. Client-specific Chrome profiles: local client notes.
- Voice: the editor's named voice, else talking styles use the clips' own audio; VO-led styles get the voice from the start question. ElevenLabs on a non-Uvola job only when named there.
- Captions at the build; brief's caption style copied into the plan's `captions_style`; identical style on every timeline; word-exact timing.
- `/edit-mo-to`, its agents' behaviour, and the GUI app are not changed (chat only in v1).
- Tests: `cd .claude/edit-mo-to/tools && python3 -m pytest tests -q` stays green. Never commit `my-preferences.md`, `clients/`, `edit-patterns.jsonl`, `_practice/`.

## Review Focus

1. **Talking-clip video with no VO track** (the default voice): captions and caption QA must work from the clips' own audio, not crash on "no VO segments". → Task 3 test `test_from_clips_without_vo_track`.
2. **A clip whose 3rd take also fails**: the ledger must refuse a 4th take and `flagged` must list it with its best take, so the hand-over table shows it. → Task 1 test `test_fourth_take_refused_and_flagged`.
3. **Hooks with different `vo_in` / lengths**: B-roll on timeline 2+ must sit on its own plan times, not timeline 1's. → Task 4 regression test + Task 5 `test_broll_shift_on_second_timeline_fails`.
4. **Captions added per timeline with one timeline styled differently** (e.g. a revision rebuilt one timeline's captions): must FAIL. → Task 5 `test_caption_style_mismatch_fails`.
5. **A clip with a sharp subject and a fake-blurred background**: must FLAG in strict mode, while a naturally sharp clip passes. → Task 2 `test_background_blur_flag`.

---

### Task 1: Takes ledger (`takes.py`)

**Files:**
- Create: `.claude/edit-mo-to/tools/takes.py`
- Test: `.claude/edit-mo-to/tools/tests/test_takes.py`

**Interfaces:**
- Produces:
  - `MAX_TAKES = 3`
  - `record(folder: Path, pid: str, file: str, verdict: str, reasons: list[str]) -> dict` — appends `{take, file, verdict, reasons, at}` to `<folder>/.edit-mo-to/takes.json` (atomic write, like `collect_download.py`'s collected.json); `verdict` in `{"pass","fail"}`; raises `TakeLimit` when `pid` already has `MAX_TAKES` takes or a pass.
  - `status(folder: Path, pid: str) -> {"takes": int, "passed": bool, "allowed": bool}` — `allowed` = not passed and takes < MAX_TAKES.
  - `best(folder: Path, pid: str) -> dict | None` — the pass take, else the fail take with the fewest reasons (latest on a tie).
  - `flagged(folder: Path) -> list[{"id", "file", "reasons"}]` — every pid with MAX_TAKES fails and no pass, its best take.
  - CLI: `takes.py record <folder> <id> <file> --verdict pass|fail [--reason R ...]`, `status <folder> <id>`, `best <folder> <id>`, `flagged <folder>`; prints JSON; `record` past the limit prints `{"ok": false, "error"}` and exits 2.

- [ ] **Step 1: Write the failing tests** in `tests/test_takes.py` (use `tmp_path`):
  - `test_first_fail_allows_retry`: one fail → `status == {"takes": 1, "passed": False, "allowed": True}`.
  - `test_pass_stops_retries`: fail then pass → `allowed is False`, `best(...)["verdict"] == "pass"`, `record` again raises `TakeLimit`.
  - `test_fourth_take_refused_and_flagged`: three fails with reasons `["a","b"]`, `["a"]`, `["a","b","c"]` → 4th `record` raises `TakeLimit`; `flagged(folder) == [{"id": "C07", "file": <take 2 file>, "reasons": ["a"]}]`.
  - `test_cli_record_past_limit_exits_2`: subprocess, exit code 2 and `"ok": false`.
  - `test_unreadable_ledger_fails_closed`: a corrupt `takes.json` → `record` raises (never silently resets the count).
- [ ] **Step 2: Run** `python3 -m pytest tests/test_takes.py -q` — Expected: FAIL (module not found).
- [ ] **Step 3: Implement `takes.py`** with the interfaces above (stdlib only).
- [ ] **Step 4: Run** `python3 -m pytest tests/test_takes.py -q` — Expected: PASS.
- [ ] **Step 5: Commit** `git add .claude/edit-mo-to/tools/takes.py .claude/edit-mo-to/tools/tests/test_takes.py && git commit -m "feat(edit-lahat): takes ledger, 3 takes per clip then flag"`

### Task 2: Strict clip QC (`qc_clips.py --strict`)

**Files:**
- Modify: `.claude/edit-mo-to/tools/qc_clips.py` (`qc_clip`, `run`, `main`; new helpers)
- Test: `.claude/edit-mo-to/tools/tests/test_qc_clips.py`

**Interfaces:**
- Produces:
  - `dense_times(use: tuple[float, float], step: float = 0.5) -> list[float]` — every `step` s across the use span, first and last frame included.
  - `background_blur(frame: Path) -> float` — edge energy (Pillow `ImageFilter.FIND_EDGES`, mean) of the outer border band (outer 20% of width and height) divided by that of the centre box; low = background much softer than subject.
  - `BLUR_RATIO` constant: a clip FLAGs `background blur <ratio>` when the median ratio over its dense frames is below it.
  - `qc_clip(..., strict: bool = False)`; `run(..., strict: bool = False)`; CLI `--strict`. In strict mode each result also has `"dense": "<stem>_dense.jpg"` (a grid of the dense frames, 6 per row, via `strip` per row stacked) for Claude's frame-by-frame look (artefacts, hands, speaker, lips), and the blur flag. Non-strict output is unchanged.

- [ ] **Step 1: Write the failing tests:**
  - `test_dense_times_cover_span`: `dense_times((0.0, 2.0)) == [0.0, 0.5, 1.0, 1.5, 2.0]`; `dense_times((1.0, 1.2))` has first 1.0 and last 1.2.
  - `test_background_blur_flag`: make two 1080x1920 PNGs with Pillow — a sharp checkerboard everywhere, and the same with the border band Gaussian-blurred (radius 12). `background_blur(sharp) > BLUR_RATIO > background_blur(blurred)`.
  - `test_strict_adds_dense_sheet_and_keeps_default_output`: on a short ffmpeg-generated test clip (`testsrc`, 2 s), `qc_clip(strict=True)` has `"dense"` and the file exists; `strict=False` result has no `"dense"` key.
- [ ] **Step 2: Run** `python3 -m pytest tests/test_qc_clips.py -q` — Expected: the new tests FAIL.
- [ ] **Step 3: Implement** the helpers and the `strict` path. Calibrate `BLUR_RATIO` on real accepted clips from a past job folder (e.g. a finished job's `clips/` folder): pick the value where every accepted clip passes and an obviously portrait-mode clip fails; write the folder used and the measured range in a comment next to the constant.
- [ ] **Step 4: Run** `python3 -m pytest tests/test_qc_clips.py -q` — Expected: PASS.
- [ ] **Step 5: Commit** `git commit -am "feat(edit-lahat): qc_clips --strict, dense frame sheet and background-blur flag"` (add the test file if new tests are in it).

### Task 3: Captions from the clips' own audio

**Files:**
- Modify: `.claude/edit-mo-to/tools/captions.py`, `.claude/edit-mo-to/tools/build_project.py` (`add_captions`, `captions` CLI), `.claude/edit-mo-to/tools/qa_check.py` (`captions` command input)
- Test: `.claude/edit-mo-to/tools/tests/test_captions.py`, `tests/test_build_project.py`

**Interfaces:**
- Consumes: `media_timing.transcribe(audio: Path, ...) -> list[dict]` (cached word list `{word, start, end}`), `capcut_project.segments` dump.
- Produces:
  - `captions.clip_audio_words(dump: dict, transcripts: dict[str, list[dict]]) -> list[dict]` — for each video segment whose `source` is in `transcripts` and whose `volume` is > 0, the transcript words fully inside `[src_in, src_in + duration * speed)` mapped to timeline time `at + (t - src_in) / speed`; sorted by start. Words of a muted segment are skipped.
  - `build_project.add_captions(..., from_clips: bool = False)` and CLI `captions ... --from-clips`: timings come from `clip_audio_words` (transcribing each audible talking clip with `media_timing.transcribe`), then `script_words` → `chunk` as today, skipping `to_timeline`. `--from-clips` with `--timings` is an error.
  - `qa_check.py captions ... --from-clips`: same word source for `caption_words` / `caption_sync`.

- [ ] **Step 1: Write the failing tests:**
  - `test_clip_audio_words_maps_src_to_timeline`: segment `at=2.0, src_in=1.0, duration=2.0, speed=1.0, volume=1.0`, transcript words at 0.5 (before src_in), 1.2–1.5, 2.8–3.1 (crosses the out point at 3.0) → only the 1.2 word, at 2.2–2.5.
  - `test_clip_audio_words_skips_muted_and_handles_speed`: muted segment yields nothing; `speed=2.0` halves the offsets.
  - `test_from_clips_without_vo_track` (build_project): a dump with two talking clips and no `vo*` audio track, fake `transcribe` and fake `post` → caption chunks are made (no "no caption chunks" error), first chunk starts at the first word's timeline time.
  - `test_from_clips_and_timings_conflict`: CLI with both → non-zero exit and an error message.
- [ ] **Step 2: Run** `python3 -m pytest tests/test_captions.py tests/test_build_project.py -q` — Expected: new tests FAIL.
- [ ] **Step 3: Implement** the interfaces above.
- [ ] **Step 4: Run** the same command — Expected: PASS.
- [ ] **Step 5: Commit** `git commit -am "feat(edit-lahat): captions timed from the clips' own audio (--from-clips)"`

### Task 4: Find and fix why later timelines drift

Use superpowers:systematic-debugging. The editor reported: on multi-timeline projects (one timeline per hook), timelines after the first had B-roll in the wrong positions and captions styled differently.

**Files:**
- Investigate: `build_project.py` (per-timeline build, `timeline`, `add_captions`), `plan_tools.py` (`_timeline`, `expand`: `vo_in_f`/`vo_out_f`, shared body clips), `capcut_project.py` (`compose`, `add_timeline`, `add_tracks`), past jobs' `<base>/.edit-mo-to/built/<timeline>.plan.json` against `segments` of the same timeline (several past multi-hook jobs).
- Modify: whichever source file holds the cause.
- Test: a regression test in `tests/test_build_project.py` or `tests/test_plan_tools_expand.py`.

**Interfaces:**
- Produces: no new interface; the fix keeps existing signatures.

- [ ] **Step 1: Reproduce.** Build (or expand, without CapCut) a 3-timeline plan whose hooks have different lengths and `vo_in_f`, a shared body, and B-roll overlays; compare each timeline's expected clip/overlay times with what is placed (`segments`, or the draft bodies sent to `post`). Also check past jobs' built plans vs live segments, discounting hand edits (`edit_diff.py`). Write down the cause, with evidence, in the commit message.
- [ ] **Step 2: Write the failing regression test** that pins the cause: for timeline 2 and 3, every B-roll clip's `at` equals its plan time (to the frame), and caption bodies use the same style keys as timeline 1.
- [ ] **Step 3: Run it** — Expected: FAIL for the reason found in Step 1.
- [ ] **Step 4: Fix at the source.**
- [ ] **Step 5: Run** `python3 -m pytest tests -q` — Expected: all PASS.
- [ ] **Step 6: Commit** `git commit -am "fix(build): later timelines drift — <cause>"`. If Step 1 finds no cause in the code (e.g. the drift came from per-timeline hand revisions), commit a note in the plan-level docs instead and say so in the task report; Task 5 still catches it.

### Task 5: Every-timeline check (`qa_check.py timelines`)

**Files:**
- Modify: `.claude/edit-mo-to/tools/capcut_project.py` (`segments`: add `text_style`), `.claude/edit-mo-to/tools/qa_check.py` (new `check_timelines`, CLI `timelines`)
- Test: `tests/test_capcut_project.py`, `tests/test_qa_check.py`

**Interfaces:**
- Consumes: `check_build(plan, project, timelines=None, ...)`, `segments(...)`.
- Produces:
  - `segments(...)` text rows gain `"text_style": {"font", "size", "color", "bold", "y"}` read from the text material's `content` JSON styles (first style run) and the segment's `clip.transform.y`; non-text rows get `None`.
  - `check_timelines(plan: dict, project: Path, segments_fn=cp.segments, **build_kw) -> dict` — runs `check_build` on **every** plan timeline (never a subset) and adds:
    - `broll_position` FAIL per B-roll clip/overlay not on its own timeline's plan time (±1 frame), naming the timeline;
    - `caption_style` FAIL when the `captions` track's `text_style` differs between any two timelines (evidence: the timeline names and the differing keys), or differs within one timeline;
    - `timeline_missing` FAIL for a plan timeline not in the project.
    Same row format and verdict as `check_build`.
  - CLI: `qa_check.py timelines <plan.json> "<project>" [--limits f] [--search dir ...] [--out f]`.

- [ ] **Step 1: Write the failing tests** (reuse `_plan`, `_seg`, `_dump`, `_run` patterns in `test_qa_check.py`):
  - `test_segments_text_style` (test_capcut_project): a text material with content `{"text": "hi", "styles": [{"font": {"path": ".../Poppins-Bold.ttf"}, "size": 12, "fill": {"content": {"solid": {"color": [1,1,1]}}}, "bold": true}]}` and transform y −0.62 → `text_style == {"font": "Poppins-Bold", "size": 12, "color": "#FFFFFF", "bold": True, "y": -0.62}`.
  - `test_all_timelines_checked`: plan with A and B; B's dump missing a clip → a FAIL row naming B even though no `timelines` filter was given.
  - `test_broll_shift_on_second_timeline_fails`: B's B-roll at plan time + 0.5 s → `broll_position` FAIL naming B; A clean.
  - `test_caption_style_mismatch_fails`: A captions size 12, B size 14 → one `caption_style` FAIL with evidence containing `"size"`; equal styles → no row.
  - `test_timeline_missing`: plan has C, project doesn't → `timeline_missing` FAIL.
- [ ] **Step 2: Run** `python3 -m pytest tests/test_qa_check.py tests/test_capcut_project.py -q` — Expected: new tests FAIL.
- [ ] **Step 3: Implement** the interfaces above.
- [ ] **Step 4: Run** the same command — Expected: PASS.
- [ ] **Step 5: Commit** `git commit -am "feat(edit-lahat): qa_check timelines — every timeline, B-roll positions, identical caption style"`

### Task 6: The `/edit-lahat` skill

**Files:**
- Create: `.claude/skills/edit-lahat/SKILL.md`
- Modify: `CLAUDE.md` (one bullet: `/edit-lahat` = autopilot edit-mo-to; session naming same as `/edit-mo-to`), `.claude/agents/qa.md` (a short "edit-lahat" section: run `qa_check.py timelines`, strict clip QC from dense sheets)
- Test: `.claude/edit-mo-to/tools/tests/test_edit_lahat_skill.py`

**Interfaces:**
- Consumes: everything above; edit-mo-to's `reference/steps.md` and agent contracts by pointer (do not restate them).

SKILL.md content (frontmatter `name: edit-lahat`; description: autopilot edit-mo-to — Claude decides everything and generates clips; use only when the user runs `/edit-lahat` or asks for edit-lahat). Body sections, in this order, each short and pointing at edit-mo-to's reference for detail:
1. **What it is** — spec intent in 2 lines; `/edit-mo-to` rules apply except where this file overrides them.
2. **The only stops** — the four stops from Global Constraints, verbatim; the start question's exact fields (folder, account/Chrome profile, site — Flow default, model — via `generators.py pick` as the suggestion, voice for VO-led styles); "the answer approves this video's clip, Suno and named-voice spending".
3. **Overrides of edit-mo-to** — no ⛔ gates except the four; Claude picks style, graphics, storyboard yes/no, captions (step 10 moves into the build), music; "approve before generating" is replaced by the start answer; review loop: one timeline in place with backup, diff hand edits first, change only what was flagged.
4. **Read the brief** — open every link (Notion sub-pages, Drive, checklists); every reference video in full (frames + transcript): pacing, cut rhythm, hook, graphics, captions, music; caption style from the brief → plan `captions_style`.
5. **Generate in batches** — Chrome (Claude in Chrome) on the named account; queue all prompts (x1, shortest length); start frames/keyframes on the same site's image model; as each finishes: download → `collect_download.py` with `--since` taken just before that download → `qc_clips.py run ... --strict` → Claude's frame look at the dense sheet → `takes.py record`. A fail with `takes.py status` `allowed: true` → rewrite the prompt (say what changed) and requeue; `allowed: false` → `takes.py best`, use it, it will be flagged. While clips render: edit plan, overlays, Suno music. Higgsfield: same loop on its site. Flow blocks a prompt → Got-flagged rewrite counts as a take.
6. **Strict QC checklist** — the spec's decision 3 list verbatim (natural only, no heavy blur, lips, right speaker, text strict, existing rules), plus `lip_sync.py` for talking clips.
7. **Build** — `editor` build; captions in the same run (`build_project.py captions`, `--from-clips` when there is no VO track); music −20 dB; CapCut-open handling (finish everything else, ask once).
8. **QA and hand-over** — `qa` on every timeline + `qa_check.py timelines` + Claude's frame pass over each timeline; fix before hand-over; hand-over table: timelines, length, flagged clips (`takes.py flagged`), unmet brief items, Claude's calls worth checking.
9. **Learning** — as edit-mo-to step 12; new rules that only apply to edit-lahat are prefixed "edit-lahat only:".

- [ ] **Step 1: Write the failing test** `test_edit_lahat_skill.py`: SKILL.md exists; frontmatter `name: edit-lahat`; contains each of `takes.py`, `--strict`, `qa_check.py timelines`, `--from-clips`, `captions_style`, `x1`; contains no `job.py gate` / `wait.py` (chat only); `CLAUDE.md` mentions `/edit-lahat`.
- [ ] **Step 2: Run** `python3 -m pytest tests/test_edit_lahat_skill.py -q` — Expected: FAIL.
- [ ] **Step 3: Write** SKILL.md, the CLAUDE.md bullet and the qa.md section as described.
- [ ] **Step 4: Run** `python3 -m pytest tests -q` — Expected: all PASS.
- [ ] **Step 5: Commit** `git add .claude/skills/edit-lahat CLAUDE.md .claude/agents/qa.md .claude/edit-mo-to/tools/tests/test_edit_lahat_skill.py && git commit -m "feat: /edit-lahat skill (autopilot edit-mo-to)"`

### Task 7: Practice run with the editor

Not code: a real end-to-end check on this Mac, with the editor watching.

- [ ] **Step 1:** In a new session, run `/edit-lahat` on a short practice brief the editor gives (≈10 s, 1–2 timelines, Google Flow, x1). Confirm only the allowed stops were asked.
- [ ] **Step 2:** Check: every clip has a `takes.json` entry; strict QC ran; captions present on every timeline with identical style; `qa_check.py timelines` PASS; CapCut opens the project.
- [ ] **Step 3:** Fix anything found (back through the owning task's test-first steps), then the editor approves. Merge only when the editor says.
