---
name: edit-lahat
description: Autopilot edit-mo-to - Claude makes every decision and generates the AI clips itself; the editor only reviews the finished CapCut timelines. Use only when the user runs /edit-lahat or asks for edit-lahat; never start it on your own.
---

# edit-lahat

**Claude Code only.** Not available in Antigravity (its plugin never includes it): an Antigravity agent that reads this file stops here and offers `/edit-mo-to` instead.

## What it is
`/edit-mo-to` on autopilot: brief → finished, captioned, music-mixed CapCut timeline(s), with Claude making every call and generating every AI clip, so the editor only reviews. The editor still exports.
Every `/edit-mo-to` rule, agent, tool and table applies (`.claude/skills/edit-mo-to/SKILL.md`, `reference/steps.md`), in **chat mode only**: skip every app instruction there. This file lists only what changes.

## The only stops
- Stops are exactly: start (account + model, + voice for VO-led styles), script (only when the brief has none), login wall, review. Nothing else asks the editor, except quitting CapCut when it is running at build time (asked once, after all other work).
- **Start question**, one message, only what the brief message didn't already answer:
  1. the video folder under `{root}/` (and the brief and reference videos, if they didn't come with the request);
  2. the account: the Chrome profile and the signed-in account to generate with (a client's notes or `my-preferences.md` may fix it);
  3. the site: Google Flow (default) or Higgsfield;
  4. the model: suggest `.claude/edit-mo-to/run tools/generators.py pick --site <site>` (exit 1 or 3: ask, no suggestion);
  5. VO-led styles (`broll`, `pixar`, `claymation`, VO-led `ugc`): which voice, unless the editor named one. Talking styles with no named voice use the clips' own audio. ElevenLabs on a job whose client notes don't allow it only when named here.
- Say in the same message: the answer approves this video's clip, Suno and named-voice spending.
- **Script stop:** only when the brief has no script: write it, run `qa` (gate `script`), fix your own FAILs, then ask once for approval.
- **Login wall:** a brief link you can't open (needs a login you can't get): ask the editor to paste or export it.
- **Review:** the hand-over (below), then the revision loop.

## Overrides of edit-mo-to
- **Drama and Pixar:** the director path stays whole (Pixar also keeps its look gate): `mode: direction` (you pick the genre from the brief and references and note it for the hand-over), then the directed storyboard (always, with `direction` on every beat) and its keyframes, each passing `director_check.py` and its self-critique before any clip is queued. The drama agent writes the script (never the main session); the script stop, only when the brief has none, shows the treatment summary with it. No other stop is added.
- **Realistic drama: the film method** (`director/looks/realistic.md`), on autopilot: the same gates as edit-mo-to's realistic drama (world lock, shot table, prop plan, `drama_lock.py`, prompt lint, `judge_brief.py` + a FRESH `qa` gate `judge`), all clean before any clip is queued. The generator comes from the start answer (Flow by default; Seedance through the Higgsfield loop below, with each speaker's 10–15 s voice sample as the audio reference, the scene anchor plus extensions, every video reference muted). Generate the **pilot** first (~15–30 s, the hook + first scene; on Flow one clip tests 2–3 in-clip hard cuts), build it and self-gate it with the `qa` build gate (film-level verdict first) before queueing the rest; if Flow did not hold the in-clip cuts, switch to one clip per board shot and say so in the hand-over. Every clip runs `take_check.py`; a FAIL take is retried (one change per retry, `takes.py` cap), never cut in.
- No ⛔ gates except the stops above. Where edit-mo-to asks, you decide and note the call for the hand-over: style, graphics (from `motion/CATALOGUE.md`, as a "Pick the graphics" table in chat, no wait), storyboard yes/no, B-roll source, captions, music.
- Captions move from step 10 into the build. The "no captions before step 10" rule doesn't apply here.
- "Approve before generating" is replaced by the start answer. Every other generation rule stays: x1 outputs, shortest length, reuse takes first, no slow-mo fixes, no repeated shots.
- Name the session as `/edit-mo-to` does (CLAUDE.md): `<Client> <Product> · <date>` after the brief, plus the angle once the script is set.
- Prompts follow edit-mo-to's placement rule: in chat code blocks when the editor's `my-preferences.md` says so (this editor's does), otherwise on the prompt sheet (`prompt_sheet.py`, published).
- **Review loop** (edit-mo-to step 9): one timeline, revised in place with a backup; never a new timeline per revision. Ask to quit CapCut once per round. The hand-edit diff (`edit_diff.py diff --last`) runs before any write. Change only what the editor flagged; your extras are suggestions. Regenerated clips follow the same QC and take limit.

## Read the brief
- Open every link: Notion sub-pages, Drive folders, checklists, example pages (steps.md, "Reading briefs"). One you can't open is the login-wall stop.
- Study every reference video in full: frames and transcript (`media_timing.py vo`). Note pacing, cut rhythm, hook, graphics, captions and music, and match them.
- Build the brief checklist as edit-mo-to step 2 does, with your answers to its brief questions as rows with source `assumed, <date>`. Write `limits.json` and the context pack.
- The brief's caption style (font, size, colour, position, case, animation) goes in the plan's `captions_style`, as close as CapCut text allows (`uppercase`, `highlight`, `max_chars` extras); none given: the simple text captions. Tell the style agent at the edit-plan dispatch.

## Generate in batches
- In the editor's visible Chrome (Claude in Chrome), in the account and profile from the start answer, on the chosen site and model. Mechanics as in edit-mo-to's "Generate for me" (Flow, x1, exact prompt text, start picture), but the start answer replaces its click-per-item rule: you queue the batch.
- Queue every prompt at once: x1, the shortest length that covers the span. Start frames and keyframes on the same site's image model, first.
- As each clip finishes, one at a time:
  1. `takes.py status "<folder>" <id>` gives the take count so far; this take is n = count + 1. Note the time, download it, then `.claude/edit-mo-to/run tools/collect_download.py "<folder>" "<clips folder>/<expected stem>_t<n>.<ext>" --since "<that time>"` (e.g. `V01_L02_t1.mp4`): a fresh `--since` per download, never an older one; collect each before the next download, so clips never mix up. Every take keeps its own file; never `--replace` a take.
  2. `.claude/edit-mo-to/run tools/qc_clips.py run "<clips folder>" "<expected.json>" --only "<that take file>" --batch <job> --strict` (the edit-mo-to step 7 `expected.json`). `--only` QCs exactly that file whatever its name and never renames or moves it. `<job>` is the product name, no spaces, the same for every clip, so all dense sheets land in `{tmp}/qc/<job>/`.
  3. Read its `<stem>_dense.jpg` (a frame every 0.5 s, in `{tmp}/qc/<job>/`) for **every** clip, not only FLAG ones: your frame-by-frame look is the primary check for blur, artefacts, hands, speaker and lips. The automatic `background blur` flag is only a coarse net.
  4. `.claude/edit-mo-to/run tools/takes.py record "<folder>" <id> "<take file>" --verdict pass|fail --reason "<what failed>"`.
- A fail: `takes.py status "<folder>" <id>`. `allowed: true` → rewrite the prompt (one line in chat on what changed; updated on the sheet) and requeue. `allowed: false` → `takes.py best "<folder>" <id>`: that take is the one used (it will be flagged).
- When a clip is settled (a pass, or the third fail and `takes.py best`), copy that take to `<clips folder>/<expected name>.mp4`: the plan uses this file.
- A regeneration requested in the review loop uses a new id `<id>-r<k>` (k = the revision round: `V01_L02-r1`), with its own 3-take cap and its takes named `<expected stem>-r<k>_t<n>`: the ledger refuses a record on an id that already passed.
- The site blocks a prompt and no clip comes out: that is not a take (record nothing); the Got flagged rewrite (edit-mo-to Hard rules) is the next take.
- While clips render: the music first (Suno in the browser; prompt as edit-mo-to step 11), saved in the video folder **before** the edit-plan dispatch; then the edit plan and the overlays. **Realistic drama: no Suno and plan2 `music: null`** unless the brief asks for music (the reference films carry no score).
- Higgsfield: the same loop on its site.

## Strict QC checklist
Every clip, frame by frame, plus tools:
- All natural: no warping, extra/missing body parts, things appearing from nowhere, morphing, impossible physics.
- No heavy background blur.
- Lips perfectly synced to the voice (`lip_sync.py` measurement + a frame look at the mouth).
- The right person speaks each line; listeners don't mouth.
- Text strict: any text in a clip is real and spelled exactly (client label rules apply, e.g. Uvola); if a shot can't get clean text, reframe so no text shows. Captions and graphics match the script/brief word for word (brand names, prices, offers).
- Existing rules still apply: no repeated shots, no slow-mo fixes, x1 outputs, shortest length, reuse takes first.

Talking clips: `.claude/edit-mo-to/run tools/lip_sync.py lag "<clip>"`, and mark them `"lips": true` in the plan so the build times them by their lips.

## Build
- The edit-plan dispatch says `edit-lahat: true` and overrides the contract's "music is the user's step-11 choice": set plan2 `music: {"file": "<Suno track path>", "volume": 0.1}` (about −20 dB under the voice) and `captions_style`.
- `plan_tools.py check`, then `editor` `action: build` with `edit-lahat: true`, as edit-mo-to step 7. The build adds the music from the plan.
- Captions: the editor's build action adds them to every timeline right after the build (editor.md, "edit-lahat"), with a VO track (`--script` and `--timings`) or with `--from-clips` (no `--timings`) when there is no VO track and the clips speak. There is no separate add-captions dispatch (a second run is refused). The editor also saves each timeline's `qa_check.py captions … --out "{tmp}/reports/<job>/qa_captions_<timeline>.json"`.
- CapCut open at build time: finish everything else first, then ask once to quit it.

## QA and hand-over
- `.claude/edit-mo-to/run tools/qa_check.py timelines "{tmp}/reports/<job>/plan.json" "{capcut_drafts}/<Product>" --limits "{tmp}/reports/<job>/limits.json" --search "<client folder>" --out "{tmp}/reports/<job>/qa_timelines.json"`: every timeline, B-roll positions, identical caption style.
- Then `qa` (gate `build`, one per timeline in one message, with `edit-lahat: true`, `qa_check` = that `qa_timelines.json` plus that timeline's `{tmp}/reports/<job>/qa_captions_<timeline>.json` from the editor, the dense-sheet folder `{tmp}/qc/<job>/` and the flagged clips).
- Your own frame pass over each timeline in full.
- Fix every FAIL before hand-over. Then one table in chat, a row per timeline: timeline, length (`seconds:frames`), flagged clips (`.claude/edit-mo-to/run tools/takes.py flagged "<folder>"`: id, file used, why), brief items not met, and the calls you made that the editor may want to check.

## Learning
As edit-mo-to step 12 (`reference/learning.md`). A new rule that only holds for autopilot starts with "edit-lahat only:".
