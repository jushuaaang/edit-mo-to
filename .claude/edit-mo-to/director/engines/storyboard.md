# Storyboard and shot planning

Drama ads always get a storyboard, approved by the editor before any clip is generated. The board is the contract's `storyboard.json` (style-agent-contract.md, storyboard mode) plus a `direction` object on every beat. Older fields stay as they are, so the GUI and `storyboard.py` keep working.

## One beat per shot
Contract fields: `id` (`SB-n`), `line` (the spoken words of this shot, verbatim, or the action line), `est`, `shot` (`{"type": "ai", "framing", "subject", "action", "camera"}` or a client clip), `visual`, `prompt` (the keyframe prompt), `status`, `transition`, `note`, `graphic`.

`direction` (the 13 storyboard items):
```json
{"n": 3, "duration_s": 2.2, "scene": "SET-1", "characters": ["CHAR-1", "CHAR-2"],
 "description": "Dad heaves the overstuffed suitcase onto the counter.",
 "shot": "medium", "angle": "eye-level", "position": "audience side, slightly camera-left of the counter",
 "movement": "static", "hold_s": null, "framing": "hips up, almost no headroom, sliver of the officer's shoulder at frame right",
 "composition": "Dad on the left third, suitcase centre, door behind", "lens": "50 mm, natural compression",
 "lighting": "bright high-key studio light from above-front, soft shadows, rim on hair",
 "background": "beige wall, blue chairs (PLATE-DAD)", "focus": "deep, everything readable",
 "blocking": "Dad steps to his mark at the counter", "screen_direction": {"CHAR-1": "left, facing right", "CHAR-2": "right, facing left"},
 "purpose": "set-up: shows the absurd amount he carries before the officer's question",
 "dialogue": [{"char": "CHAR-1", "text": "Just my travels."}],
 "performance": [{"char": "CHAR-1", "doing": "…", "feeling": "…", "intent": "…", "delivery": "…", "face": "…", "body": "…", "before": "…", "after": "…"},
                 {"char": "CHAR-2", "doing": "listening", "feeling": "…", "intent": "…", "face": "…", "body": "…"}],
 "sound": {"dialogue": "…", "ambience": "…", "foley": "…", "sfx": "…", "music": "…", "silence": "…", "laugh": "small"},
 "product": false, "props": {"Eiffel Tower hat": "CHAR-1 right hand"}, "move_intent": null,
 "continuity": {"in": "…", "out": "…"}, "axis_change": null}
```
Performance entries may add `prop_action` (one string: the one thing this character does with a prop in this shot). `props` is where each prop is at the start of the shot; a prop that changes place between shots of a scene needs a `prop_action` that moves it (or `continuity_change` with the reason). `product: true` marks every shot where the product is seen. `est` must be the running time of the planned durations (reaction overlays: their own span inside the line).

Rules: `shot` and `movement` are single words from cinematography.md (`movement` from the genre's `moves`; the camera lock's sentence goes in the prompt, not here). `hold_s` (optional) is a planned held silence in this shot, ≤ the genre's `pause_s`. **Reaction overlays** (drama.md) are their own beats with `"role": "reaction"` (or `direction.overlay: true`), `shot: reaction`, no dialogue, listed after the line they sit on; they add no screen time. `dialogue` has one speaker per shot (one speaker per clip); `line` equals the joined `dialogue` text. `duration_s` is the shot's planned screen time; `est` is the same as `s:ff–s:ff`. `transition` (top level) is the cut into the next shot. The AI video-generation prompt is written in prompts mode from this beat (performance into `action` second windows, camera fields into `camera`, lighting and grade into `look`); the keyframe `prompt` here is its first frame.

Also on the board (top level): `genre`, `ad_format`, `duration_s` (the target), `critique` (critique.md), and `direction` (the 2–3 line summary the contract already asks for).

## Timing feasibility (before hand-back)
Run `.claude/edit-mo-to/run tools/director_check.py storyboard "<video_folder>/storyboard/storyboard.json" --direction "<video_folder>/storyboard/direction.json"`. It checks: total of `duration_s` (reaction overlays excluded) against the target (±10 %), `hold_s` ≤ `pause_s`, the movement vocabulary, each shot's spoken words ≤ `wps × duration_s`, shot lengths against the genre's `shot_s`, the hook by `hook_s`, the genre's camera language (`moves`, `dialogue_moves`, `move_intent` on every move; zoom and crop never), sides per set, `est` against the planned running time, one prop action per character per shot, props that jump place, time of day against the set, eyelines, wardrobe in the keyframe prompt, transitions, the product inside the story (not first seen after 75 %), the genre's opening shot, light language and listener reactions, no footage claims in the critique, the script covered verbatim and in order, every performance field present, and vague phrases. Fix every error; explain every remaining warning in the hand-back.
A shot shorter than the generator's minimum is generated at the minimum and trimmed ("use the first N:FF"), as the contract says. Credits: every shot is a paid clip, so merge setups the story does not need to separate (a line and its reaction from one clip's head and tail), and state the clip count with the board.

Character ads follow the contract's two passes: the first storyboard pass writes the character sheets and every beat's `direction` with `"prompt": null`; the keyframe prompts come after the sheets are saved.
