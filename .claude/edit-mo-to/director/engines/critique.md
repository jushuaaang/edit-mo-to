# Self-critique and quality control

Mandatory before every hand-back of `mode: direction` and `mode: storyboard`, and again after clips are generated (edit-plan mode, with Clip QC). Score honestly: a check you cannot judge yet is `open`, never `pass`. Generating something successfully is not a pass. Before any footage exists (direction, storyboard, prompts), set `"footage": "none"` and score only what is planned: never write that clips, takes or footage passed or look clean (`director_check.py` errors on it); the visual checks wait for real clips.

Write `direction.json` → `critique` (storyboard mode: `storyboard.json` → `critique`) as:
`{"story": {"pass": true | false | "open", "notes": "…"}, "genre": {…}, "directing": {…}, "advertising": {…}, "production": {…}, "revisions": ["what was changed after a fail"]}`.
The full per-question table goes to `{tmp}/reports/<job>/critique_<mode>.txt`; the hand-back names that path.

## Story quality
Is the premise interesting in one sentence? Does it make sense (cause and effect, no logic gaps)? Is there a clear conflict with stakes? Does the turn follow from the conflict? Is the payoff satisfying and in time?

## Genre authenticity
Would a viewer name the genre from a muted frame and from the sound alone? Do acting, lighting, camera language, editing rhythm and sound follow the profile's 12 dimensions (check each)? Does it feel like a real production in that genre, not a modern video with a filter? Any vague phrase ("cinematic", "vibe") instead of a concrete decision?

## Directorial quality
Are performances specific and believable (every shot has doing, feeling, intent, face, body)? Do listeners react? Is every camera choice justified in `purpose`? Is pacing right for the genre (`shot_s`, `pause_s`, hook by `hook_s`)? Do shot sizes progress with the tension? No repeated setups without a reason?

## Advertising quality
Is the product inside the story's mechanism (remove-the-product test)? Is the USP clear without being explained twice? Is the brand memorable (a distinctive line, visual or payoff)? Is the CTA the brief's, placed after the peak? Every claim sourced?

## Production quality
Characters, wardrobe, props, sets and sides consistent (continuity bible)? Does all dialogue fit its shots (`director_check.py` word budget) and the total duration? Can each shot be generated at the model's lengths (clip ≥ the model's minimum, one prop action, one speaker)? Any known AI defects risked (fast physical action, hands, text in frame, crowds, crying)? Audio plan consistent (voices locked, no music in clips)?

## When a category fails
Name the problem, revise the material (story, script suggestion, shots, prompts), re-run `director_check.py`, and score again. Record each change in `revisions`. Hand back only when every category passes, or is `"open"` because it waits on the editor or on material not made yet (then it is a `decisions.questions` item; `director_check.py` warns on `open` and errors on `false`).

## Realistic look: the film-level verdict first
Before the five categories, one line: does it read as one film, one set, one face per character, one crew? Pass / Fix / Redo scene. A scene that fails is a redo whatever else is right (`looks/realistic.md`).
