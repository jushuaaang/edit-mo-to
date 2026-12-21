# Director modules (drama and pixar agents)

The drama and pixar agents' creative brain: genre profiles, directing engines and a checker. The agent stays the same agent with the same modes, tools and approval gates; these modules make it plan like a commercial director (story, genre, performance, camera, continuity, sound, critique) before anything is generated.

## Files
| file | what it decides |
|---|---|
| `genres.json` | the 27 genre ids, their family, and the numbers `director_check.py` enforces (shot length, words per second, held pause, hook second, laughs, allowed camera moves) plus banned moves and vague phrases |
| `genres/drama.md`, `comedy.md`, `thriller.md`, `commercial.md` | a family base plus one `### <id>` profile per genre with 12 dimensions (Visual identity, Camera, Lighting, Grade, Performance, Behaviour, Dialogue, Structure, Editing, Sound, Emotion, Ending) and Rules |
| `engines/story.md` | premise, logline, conflict, stakes, turn, product role, time budget per length |
| `engines/brand.md` | the ad brief analysis (product, sourced features, audience, objective, USP, emotion, action, personality) and integration rules |
| `engines/dialogue.md` | screenwriting rules, what to avoid, when not to speak, the script format |
| `engines/performance.md` | the character bible and per-shot actor direction |
| `engines/cinematography.md` | shot vocabulary with reasons, camera moves, per-shot camera fields, coverage, light language |
| `engines/continuity.md` | the continuity bible and checks |
| `engines/sound-edit.md` | per-shot sound plan and genre editing rhythm |
| `engines/storyboard.md` | the storyboard beat's `direction` object and the timing check |
| `engines/critique.md` | the five-category self-critique and the revise loop |
| `looks/pixar.md` | the shared Pixar 3D look: the fixed style bible, realism words to avoid, converting realistic inputs, the keyframe look gate (pixar agent always; drama with `look: pixar`) |

`context_pack.py drama|pixar --genre <id> [--genre <ad_format id>]` (drama: `--look pixar` adds `looks/pixar.md`; the pixar style always gets it) puts the engines and the chosen profile(s) (family base + that `###` section only) into the job's pack. Without `--genre` the pack carries the engines and the genre index (one line per genre) so the agent can choose.

## The 13 director steps on the 12 edit-mo-to steps
| director step | where it happens |
|---|---|
| 1 brief analysis | step 2 (brief checklist) + `mode: direction` fills `brief` |
| 2 creative direction and genre | `mode: direction` (`genre`, `ad_format`, alternatives) |
| 3 story concept, 4 script, 5 characters, 6 directorial plan | `mode: direction` → `direction.json`; ⛔ step 3 script gate (treatment + script approval, `qa` gate `script`) |
| 7 storyboard | `mode: storyboard` (mandatory for drama) with `direction` per beat |
| 8 storyboard approval | ⛔ step 3 storyboard approval (unchanged gate) |
| 9 production prompts | step 6 `mode: prompts` |
| 10 video generation | the editor (or edit-lahat's batches), after approval |
| 11 editing and sound direction | step 7 `mode: edit-plan` (genre rhythm, SFX, laughs) + step 11 music brief |
| 12 quality assurance | critique in every mode + `director_check.py` + `qa` gates |
| 13 final review | step 8–9 build review |

**Realistic look, film method** (`looks/realistic.md` §3): the same steps with gates added before credits: world lock + beat map + shot table + prop plan (`director_check.py`), cast / voice / word locks (`drama_lock.py`), prompt lint + a fresh outside judge (`judge_brief.py`, `qa` gate `judge`), a pilot approved before the rest, and `take_check.py` on every clip.

## Decisions: decide, propose, or ask
- **Decide alone:** shot sizes, angles, blocking, lighting, performance, sound plan, coverage, pacing inside the genre's limits; fixing its own critique fails.
- **Propose for approval** (`decisions.alternatives`, max 3, each with why): genre or ad format when the brief does not name one; a story concept when the brief gives creative freedom; script changes when the client wrote the script; anything that changes the brief's identity (a new setting, a cast change).
- **Ask** (`decisions.questions`): missing product facts, claims, offers, CTA wording, talent or brand rules, and any brand-safety risk (tragedy, dark comedy, horror for a product). Never invent them.
- An editor's explicit instruction beats the module's default; a brief rule beats both until the editor answers (contract).

## Scoped exceptions to standing rules (only inside the named genre or shot)
| standing rule | exception | where |
|---|---|---|
| Pauses over 0.3 s cut to ~0.15 s (Drama pacing) | a held silence up to the genre's `pause_s`: at the emotional turn (drama, thriller), before a punchline or on a reaction held for a laugh (comedy) | genres.json `pause_s`, sound-edit.md |
| No over-the-shoulder shots (realistic) | a dirty single (a sliver of the other person's shoulder at the frame edge) is allowed; a full back in the foreground stays banned | cinematography.md |
| Camera lock: static, no camera move | each genre's `moves` (any shot) and `dialogue_moves` (while someone speaks), every move with a `move_intent`; a native `slow-push` only where the genre lists it; zoom, crash zoom, punch-in and crop stay banned everywhere | genres.json `moves`, `dialogue_moves`; cinematography.md |
| Hook in the first 2 s, never a slow open | the genre's `hook_s` (1.5–2.0 s; never past 2 s, editor's call Dec 2026); an establishing shot is fine only when the conflict or set-up is visible in it | genres.json `hook_s` |
| No music in clips; music at step 11 | laughs, stings and announcer are edit SFX or a step-11 premix, never in a generated clip; music stays a brief until step 11 | sound-edit.md |
| Both characters in every medium and wide shot (realistic) | every comedy-family genre: one-person medium singles built from the approved master frame, ideally dirty singles (editor, Dec 2026, after the sitcom run); other genres keep both characters in medium and wide shots | comedy.md family base |
| Script is law | unchanged: dialogue engine changes are suggestions when the client wrote the script | dialogue.md |
| Safe wording (no blood, weapons, violence) | unchanged: thriller and horror profiles are brand-safe by design | thriller.md |
| Both characters in every medium and wide shot; no over-the-shoulder (realistic) | realistic drama follows the reference films: dirty singles / over-the-shoulder are the default dialogue coverage, wides 5–15 % with a purpose | `looks/realistic.md`, preferences.md Realistic look (editor 2026-12-22) |
| Every shot holds at least 3 s (my-preferences) | realistic drama: shots ~1.5–2 s median, talking up to `looks.realistic.talk_wps` inside a shot | genres.json `looks.realistic` (a floor only relaxes genre limits) |
| Music at step 11 / edit-lahat Suno bed | realistic drama: no score unless the brief asks | `looks/realistic.md`, edit-lahat |
| Flow prompts stay short | unchanged: the rich direction lives in `direction.json` and the board; prompts carry only the visible, physical parts | performance.md |

## Checker
`.claude/edit-mo-to/run tools/director_check.py direction <direction.json>` and `… storyboard <storyboard.json> [--direction <direction.json>]` print `{"ok", "errors", "warnings", "stats"}` like `plan_tools.py check`. `… prompts <prompts2.json> --storyboard <storyboard.json>` checks the clip prompts against the board, and `… all <video_folder>` runs every check whose files exist (the pre-generation gate). `… genres` lists the ids and checks every profile is complete. Enforced as errors: `wps` per shot and for the script, a shot's `hold_s` ≤ `pause_s`, banned and unknown camera moves, total length, sides, script coverage, required fields, critique. Warnings only: `shot_s`, `hook_s` (a silent opener longer than it), moves outside the genre's list, laughs outside laugh genres, vague phrases, repeated setups.

Worked examples: `tools/examples/drama_director/direction.json`, `storyboard.json` and `prompts2.json` (a fictional brand in the sitcom-90s profile with a comedy-ad ending; `director_check.py all tools/examples/drama_director` passes).

What the checks cannot see: they read the plan, not the footage. Lip-sync, faces, artefacts, softness of a slow-push, and whether a moving dialogue shot holds the voice are judged on real clips (Clip QC, the build gate). The genre light words, reaction ratio and chained-action heuristics are keyword rules: a warning or error there is a prompt to look, and the agent explains a false one in the hand-back.

## Pixar agent
The pixar agent uses the same modules, modes (`direction`, `storyboard`, `prompts`, `edit-plan`) and checks, with `look: pixar` and the Pixar look module. Animation is not live action: the genre profile gives story, emotion, rhythm and sound; for camera and light the Pixar look wins (stylised, high-key family-film light unless the story needs night or tension). A voice-over narrator is the speaker `VO` in the script and the board (no character sheet, never on screen, laid in the edit); on-screen talking characters speak their own lines like drama's talking clips.
