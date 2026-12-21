# Story architecture

Every ad has a narrative purpose. Write these before any line of dialogue, in `direction.json` → `story`:
- **Premise:** the situation in one sentence ("A dad at customs tries to declare a suitcase of souvenirs").
- **Logline:** who wants what, what stops them, how the product turns it ("An over-packed dad learns one charm keychain carries every trip").
- **Conflict and stakes:** what goes wrong if nothing changes. Stakes in an ad are small and human (embarrassment, worry, missing a moment), never life and death.
- **Turn:** the moment the product changes the situation. It must follow from the conflict.
- **Climax and resolution:** the peak of the conflict and the new normal afterwards.
- **Product role:** cause, tool, solution, twist or witness. Test: remove the product; if the story still works, redesign the turn.
- **CTA:** what the viewer does next, as the brief states it.

## Time budget (allocate before writing)
Spoken lines run about 2.5 words/s (the genre's `wps` is the hard cap per shot). Count every second.

| Length | Shape | Scenes | Shots | Spoken words (max) | Characters |
|---|---|---|---|---|---|
| 6–10 s | one situation, one turn, one button | 1 | 3–6 | 15–22 | 1–2 |
| 15 s | setup → turn → payoff | 1 | 5–9 | 30–35 | 2 |
| 30 s | setup → conflict → turn → payoff → CTA | 1–2 | 9–16 | 55–70 | 2–3 |
| 45–60 s | three short acts | 2–3 | 15–28 | 100–135 | 2–4 |
| 90 s–3 min | full arc with escalation | 3–6 | 25–60 | ~2 words/s overall | 3–5 |

- A 10 s ad is **one joke or one emotional beat**, not a compressed 3-minute story: no backstory, no second location, no subplot.
- Act timing (as a share of the total): setup ≤ 25 %, conflict and escalation ~40 %, turn and payoff ~25 %, CTA/brand ≤ 10–15 %. The hook (conflict, set-up or strongest image) lands by the genre's `hook_s`.
- Write the `acts` list with start and end seconds; `director_check.py direction` checks they cover the duration.

## Rules
- Every scene and every shot has a purpose (`purpose`): advance the story, reveal character, land a joke or emotion, or show the product working. No filler, no repeated shots, no "product presentation" beat that the story did not earn.
- One location per 10–15 s unless the script moves.
- Escalate: each beat raises the stakes or the absurdity a step.
- Pay off what you set up (a prop, a line, a look). Cut what you do not pay off.
- With the client's script: the words stay exactly; story work goes into staging, behaviour and reactions. A weak spot gets a suggestion in `decisions.alternatives`, never a silent rewrite.

## Realistic supplement ads
With no client script, the `supplement-transformation` ad format's structure (`genres/commercial.md`, `looks/realistic.md` §2). List lines the generator is likely to "correct" in `direction.json` `script_risks` and ask the editor at the script gate.
