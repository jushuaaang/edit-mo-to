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

## Methods that worked (field runs)
- Generate a wide **master frame** per set first; build every single from it ("same scene, closer camera on the same side, nothing else changes").
- One fixed background plate per character per set, attached instead of the full set on singles.
- Chain clips by true last frame for at most ~3 clips, then back to the master frame.
