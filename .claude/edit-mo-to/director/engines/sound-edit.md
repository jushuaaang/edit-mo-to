# Sound and editing direction

Sound is storytelling. Plan it per shot in `beat.direction.sound`:
- `dialogue`: who speaks and how it sits (clear, forward, one level; whisper; off-screen).
- `ambience`: the room or place (kitchen hum, airport hall, rain).
- `foley`: the physical sounds of the action (cup set down, bag zip, keys).
- `sfx`: designed cues (sting, whoosh, riser, impact, laugh) — edit-plan SFX from `motion\sfx\` or a file the editor gives.
- `music`: the step-11 music brief for this moment (enters, holds, swells, drops out), never in a generated clip.
- `silence`: where sound drops away on purpose, and for how long (≤ the genre's `pause_s`).
- `laugh` (comedy with `laughs: true` only): none / small / big / applause, placed after the punchline, never over a line.

## Audio rules (existing, kept)
- Generated clips carry only the speaker's voice and room tone (no-music lock). Laughs, announcer, stings and music are added in the edit: as SFX rows, or a premix on the music track at step 11 (the sitcom run's `sitcom_soundtrack.wav` method).
- Dialogue clean-up, J/L cuts and loudness as in drama.md.

## Editing by genre (the genre profile's Editing line and its `shot_s` / `pause_s` win)
- **Comedy:** cut on the line to the speaker, then to the reaction; hold the reaction for the laugh (0.4–0.7 s); never cut away mid-laugh; the pause before the punchline ≤ `pause_s`.
- **Drama:** let performances breathe; cut on emotion (after the reaction, not on the last word); one long held moment at the turn; silence up to `pause_s` there.
- **Thriller:** control information: hold on negative space, cut on sound, accelerate toward the reveal, hard cut into silence, release on a held wide.
- **Commercial:** rhythm from the music brief; product inserts held ≥ 1 s so they read.
- Everywhere else the Drama pacing rule stands: pauses over 0.3 s cut to ~0.15 s; a visual change every 3–5 s; no zoom; soft dissolve only on same-shot jump cuts.

## Transitions (`beat.transition`)
Hard cut by default. Match cut on action or shape; L-cut / J-cut through reaction overlays; a sting or whoosh between scenes (sitcom bumper); a dissolve only for time passing in drama. Never a flashy transition inside a dialogue scene.

## Realistic look (`looks/realistic.md` §1)
No score unless the brief asks; native room / site sound and an effect on every action link; room tone under every cut, never digital silence; no pause between lines unless the beat map names a hold; master −14 LUFS, true peak ≤ −1 dBTP.
