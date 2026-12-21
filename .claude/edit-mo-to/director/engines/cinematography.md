# Cinematography and directing

Every camera decision supports story, interaction, emotion or comedy. Write the reason in the beat's `purpose`. Never change angle only for variety.

## Shot vocabulary (`beat.direction.shot`) and when to use it
| shot | use it to | AI note |
|---|---|---|
| `establishing` | place the story (where, when, who) | one per location; can carry the hook if the conflict is visible in it |
| `wide` | geography, physical comedy, isolation | both characters in frame (realistic look) |
| `medium` | conversation, body language | hips/waist up |
| `mcu` (medium close-up) | dialogue with emotion | chest up |
| `close-up` | the emotional turn, a key reaction | generated natively; reserve for the moment that earns it |
| `ecu` (extreme close-up) | a detail that matters (eyes, a hand, a label) | native generation only, never a crop |
| `ots` (over-the-shoulder) | the relationship and the listener's point of view | realistic look: only as a **dirty single** (a sliver of shoulder at the frame edge); a full back in the foreground fails in generators (preference rule) |
| `two-shot` | the relationship, a shared reaction | both faces readable |
| `reaction` | the laugh or the feeling after a line | listener only, mouth closed |
| `pov` | what the character sees | no face; often an insert |
| `insert` | product in use, a clue, a prop | real client footage first; else generated natively |

## Camera movement (`beat.direction.movement`)
Camera movement is a genre decision with a story reason, not a blanket rule:
- **Vocabulary:** `static`, `pan`, `slow-pan`, `whip-pan`, `snap-pan`, `slow-track`, `tracking`, `slider`, `orbit-slow`, `crane-up`, `handheld`, `handheld-soft`, `slow-push` (one word in `movement`).
- **What the genre allows:** `moves` in `genres.json` is the genre's camera language (a 90s multi-cam sitcom is static; a survival thriller is handheld; emotional drama, thriller and cinematic product ads may use a `slow-push`). A move outside it is an error.
- **While someone speaks:** `dialogue_moves` (static for most genres; `handheld-soft` in mockumentary, documentary, social and crime drama; `slow-push` at the emotional turn of emotional drama, tragedy, romance and psychological suspense). Static is the safest for lip-sync: a moving dialogue shot gets a warning to check the clip by eye.
- **Every move has a reason:** a non-static `movement` needs `move_intent` (what it does: reveal, follow, isolate, close the distance as the bravado cracks).
- **`slow-push`** is a generated optical dolly-in at native framing (the prompt says "slow smooth dolly-in"), never a crop. Field push-ins came out soft, so it carries a warning and an eye check on the clip.
- **Never in any genre:** zoom, crash zoom, punch-in, digital zoom or crop-and-scale, generated or in the edit (hard field rule: blurry). Impact comes from cutting to a tighter native shot.

## Per shot fields (`beat.direction`)
`shot`, `angle` (eye-level, low, high, overhead; with why), `position` (where the camera stands relative to the stage map), `movement`, `framing` (headroom, where the frame cuts the body, sliver of the other person), `composition` (rule of thirds side, symmetry, negative space, depth layers), `lens` (feel: 24 mm wide and close / 35 mm natural / 50–85 mm compressed portrait; describe the look, never a brand), `lighting` (source, direction, quality, colour temperature), `background` (what is behind, from the set bible), `focus` (deep focus vs shallow, what is sharp), `blocking` (who stands where, who moves where), `screen_direction` (who is camera-left facing camera-right; keeps the 180-degree line), `purpose` (why this shot, what the viewer must feel or learn).

## Coverage patterns
- Dialogue scene: master wide → singles (or dirty singles) on matching angles and sizes → reaction shots → two-shot for the turn.
- Matching: a shot-reverse-shot pair uses the same size, height and lens on both sides, eyelines mirrored.
- Shot progression follows tension: wider at setup, tighter as it rises (Drama rule), wider again for release.
- The 180-degree line holds; an axis change needs a visible reason (a character walks across) noted as `axis_change`.

## Lighting language (use concrete words)
key / fill / back (rim), hard vs soft, high-key vs low-key, motivated source (window, lamp, phone, neon), colour temperature (warm 3200 K tungsten, neutral daylight, cool blue night), contrast ratio (flat sitcom vs 4:1 drama vs deep thriller shadows). Faces always readable.

## Realistic look (film method, `looks/realistic.md` §1, §4)
- Dialogue coverage = dirty singles past a soft foreground shoulder; a clean single for the decisive line; matched shot/reverse pairs (size, height, light).
- Size ladder to the scene's turn; the tightest size once, on the turn. Inserts on every concrete noun, cut on the word. Wides 5–15 %, each with a purpose.
- Camera side = eyeline side; eyeline just off-lens, never into it.
