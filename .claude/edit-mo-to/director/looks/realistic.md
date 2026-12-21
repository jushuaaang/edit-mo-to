# The realistic film method (drama `look: realistic`)

The bar: **it must look like one film shot on one set by one crew, with one face per character.** Judge the whole film
first (one place, one cast, one crew?), nitpick second. The floor is six approved realistic AI drama ads (the
"reference films", studied 2026-12-22); the method comes from a pod's AI-movie skill pack (LO pack v2026-12-09),
rewritten for Flow and CapCut. Sources are tagged `(LO <file>)` or `(ref films)`. Rules marked **[Seedance-proven]**
were tested on Seedance only: on Flow they are lint warnings until an A/B on Flow proves them.

New realistic jobs set `"method": "film"` in `direction.json`; `director_check.py` then enforces the film checks as
errors (without it, as warnings).

## 1. What the reference films do (the floor)

- **Hook:** a conflict line nobody would normally say, spoken inside 0–2 s, on a face; no logo, no product, no setup
  inserts before the first line. (ref films; LO storyboard-checks)
- **Pace:** shot median ~1.5–2.0 s; ~2.3–2.8 words/s over the film, up to ~4 words/s while someone talks; no pause
  between lines unless the beat map names a hold; real silences of 4–12 s only on emotional beats or a product demo;
  reaction takes ~1.5 s. (ref films; LO lucas-standard)
- **Coverage:** ~45 % close-up / MCU, 25–45 % medium, 5–15 % wides with a purpose (a scene entry, geography,
  loneliness, a walk-away), 10–15 % inserts. Most dialogue singles are **dirty** (a soft foreground shoulder); a clean
  single for the decisive line. (ref films)
- **Look:** photoreal daylight (golden hour / blue hour) or warm practical light at night, shallow focus, natural
  skin, 1–3 hero locations per film. (ref films)
- **Sound:** no score; dialogue, the room's own sound and an effect on every action (can crack, door, pour); room tone
  under every cut; master −14 LUFS, true peak ≤ −1 dBTP. (ref films; LO sound)
- **Captions:** white bold rounded sans, sentence case, soft shadow, one line, 2–5 words, ~73 % down, every spoken
  word; time cards in their own style. The editor's caption rules win when set for a client. (ref films)
- **Their flaws we must not copy:** the hero's face drifting between scenes, the "after" body as a different actor, the
  mentor looking like the hero, a repeated shot or line, time cards over faces, captions over the product.

## 2. Supplement transformation story (`ad_format: supplement-transformation`)

Hook (conflict line in 0–2 s) → stakes + a deadline, repeated by other people → failed "right" fixes under time cards →
a mentor who was once worse explains a hidden mechanism → product at ~20–45 % as a hand-held item, a pour, next to the
rival product, price per day → a sceptic's objection answered by a bet or guarantee → time-card montage where OTHER
people notice → a public payoff that mirrors the hook (same framing, an inverted line said by the original witness) →
offer → end card. A client script stays word for word; this shape is for briefs with no script. (ref films)

## 3. The pre-credit chain (every stage blocks the next)

| # | Stage | Gate |
|---|---|---|
| 1 | **Script lock:** story paragraph, beat list (what breaks if a row goes), hook join; lines the generator will "correct" listed in `script_risks` and asked to the editor now (odd grammar, a clipped subject, a stock phrase like "a lot of" / "get it", a shout, a hard word) | `director_check direction` + QA script gate |
| 2 | **World lock:** per set the four walls, one FLOOR phrase, one LIGHT record in physical words, registered cameras by the way they face, each with what is BEHIND the subject and what is NOT there; exteriors a world-map line | `director_check direction` |
| 3 | **Beat map + shot table:** per scene the feeling start → end, the one turn, the size ladder, the 180 line as screen sides, holds; per shot camera id, eyeline side, others' idle business, START (= the previous shot's LAST FRAME, word for word), LAST FRAME seen from that camera; every link of an action chain is a shot with its sound | `director_check storyboard` |
| 4 | **Prop plan:** every handled prop's place per shot; a move needs a `prop_action` naming the prop (no teleports) | `director_check storyboard` |
| 5 | **Board:** a keyframe per shot (Flow images are free), the 12 hardest frames first, checked: same room from every camera, everyone accounted for, sides, wardrobe, hands, no stray lettering | QA storyboard gate + ⛔ editor |
| 6 | **Cast, voice and word lock:** face + a wardrobe sheet per story state (every state edited from the base sheet); `cast/voices.json` per speaker; `cast/words.json` for every hard word | `drama_lock.py check` |
| 7 | **Prompt lint + fresh judge:** prompts checked, then a FRESH agent (never a fork) reads only the files and returns MUST / SHOULD; no clip with an open MUST or a GO older than `prompts2.json` | `director_check prompts` + `storyboard/judge.json` |
| 8 | **Pilot:** ~15–30 s (hook + first scene) generated, built, approved before the rest | ⛔ editor (edit-lahat: QA build gate) |
| 9 | **Take choice:** right after each clip renders, `take_check.py`: words (two Whisper models, unprompted, hard words), voice vs the speaker's reference, lips; FAIL is never cut in | Clip QC |

## 4. Writing the board (film craft)

- **Beat map** per scene: one turn; shot size climbs to it (setup MCU → conflict CU → the turn the tightest, once);
  every reveal line gets the listener's silent reaction with the line over it (L-cut); holds only where named;
  camera locked with a faint drift, at most one slow push-in, on the turn. (LO film-craft §1-2)
- **Matched pairs:** a shot/reverse pair matches in size, height and light. Eyeline just off-lens on the speaker's
  side; never into the lens. (LO film-craft §2)
- **Every action to its end:** start → action → end, one at a time; the next shot opens on the end state (lying →
  getting UP, never already standing); every line rides on a physical carrier action (getting up, turning, pulling a
  coat closed), never "stands and says". (LO film-craft §2b)
- **Action chains:** cause → motion → landing → notice → attempt → help → completion → reaction, each link on screen
  and heard; the cause and the start of a fall in ONE shot; write a prop by where it came from and where it goes.
  (LO film-craft §2b)
- **Cut to what the word names:** an insert on every concrete noun, cut on the word; mechanism lines stay on the
  person with the prop. (ref films; LO client-dramas-study)
- **Payoff:** re-shoots its setup frame; its line inverts a setup line, said by the original witness. (ref films)
- **Proof through other people noticing**, a different person per time card. (ref films)

## 5. Prompts (Flow: compact; the board carries the rest)

Block order, each line short, pasted verbatim from the board: INTENT (one line) · REFS (each attachment's one job and
what it never carries: "face only", "clothes only, never its backdrop") · SET (+ the FLOOR phrase) · LIGHT (physical
words, never mood words) · GEOGRAPHY + PERSISTS ("exactly TWO people; nobody else appears") · BACKGROUND per person ·
PROPS (counts + current state) · PHYSICS (any fall or impact: the object first, then the people) · CAMERA (size as a
share of the frame; camera side = eyeline side) · the line in quotes, nothing beside it · VOICE · SOUND (2–3 real
sounds, "no music") · MUST NOT (short). Keep a Flow prompt under ~900 characters.

**Write / never write** (generator-independent: lint errors)

| Write | Never write |
|---|---|
| "ordinary real footage, soft daylight, natural skin" | "cinematic", "85 mm", "rim light", "hyper-detailed", "pores and sweat" |
| a feature stated positively ("clean-shaven") | a negated feature ("no beard", "moustache-free": renders the feature) |
| "his left hand", "Maria's right hand" | "the hand" with no owner (adds a person) |
| "taps her fingertips one by one" | "counts on her fingers" (renders a middle finger) |
| "her breath catches, a small fast nod" | "she feels betrayed" |
| camera at his LEFT side → he looks screen-LEFT | camera side and eyeline side that disagree |
| at most 2 speakers per clip, each with their `voice_<name>` lock | 3 speakers in one clip |
| "forceful and firm, in his own full voice, never shouting" | "shouts", "screams", "panicking" (the voice drifts) |
| "quietly, in his own full voice, never a whisper" | "barely aloud", "whispers" |

**Traps [Seedance-proven: A/B on Flow]:** a soft background says EMPTY ("the empty store behind him, soft") or it
fills with strangers; never "line" / "queue" for one person waiting ("stands one step behind him, waiting his turn");
a minor role or a short shouted line gets its own one-speaker clip; a line over an insert is voiced from an on-camera
clip of the speaker and laid under the insert; an odd article or pronoun the model swaps gets an ellipsis inside the
quotes ("on... a roof"), but a stock phrase it completes ("a lot of", "get it") goes to the editor at the script
stage; two speakers' face refs in the same order as their voices. (LO prompting "Seedance traps")

## 6. In-clip cuts on Flow (the pilot tests this)

To reach ~1.5–2 s shots without one paid clip per shot, one 8 s Flow clip carries 2–3 board shots:

```
Shot 1 (0–3 s): <camera, size, who, action>. LAST FRAME: <end state>. Hard cut.
Shot 2 (3–5.5 s): <camera, size, who, action, line>. LAST FRAME: <end state>. Hard cut.
Shot 3 (5.5–8 s): ...
```

The prompt lists its board shots in `"beats": [...]`; each beat's line and LAST FRAME must be in the text. Board
seconds are CUT seconds; the clip is trimmed in the edit. If the pilot shows Flow can't hold in-clip cuts (it merges
or ignores them), fall back to one 4 s clip per board shot, trimmed, and note it in `my-preferences.md`.

## 7. Seedance path (when the editor picks it)

`REFS` with @Image / @Audio / @Video jobs; a 10–15 s voice sample per speaker as the audio reference on every clip with
a line (`cast/voices.json`, `ref_s` ≥ 9.5); one anchor take per scene and every other angle an extension of the anchor,
at most 2 deep; every video reference muted and trimmed; trim 4–7 frames from every extension's head; a room's first
scene films every wall later scenes need. (LO shooting-method, casting-and-sheets)

## 8. Take choice and fixes

`take_check.py <clip> --video-folder <vf> --beat SB-n` right after a clip renders: PASS keeps it, CHECK = look and
listen, FAIL = never cut in. Fix ladder, cheapest first: cut it out and watch the scene without it → the existing take
used differently → a retry of that one clip with ONE thing changed (log the change) → rewrite the prompt → ask the
editor. A take that keeps failing on a 1–2 word shout is flagged for the editor's ear instead of a third retry.
(LO choosing-and-rerolling)
