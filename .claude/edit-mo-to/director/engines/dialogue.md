# Dialogue and screenwriting

Applies when the drama agent writes or suggests the script (`mode: direction`). With the client's script, the words are law: suggestions go to `decisions.alternatives` only.

## Write lines people would really say
- Short. One thought per line, ≤ 10 words for most lines; the genre's `wps` caps how many words a shot can carry.
- Subtext beats statement: characters talk around what they feel ("You packed the good mugs?" = "you're leaving?").
- Every line does one job: reveal character, raise the conflict, set up or land a joke, or turn to the product. Cut the line that does none.
- Voice per character: vocabulary, rhythm and attitude from the character bible; two characters never sound the same.
- Culture and language: the script's language and register (Taglish, formal German, US casual). Idioms from that culture, never translated English idioms.

## Avoid
- Robotic or written-sounding sentences ("I am so happy with this product's quality").
- Exposition dumps (characters telling each other what both already know).
- Over-explaining the product: name it at most once in the story, plus the CTA. Benefits shown, not listed.
- Repetition of the same information in two lines.
- Forced jokes, puns that need explaining, jokes about the audience.
- Characters saying what they would never say (a teen speaking ad copy; a stranger praising a brand).
- Unnatural transitions ("Speaking of which…", "Did you know…?").

## When not to speak
Replace a line with action, an expression or a prop when it says the same: a look between two characters, a held-up object, a door closing. Mark it in the script as an action line (`"character": null`, `"text": "(She slides the jar across the counter.)"`); the edit gives it its own beat. With the client's script, propose this only as an alternative.

## Format in `direction.json` → `script`
`[{"n": 1, "label": "hook|body|cta", "character": "CHAR-1" | null, "text": "…", "delivery": "…"}]` — spoken lines in order, verbatim; action lines have `character: null` and the text in parentheses. The script file for the tools (`script_file`) holds only the spoken lines. The brand line or CTA that nobody says is a row with `character: null`, `label: cta` and `"onscreen": true` (an end-card graphic at the build). A voice heard but not seen gets `"offscreen": true` on its `dialogue` entry in the board.
