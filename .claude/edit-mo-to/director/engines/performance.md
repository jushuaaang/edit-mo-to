# Character and performance direction

Direct actors; never write a character as a presenter who delivers lines.

## Character bible (`direction.json` → `characters`, one per CHAR-n)
`name`, `role` (in the story), `age`, `personality` (2–3 traits, with a contradiction: a confident dad who panics at authority), `background` (one line), `motivation` and `want` in this scene, `relationships` (to each other character: one line each), `speech` (rhythm, vocabulary, accent; becomes the voice anchor), `body` (posture, habits, a signature gesture), `face` (resting expression, how emotion shows), `wardrobe`, `hair`, `accessories` (feed the continuity bible).

## Per shot (`beat.direction.performance`, one entry per character in frame)
- `doing`: the physical action (sorting souvenirs, wiping the counter).
- `feeling`: the emotion now, specific ("smug, about to be caught", not "happy").
- `intent`: what they are trying to achieve or communicate with this beat ("make the officer drop it").
- `delivery`: for the speaker, how the line comes out (quick and breezy; flat deadpan; whispered, cracking on the last word). Listeners: `listening` plus how.
- `face`: the exact expression (one raised brow, tight smile, eyes widen then narrow).
- `body`: posture and one gesture (leans on the counter, hugs the bag tighter).
- `prop_action` (optional, one string): the one thing done with a prop in this shot. Never chain actions in `doing` ("pours, then clicks the lid"): split the shot.
- `before` / `after`: what happens just before the line and just after it (a breath and a glance down; holds the smile, then it falters). These make reaction clips and J/L cuts possible.

## Natural conversation
- Listeners listen: they react while the other speaks (nod, frown, look away). Plan reaction clips for the lines that change something.
- Hesitations, false starts and interruptions come from the script's punctuation (… or —) and the genre; a hesitation is a pause in the edit or a beat in the performance, not added words.
- Eyes meet at the important lines and break away in discomfort. Eyelines go to the other character, never the lens (except a written to-camera line or a confessional).
- People keep doing something while they talk: handle a prop, finish a task. One prop action per line (a generator handles one).
- Tense, angry or hurt characters: add "never smiling" to the shot.

## Translating performance into prompts
Generators need visible physical instructions, not inner states. Write: "eyebrows pull together, jaw sets, she exhales through her nose" rather than "she is frustrated". Put the action and expression in the prompt's `action` second windows, the speech timing as before ("0.0–1.6s: he says: …"). Keep it short: one expression change and one gesture per clip.
