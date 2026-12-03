# edit-lahat (autopilot) — design

Date: 2026-12-03 · Status: draft for the editor's approval

## Intent and the why

The editor wants a variant of `/edit-mo-to` where **Claude makes every decision and does every step**, including generating the AI clips, and the editor only reviews the finished CapCut timeline and asks for revisions. The reason is speed: in today's workflow the editor waits at about 15 ⛔ gates and does the generation by hand. Autopilot replaces those waits with Claude's own judgement plus strict self-QC.

It still builds in CapCut, and the editor still does the export.

## Goals

- One command (`/edit-lahat`) with a brief → a finished, captioned, music-mixed CapCut timeline (or several timelines, one per hook), ready for review.
- Claude generates the AI clips itself (Google Flow or Higgsfield, through the editor's Chrome) and checks every clip strictly before it goes on the timeline.
- Faster than `/edit-mo-to` overall, mainly by queueing generation in batches and doing other work while clips render.

## Non-goals

- Replacing `/edit-mo-to`. It stays as it is; autopilot is a separate skill.
- Exporting. The editor exports.
- New style agents or a new editing engine. Autopilot reuses what exists.

## Anti-goals (a failure even if it "works")

- A clip with AI artefacts reaches the timeline unflagged: warping, extra or missing limbs/fingers, objects appearing from nowhere, morphing faces or products, unnatural physics.
- Heavy fake background blur.
- Lips out of sync with the voice, or the wrong person speaking a line (someone mouthing when they should only listen).
- Misspelled or garbled text anywhere: inside clips (labels, signs, screens, packaging), in captions, in graphics.
- Credits burned with no cap.
- Ignoring the brief: a link not opened, a reference video not studied, a caption-style instruction not followed.

## The editor's decisions

1. **Stops.** Exactly these:
   - **Start:** Claude asks which **account** and which **AI model** to generate with (site, Chrome profile/account, model), and, for VO-led styles (broll, pixar, claymation, VO-led ugc), **which voice** if the editor hasn't named one. This answer is the approval to spend credits for this video: clip generation, Suno music, and the named voice. It replaces the per-clip "approve before generating" rule for edit-lahat only.
   - **Site:** Google Flow by default; Higgsfield when the editor says they're using Higgsfield. Both are in v1. Start frames / keyframe pictures are made on the same site (Flow's image model, or Higgsfield's) — Claude's call.
   - **Script:** only when the brief has **no script**. Claude writes it and stops once for approval. With a script in the brief, there is no stop.
   - **Login wall:** a brief link Claude cannot open (needs a login it can't get) is the one other allowed stop.
   - **Review:** the finished timeline. Then the revision loop (below).
2. **Bad clips: retry up to 2 times, then flag.** Claude QCs every clip. A failed clip gets a rewritten prompt and is regenerated, up to 2 retries (3 takes max). If still failing, Claude builds with the best take and lists it in the review notes for the editor.
3. **Strict QC** (every clip, frame by frame, plus tools):
   - All natural: no warping, extra/missing body parts, things appearing from nowhere, morphing, impossible physics.
   - No heavy background blur.
   - Lips perfectly synced to the voice (`lip_sync.py` measurement + a frame look at the mouth).
   - The right person speaks each line; listeners don't mouth.
   - Text strict: any text in a clip is real and spelled exactly (client label rules apply, e.g. Uvola); if a shot can't get clean text, reframe so no text shows. Captions and graphics match the script/brief word for word (brand names, prices, offers).
   - Existing rules still apply: no repeated shots, no slow-mo fixes, x1 outputs, shortest length, reuse takes first.
4. **Brief.** Claude opens every link in the brief (Notion sub-pages, checklists, Drive, examples) and studies **every reference video in full** (pacing, cut rhythm, hook, graphics, captions, music) and matches it.
5. **Voice.** If the editor names a voice/VO source, use it. If not: talking styles (drama, UGC lip sync) use **the clips' own audio** (the site speaks the lines; matches the "use the clip's audio" rule); VO-led styles ask for the voice in the start question (decision 1). ElevenLabs on a non-Uvola job only when the editor names it there.
6. **Captions.** Claude adds them at the build (autopilot lifts the "no captions before step 10" rule). If the brief describes a caption style, **copy it** (font, size, colour, position, case, animation as close as CapCut text allows); otherwise the simple text captions. Timing must be exact: word-accurate from the audio actually on the timeline.
7. **Approach chosen: reuse + batch generation** (below).
8. **Every timeline checked, not just the first.** The editor has seen later timelines (other hooks) come out wrong: B-roll in the wrong positions and captions styled differently. QA and Claude's frame pass cover **each timeline in full**: every B-roll sits on its planned line/time in that timeline, and caption style (font, size, colour, position, animation) is **identical across all timelines** of the video. A timeline that differs is fixed before hand-over.

## Approaches considered

| Approach | Trade-off | Verdict |
|---|---|---|
| 1. New skill, reuse everything, generate one clip at a time | Least work, but 20+ clips one by one is slow | Rejected: misses the speed goal |
| **2. New skill, reuse everything, batch generation** | Real speed gain where the time goes; needs a solid collect-and-match step | **Picked by the editor** |
| 3. Rebuild around one "director" agent | Leanest on paper; throws away the style agents and learned rules; quality risk | Rejected |

## How it works (the flow)

1. **Start stop.** Brief + folder + account + model (+ VO choice if the editor has one). Name the session per CLAUDE.md.
2. **Read everything.** All brief links, all reference videos (frames + transcript), client notes, `preferences.md`, `my-preferences.md`. Claude writes the checklist and picks the style itself (no gate).
3. **Script.** From the brief, or written by Claude → ⛔ approval only if Claude wrote it. QA (`qa`, gate `script`) runs either way; Claude fixes its own FAILs.
4. **Plan the shots.** Style agent writes the prompts (and storyboard keyframes when the style needs start frames). Claude picks graphics from the motion catalogue itself. Prompt sheet still published for the record.
5. **Generate in batches.** Claude queues all prompts on the chosen site at once (x1 outputs), then collects downloads as they finish, matched to prompt ids (`collect_download.py`). While clips render: QC finished ones, write the edit plan, render overlays, prepare music.
6. **QC every clip** (decision 3). Fails go back into the queue with a rewritten prompt; max 2 retries, then flag.
7. **Build.** `editor` builds the CapCut project from the plan (`build_project.py`), lips timed with `lip_sync.py`, captions added (decision 6), music mixed (about −20 dB under voice).
8. **QA the build.** `qa` (gate `build`) on **every timeline** + Claude's own frame pass over each one in full, plus a cross-timeline check (B-roll positions per timeline match its plan; caption style identical across timelines). Claude fixes what it can before handing over.
9. **Hand over.** Tell the editor the timeline(s) are ready, with a short table: anything flagged (clips that failed 3 takes, brief items not met), and the calls Claude made that the editor may want to check.
10. **Revision loop.** Editor's changes → Claude applies them in place on the one timeline (backup first), diffing the live timeline before patching so the editor's hand edits survive. Only fix what was flagged. Regenerations in revisions follow the same QC and retry cap.
11. **Learning** at the end, as in `/edit-mo-to`.

## Constraints

- CapCut must be fully quit before Claude writes to a project (existing rule). If CapCut is running at build time, Claude finishes all other work first, then asks once and builds when it's quit (Claude's call).
- Chat only in v1; the GUI app is not used (Claude's call).
- Credit cap = 3 takes per clip (decision 2); no separate per-video budget.
- Generation runs in the editor's own visible Chrome (Claude in Chrome), in the account/profile the editor named. Client-specific Chrome profiles are in the local client notes.
- ElevenLabs key: only for Uvola jobs unless the editor says otherwise.
- Mac first (this machine); Windows later.
- Personal files are never committed (`my-preferences.md`, `clients/`, etc.).

## Left to the builder

- Exactly how Flow/Higgsfield batch queueing is driven in the browser (how many in flight, how downloads are matched) — must never mix up clips and never exceed x1.
- How the existing `qc_clips.py` is extended for the new checks (artefacts, blur, speaker) versus judged from frame sheets.
- How caption styling from a brief maps onto CapCut text options (`captions.py` + `capcut_project.py`).
- Which `/edit-mo-to` reference sections the new skill reuses by pointer versus restates.
- Music: Suno through the browser (approved by the start answer); prompt and mix as in `/edit-mo-to` step 11.
- Why later timelines drifted in past jobs (B-roll positions, caption style): find the cause in `build_project.py` / `captions.py` / plan expansion and fix it at the source, not only catch it in QA.
