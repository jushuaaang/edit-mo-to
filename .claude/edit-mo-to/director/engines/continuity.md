# Continuity supervision

Keep a continuity bible in `direction.json` and check every shot against it before its prompt is written and again before the next shot is generated.

## The bible
- `characters[]`: face (identity notes, the CHAR-n sheet and FACE/HEAD crops), hair, wardrobe down to small accessories, props they carry.
- `sets[]` (`SET-n`): `name`, `description`, `time_of_day`, `lighting` (source and colour), `geometry` (what is camera-left, centre, right; furniture shape and size; doors and windows), `props` (with positions), `plates` (each character's fixed background plate on this set), `stage_map` (the stage map line from drama.md, used as the `stage_<scene>` lock).
- Product: the real photo, its size in hand, the label never described or invented.

## Per shot
`beat.direction.scene` names the `SET-n`; `characters` lists who is in frame; `screen_direction` says each person's side and facing; `continuity` holds `in` (what must match the previous shot's end: pose, prop in which hand, emotion) and `out` (state at the end, for the next shot).

## Checks before the next shot (director_check.py does the mechanical ones)
1. Each character keeps the same side of frame across the scene (180-degree line) unless an `axis_change` is written.
2. Every set and character a shot names exists in the bible.
3. Props stay in the same hand and place (the hat stays in the right hand); emotion carries over from the previous `out` unless the beat changes it on purpose.
4. Wardrobe, hair and accessories are the bible's in every prompt of the scene (continuity lock).
5. Lighting and time of day are the set's, unless the scene changes.
6. Visual check (frames, not text): compare the new keyframe or clip's first frame with the previous shot's last frame, and the set against the master frame (Field rules: set audit, Clip QC). Regenerate drift; never fix it in the edit.

## Flow between shots (so the ad never feels like it jumps from clip to clip)
Every cut needs a reason the viewer can feel. Plan it on the board, not in the edit.
- **Each shot picks up where the last one ended.** `continuity.in` of shot n repeats the `out` of shot n-1 (pose, position, prop, emotion, movement direction); the keyframe shows that state. A shot whose `in` has nothing in common with the previous `out` is a jump: add the missing beat, or make it a scene change.
- **Motivate the cut** (`beat.transition` says which): on action (a hand reaches → the cup lands, cut mid-move), on a look (a character looks off → what they see), on sound (a door slam, a line that asks a question → the answer), on a reveal (a match cut on shape or colour). Never two unrelated shots back to back.
- **Keep the direction of movement.** A character exiting frame right enters the next shot from the left; a car driving left keeps driving left. Camera moves carry over (a move left continues left, or the next shot starts still).
- **Scene changes are signposted,** never a hard jump to a new place: an establishing shot of the new set, a match cut, a transition shot (a door, a sky, the product in motion), or a whoosh / sound bridge. Time passing gets a dissolve or a day card.
- **Sound bridges the cut.** VO, music or the next scene's sound starts a little before the picture (J-cut) or runs a little after (L-cut); never a cut that drops all sound.
- **Generate in chains.** Within a scene, a same-angle continuation starts on the previous clip's frame at its kept out-point (the end of the part the edit uses; the true last frame only when the whole clip is used), or the master frame; a new angle starts on its own keyframe; at most ~3 in a chain; the follow-on prompt says what changes ("same moment, the camera now closer on her hands").
- **Cut in the edit on the movement,** not after it settles: trim the clip tails so action flows through the cut; no dead frames at either end of a clip.

## Methods that worked (field runs)
- Generate a wide **master frame** per set first; build every single from it ("same scene, closer camera on the same side, nothing else changes").
- One fixed background plate per character per set, attached instead of the full set on singles.
- Chain clips by true last frame for at most ~3 clips, then back to the master frame.

## Realistic look (film method, `looks/realistic.md` §3-4)
- `sets[]` add `walls` {N, E, S, W}, `floor`, `light` (physical words), `cameras` [{id, faces, behind, not}] and, outside, `world_map`; every prompt of that set pastes the FLOOR and LIGHT words verbatim.
- Board beats add `camera_id`, `eyeline`, `others`, `start` (= the previous beat's `last_frame`, word for word) and `last_frame`; action-chain links carry `chain` {id, link, sound}.
- Every action to its end; the next shot opens on that end state. Props move only by a `prop_action` naming them.
