# Realistic drama: the film method, right before credits (design, 2026-12-22)

Source material: a team lead's skill pack for long realistic AI drama ads (`lo-ai-movie`, `lo-film-board`, `ve-final-ai`,
v2026-12-09) and six approved reference films that set the quality floor. Full study (local only, not for commit):
`docs/james-movie-sop-study.md`. Pack copy (scratchpad, may be wiped): `/private/tmp/claude-501/s/700093636378/scratchpad/drive_dl/pack/LO Skills Pack/`
(copy the parts the builder needs into the repo as references; never run its `install.py`, it rewrites `~/.claude/CLAUDE.md`).

## Intent and the why

The editor wants edit-mo-to to make realistic AI drama ads at least as good as the six reference films, **right the
first time**. Problems must be prevented before credits are spent; finding an ugly video at export means the credits
are already gone (editor, 2026-12-22: no export gate). The pack is built the same way: almost all of its quality comes
from planning steps that cost nothing (script, world, shot table, prop plan, board, locks, prompt checks, a fresh judge)
plus a short pilot.

## Decisions made with the editor

1. **Generator: both.** The editor picks Flow (Omni / Veo) or Seedance 2.5 (Higgsfield) at the start of each realistic
   drama job. Everything generator-independent applies to both; Seedance jobs also get the pack's Seedance-only methods
   (voice sample as audio reference, one anchor take per scene + extensions).
2. **Approach B: fold the pack into the existing drama path** (drama agent, director modules, `director_check.py`,
   `plan_tools.py`, QA agent, `/edit-mo-to` and `/edit-lahat` gates). Not a second system, not a second agent.
3. **For realistic drama, drop the conflicting editor rules** and follow the films:
   - drop "every shot holds at least 3 s" (`my-preferences.md`, Drama, HeadlightGlasses 2026-12-16);
   - drop "No over-the-shoulder shots" and "Both characters in every medium and wide shot" for realistic drama
     (`preferences.md` Drama, realistic look): dirty singles / over-the-shoulder are the main dialogue coverage;
   - drop the Suno music default for realistic drama in `/edit-lahat`: no score unless the brief asks.
   Pixar, cartoon and UGC keep their current rules. The no-zoom / no-crop / no-punch-in and no-slow-mo rules stay
   everywhere (the films don't use them either).

## Approaches considered

| Approach | Trade-off | |
|---|---|---|
| A. Install the pack next to edit-mo-to, adapted | fastest start; two drama systems with clashing rules; its tools assume a Seedance + ffmpeg-EDL pipeline, not CapCut | rejected |
| **B. Fold it into the drama path** | one system and one rulebook; every gate, QA and edit-lahat get it; more rewriting up front | **picked** |
| C. A new "realistic drama" agent beside drama | clean separation; duplicates genres, director steps, edit plan; two agents drift | rejected |

## Goals

- A realistic drama job cannot reach generation until every pre-credit stage below passes (checked by tools where it
  can be, by the QA agent / a fresh judge where it can't).
- The plan, prompts and edit match the reference floor (numbers in "Defaults" below).
- Works on both generators; Flow prompts stay short enough not to be policy-blocked.
- `/edit-lahat` runs the same chain on autopilot.
- Every new rule carries its source (pack reference or reference film) so later sessions can trace it.

## Non-goals

- No export / final-MP4 gate (editor's call). Per-clip checks exist only to choose or reject a take right after it renders.
- No change to the pixar, cartoon, UGC, B-roll, claymation or product-ad paths (they may reuse pieces later).
- No Frame.io / ClickUp / review-room artifact, no local upscaler, no multi-opening (_A/_B/_C) machinery.
- No automation of the Higgsfield site in this project (the editor generates there, or a later project adds a driver).

## Anti-goals (a failure even if it "works")

- Any step that spends credits before the board and prompts are approved.
- Flow prompts that grow into the pack's 1,000-word lock blocks (Flow policy-blocks long lock blocks: `my-preferences.md`).
  The rich direction lives in the board JSON; the prompt carries a compact, verbatim slice of it.
- Rules copied in that the reference films break (never a wide, ~2.0 words/s, one person per action frame, dark film
  look, never a first frame on Flow): those are the pack team's house calls, not the floor.
- Breaking existing jobs: a job with no new fields keeps working as before (same back-compat rule as the director modules).

## Constraints

- Editor rules: clips x1 (never x2), shortest length, reuse takes first, approve before generating, no repeated shots,
  count hands, only fix what was flagged, one timeline revised in place, no dissolves to smooth cuts, no zoom crops,
  no slow-mo fixes. The pack's "two takes per request" becomes "one take, retried up to the existing `takes.py` cap".
- Flow: 4-8 s clips, max 7 attachments, start frames allowed (and used for continuity), no audio references
  (`drama.md`, unverified). Pictures in Flow image mode cost 0 credits.
- Seedance 2.5 on Higgsfield: audio + image + video references, video extension, ~2.25 cr/s at 480p draft.
- Installed in the tools venv: faster-whisper, torch, mediapipe, opencv. **Not installed:** speechbrain (voice
  similarity), demucs (music strip). Adding them goes through `requirements.txt` + `update.py` like other deps.
- Back-compat: `director_check.py` and `plan_tools.py` must keep passing on existing worked examples and old jobs.

## The design

### 1. The pre-credit chain (realistic drama), each stage blocks the next

| # | Stage | Lives in | Checked by |
|---|---|---|---|
| 1 | **Script lock**: story paragraph, beat list ("what breaks if this row goes"), hook join, supplement-drama template when it fits (section 4), runtime from measured speech rate; lines the model will "correct" (odd grammar, clipped subject, stock phrase, a shout) flagged to the editor as questions | `direction.json` (`story`, `script`, new `script_risks[]`) | `director_check direction` + QA script gate |
| 2 | **World lock**: per set, all four walls, cameras registered per DIRECTION, for each camera what is BEHIND the subject and what is NOT there, one FLOOR phrase, one LIGHT record in physical words; exteriors get a world map line | `direction.json` `sets[]` (new fields) | `director_check direction`: missing wall/floor/light/camera fields = error |
| 3 | **Beat map + shot table**: per scene feel start->end, the one turn, size ladder, 180 line as screen sides, reactions, holds; per shot camera id, side, eyeline side, others' idle business, START (= previous END), LAST FRAME visible from that camera; every action chain link is a row with its sound | `storyboard.json` (new top-level `scenes{}`; new per-beat fields inside `direction`) | `director_check storyboard`: START != previous END, missing LAST FRAME, reveal line without a listener reaction, tightest size before the turn |
| 4 | **Prop plan**: every handled prop's place per shot; a move needs an action naming the prop | existing `props` + `prop_action`, made strict | `director_check storyboard`: TELEPORT = error (today: "props that jump place") |
| 5 | **Board**: a keyframe per shot, 12 hardest first, checked against the board checklist (same room from every camera, everyone accounted for, sides, wardrobe, hands, no stray lettering); approved by the editor | existing storyboard + keyframes (Flow image mode, 0 cr) | QA storyboard gate + editor approval |
| 6 | **Cast, voice and word lock** (before any scene clip): face + per-story-state wardrobe sheets (every state an edit of the base sheet); voice per speaker (Flow: written anchor + a short approved "voice clip" per character used as the reference for take checks; Seedance: a 10-15 s sample used as an audio reference); `words.json` with every hard word tested in its speaker's voice (3-4 respellings, chosen by unprompted Whisper) | new `cast/` folder in the video folder: `voices.json`, `words.json` | new `drama_lock.py check` |
| 7 | **Prompt lint + fresh judge**: every prompt checked against the pack's prompt rules (compact form for Flow); then a FRESH agent (never a fork) reads only the brief, direction, board, props and prompts and returns MUST / SHOULD; nothing is generated with an open MUST or a GO older than `prompts2.json` | `prompts2.json`; verdict in `storyboard/judge.json` | `director_check prompts` (lint) + judge verdict check |
| 8 | **Pilot**: the first ~30 s (hook + first scene) generated, built and approved before the rest | edit-mo-to / edit-lahat flow | editor approval (edit-mo-to); QA build gate (edit-lahat) |
| 9 | **Take choice** (per clip, right after it renders): words heard (two Whisper models, unprompted, hard words per `words.json`), voice matches the speaker's reference, lips (existing `lip_sync.py lag`), hands, props, framing, sides; a failing take is never cut in | extends `qc_clips.py` / Clip QC | new checks in `qc_clips.py` (or a sibling) |

### 2. Prompt rules ported (generator-independent unless marked)

Compact verbatim slices from the board: INTENT (one line), REFS each with its one job and what it never carries, SET with
the FLOOR phrase, LIGHT verbatim, GEOGRAPHY + PERSISTS ("exactly TWO people; nobody else appears"), BACKGROUND per
person (a soft background says EMPTY; never "line" / "queue"), PROPS with counts and current state, PHYSICS for any
fall or impact (the object first, then the people), CAMERA (size as a share of the frame; camera side = eyeline side),
dialogue only in braces/quotes with nothing beside it, VOICES, SOUND (2-3 real sounds, "no music"), MUST NOT short.
Write/never-write table (no "cinematic/85mm/rim light", positive features never negated, owned body parts, "taps her
fingertips one by one", emotion as visible muscles/actions, "forceful, never shouting", "quietly in his own full voice,
never a whisper"). Traps: two speakers' face refs in the same order as their voice refs (Seedance), max 2 speakers per
clip, a minor role or a short shouted line gets its own one-speaker clip, a line over an insert is voiced from an
on-camera single of the speaker, ellipsis before an article/pronoun the model swaps (test it). Every rule that came only
from Seedance tests is marked "to A/B on Flow" in the reference until tested.

### 3. Film craft ported into the director engines

- `engines/cinematography.md`: the shot menu (story need -> shot), dirty singles as default dialogue coverage, size
  ladder to the turn, matched shot/reverse, 30-degree rule, inserts on every concrete noun cut on the word, POV in three
  parts, one push-in per scene on the turn, wides 5-15% and purposeful (scene entry, geography, loneliness).
- `engines/continuity.md`: room bible four walls, cameras per direction with BEHIND / NOT lines, FLOOR + LIGHT verbatim,
  START = previous END, every action to its end, action chains (cause -> motion -> landing -> notice -> attempt -> help
  -> completion -> reaction) with sounds, a payoff re-shoots its setup frame.
- `engines/story.md` + a new commercial `ad_format` profile for **supplement transformation drama** (section 4).
- `engines/sound-edit.md`: no score for realistic drama unless asked; native room/site sound + spot effects on every
  action link; real silences only on emotional beats; room tone under every cut, never digital silence; -14 LUFS,
  true peak <= -1 dBTP.
- `engines/critique.md`: add the film-level verdict first ("one film, one set, one face per character").

### 4. The supplement transformation template (from the six films)

Hook = a conflict line nobody would normally say, inside 0-3 s, no logo, no product -> stakes + a deadline repeated by
others -> failed "right" fixes (time cards) -> a mentor who was once worse explains a hidden mechanism -> product at
~20-45 % as a hand-held item / pour / next to the rival product, price per day -> sceptic's objection answered by a bet
or guarantee -> time-card montage where OTHER people notice -> public payoff mirroring the hook (same framing, inverted
line said by the original witness) -> offer -> end card. Used as the default story when a brief has no script; a
client script stays word for word.

### 5. Defaults for realistic drama (the floor)

Shot median ~1.5-2.0 s (genre `shot_s` ranges re-tuned); speech ~2.3-2.8 words/s over the film and up to ~4 words/s while
someone talks (the per-shot `wps` check must allow dialogue rate, not film rate); first line inside 3 s; reaction takes
~1.5 s; no pause between lines unless the beat map names a hold; inserts carry ~10-15 % of shots; captions white bold
sentence case, 2-5 words, one line, ~73 % down, every spoken word (unless the editor's caption rules for a client say
otherwise); master -14 LUFS / <= -1 dBTP; no score unless asked.

### 6. Seedance path (only when the editor picks it)

`generators.json` rows exist. Add: a Seedance prompt template (REFS with @Image/@Audio/@Video jobs, VOICES, SOUND,
COVERAGE beats with LOCK + LAST FRAME), the voice sample bank, one anchor take per scene + extensions from the anchor at
most 2 deep, every video reference muted and trimmed, head trim of 4-7 frames on every extension, the room view library
(a room's first scene films every wall later scenes need). Generation itself is done by the editor on Higgsfield.

### 7. Rule changes to apply

- `my-preferences.md`: remove the 3 s hold rule (Drama); keep a dated note why.
- `preferences.md` Drama: realistic look rules replaced per section 5; "No over-the-shoulder" and "Both characters in
  every medium and wide shot" removed for realistic; the director README's scoped-exceptions table updated to match.
- `/edit-lahat`: realistic drama gets `music: null` unless the brief asks; it runs stages 1-9 itself and self-gates the
  pilot with the QA build gate before continuing.
- `drama.md`: realistic look section rewritten around stages 1-9; Flow voices stay "in words" plus the voice reference
  check; Seedance voices use the sample bank.

## What is left to the builder

- Exact JSON field names and where the new checks sit inside `director_check.py` vs a new tool (keep `director_check all`
  as the single pre-generation gate).
- Whether the fresh judge is a new QA gate (`qa` with gate `judge`) or a separate agent file; it must be a fresh
  dispatch, never a fork, and its brief must contain only files, not our reasoning.
- How take-choice checks are split between `qc_clips.py` and a new tool; speechbrain vs another voice embedding.
- Porting order (suggested: defaults + rule changes -> prompt lint -> world/shot table/prop checks -> judge -> locks ->
  take checks -> Seedance template), each step keeping the worked examples passing.
- A worked example: a realistic supplement-drama `direction.json` / `storyboard.json` / `prompts2.json` that passes
  `director_check all`.

## Calls made after the builder check (mine, for the editor to check)

- **Scope of "realistic drama"** = every drama job with `look: realistic`, any genre (the editor's words). The floor
  numbers become look-scoped overrides (genres.json rows stay shared with pixar/cartoon). The 3 s hold rule in
  `my-preferences.md` is scoped to "except realistic drama", not deleted. The sitcom worked example keeps passing.
- **Stage 6 spend on Flow = 0 extra credits.** Sheets are Flow images (free). Each character's voice reference is their
  first approved clip in the pilot; hard words are written with the pack's respelling rules and checked on the pilot's
  takes (a failing word gets 3-4 respellings in that clip's retry only). Seedance jobs build the 10-15 s voice bank
  as a separate, cost-stated approval before stage 7.
- **`/edit-lahat` + Seedance:** offered; Claude extends the existing Higgsfield loop in edit-lahat (references,
  extension from the anchor, muted video refs). The non-goal is narrowed to "no new site driver outside that loop".
- **Committed references are rewritten in our own words**, scrubbed of the other team's names, clients, job codes and
  costs; sources tagged "LO pack v2026-12-09 <file>" or "reference film N". The study doc stays local.
- **Rules proven only on Seedance are lint WARNINGS on Flow** (and notes in drama.md) until an A/B on Flow proves them;
  generator-independent rules (dialogue only in braces, no negated features, owned body parts, prop states verbatim,
  camera side = eyeline side, max 2 speakers, voice per speaker) are ERRORS.
- **Hook:** `hook_s` stays 2 s (editor's Dec 2026 call; the floor's median first line is ~1 s). The one-shot-hook
  punch-in rule (`my-preferences.md`, HeadlightGlasses 11-17) is scoped out of realistic drama (no-zoom wins).

## Editor answers (2026-12-22)

- **Shot unit on Flow: test in the pilot.** Each Flow clip is prompted with 2-3 hard cuts inside it (board seconds are
  CUT seconds, the clip is trimmed in the edit), like the pack's Seedance method. If Flow can't hold in-clip cuts, fall
  back to one 4 s clip per board shot, trimmed. The storyboard -> prompt mapping therefore allows `beats[]` per prompt,
  and START / LAST FRAME are checked per beat inside the clip.
- **Generation account: Joshua's own Flow** (the Joshua Calonge Google account with the Pro plan; in past jobs Chrome
  /u/1 or the in-app browser pane signed in as Joshua). Confirm the profile in the browser before the first clip.
- Design approved ("go").
