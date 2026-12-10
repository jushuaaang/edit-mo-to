# Drama family — directing profiles

Read the family base, then only the `###` profile of the chosen genre. Every profile states 12 dimensions (Visual identity, Camera, Lighting, Grade, Performance, Behaviour, Dialogue, Structure, Editing, Sound, Emotion, Ending) and its own Rules. Translate them into concrete shot decisions; never write the dimension's name into a prompt as an adjective ("dramatic", "emotional").

## Family base (all drama)
- The story is carried by faces and by what a character does not say. A drama ad wins when the viewer feels the problem before the product appears.
- Coverage: an establishing or wide master for geography, then medium singles and two-shots, and close-ups held back for the emotional turn. A close-up that comes too early has nothing left to spend.
- Performance is underplayed. Emotion leaks through the eyes, the breath and the hands, not through the volume. Listeners react visibly.
- Edit on emotion, not on the line: hold the reaction after a line instead of cutting on its last word. Silence is allowed up to the genre's `pause_s` (genres.json) at the turn only; the rest of the ad keeps the Drama pacing rule.
- Sound: room tone, small foley (cup on table, door, breath). Music is planned as a brief for step 11 (when it enters, where it swells, where it drops out), never generated in a clip.
- AI production limits (from field runs): dialogue shots are static unless the genre's `dialogue_moves` allow a move (a slow-push into the turn); emotion shots are generated at their own native framing, never cropped; tears, shaking hands and crying are risky in generators, so prefer held eyes, a swallowed breath, a look away.

### family-drama
- **Visual identity:** a lived-in home: kitchen table, living room, a car; family photos, school bags, dishes. Practical, slightly cluttered, real.
- **Camera:** eye-level, mostly static. Wide shot of the family space first, then medium two-shots that keep the relationship in frame, then a close-up for the one who changes.
- **Lighting:** motivated daylight from windows or a warm practical lamp in the evening; soft contrast, faces readable.
- **Grade:** natural, slightly warm skin, muted greens and browns. The conflict scene is a touch cooler; the resolution warms.
- **Performance:** grounded and specific. Parents speak in shorthand; a teen (only when the brief needs children) rolls their eyes. Love shows in small acts (fixing a collar, sliding a plate over).
- **Behaviour:** characters do chores while they talk; nobody stands still facing the other. Interruptions and overlaps are natural, one voice per clip.
- **Dialogue:** short, colloquial, half-sentences. Subtext over statement ("You ate?" means "I worry about you").
- **Structure:** ordinary moment → friction or worry → the product quietly solves it or brings them together → a small shared gesture.
- **Editing:** unhurried, 2–4.5 s shots; hold one beat on the reaction after the key line.
- **Sound:** kitchen and house ambience, clock, cutlery. Music brief: soft piano or acoustic guitar entering at the turn.
- **Emotion:** recognition → mild tension → relief → warmth.
- **Ending:** a gesture, not a speech (a hug, a shared laugh, a hand on a shoulder) with the product in frame naturally. Leaves the viewer feeling "that's my family".
- **Rules:** never let a family member explain the product like a salesperson; the product is used, not presented. Keep children everyday and fully clothed (safe wording).

### romantic-drama
- **Visual identity:** intimate two-person spaces: a balcony, a café corner, a car at night, a doorway. Depth behind the couple.
- **Camera:** two-shots that measure the distance between them; matched close-ups of each, the same size and lens so they feel equal; eye-level or slightly low.
- **Lighting:** soft, warm key, backlight or window rim on hair; golden hour or practical lamps at night.
- **Grade:** warm highlights, soft contrast, gentle skin, deep but not crushed blacks.
- **Performance:** glances held a beat too long, a nervous smile, breath before speaking. What they want to say sits behind what they say.
- **Behaviour:** distance closes or opens across the ad (step closer, turn away, a hand almost touching). Eyelines locked on each other.
- **Dialogue:** sparse; one honest line lands harder than three clever ones.
- **Structure:** longing or misunderstanding → a moment of risk → connection (the product enables or marks it).
- **Editing:** slow, 2–5 s, matched shot-reverse-shot; let a look play before the reply.
- **Sound:** quiet ambience, a heartbeat-close mix of breath and small foley. Music brief: strings or soft keys rising under the connection.
- **Emotion:** yearning → vulnerability → tenderness.
- **Ending:** the gap between them closes; the last image is their connection with the product as the reason or witness.
- **Rules:** no kissing or touch beyond everyday affection unless the brief asks; never sexualised wording (safe wording).

### emotional-drama
- **Visual identity:** quiet, real spaces with one strong visual motif (an empty chair, an old photo, rain on a window).
- **Camera:** static, patient frames; mediums that hold the character with negative space around them; a close-up reserved for the emotional turn; one slow-push into the turn when it carries the realisation. Eye-level; never dutch.
- **Lighting:** soft side light, one source, faces half in shadow during the low point, more fill at the resolution.
- **Grade:** desaturated, cool in the low point; warmth returns gradually across the ad.
- **Performance:** subtle and internal. Eyes glisten but do not cry on cue; a swallow, a held breath, a jaw tightening. Lines delivered softly, often looking away from the other person and then back.
- **Behaviour:** characters hesitate before speaking, start a gesture and stop, look at an object that carries the memory.
- **Dialogue:** minimal; meaningful silence replaces lines. If a look can say it, cut the line (ask the editor when the script is the client's).
- **Structure:** a loss or burden → a moment of isolation → a small connection or act of care (the product is part of that act) → quiet hope.
- **Editing:** let performances breathe: 2.5–5.5 s; the longest hold sits on the turn. Silence up to `pause_s` there; no fast cuts.
- **Sound:** sparse ambience, near-silence before the turn. Music brief: enters late, low, one instrument, swells only at the payoff.
- **Emotion:** heaviness → vulnerability → release → hope.
- **Ending:** an earned, quiet payoff; the product and brand land on the calmest frame. Viewer feels moved, not sold to.
- **Rules:** never melodramatic music under the low point; never a smile before it is earned; never the product before the viewer feels the problem.

### inspirational-drama
- **Visual identity:** effort made visible: early morning streets, a training space, a workbench, a classroom; the before and after of a goal.
- **Camera:** low angles as the character gains strength; tracking shots on movement (non-dialogue only); wide shots that show the scale of the challenge.
- **Lighting:** dawn or dusk light, strong backlight and lens-facing sun at the triumph; harder light in the struggle.
- **Grade:** cool and grey in the struggle; golden, higher contrast at the achievement.
- **Performance:** determination in the body (set jaw, steady breathing, a fall and getting up). Confidence grows visibly shot by shot.
- **Behaviour:** repetition of an action that improves; a mentor or supporter reacts with quiet pride.
- **Dialogue:** few words, one line of conviction at the turn; no speeches.
- **Structure:** a goal and a setback → effort (a compact progression montage) → the breakthrough, where the product is the tool or support → the achievement.
- **Editing:** builds in tempo: 3–4 s in the setback, 1.5–2 s in the montage, a held shot at the triumph.
- **Sound:** breath, footsteps, effort foley. Music brief: a build (pulse → full) peaking at the achievement.
- **Emotion:** doubt → resolve → momentum → pride.
- **Ending:** the character at the top of the arc, product present; the viewer feels "I can too".
- **Rules:** no health or performance claims the brief does not support; show effort, not miracles.

### social-drama
- **Visual identity:** real public spaces: a bus stop, a clinic waiting room, a market, a street corner; people in the background living their lives.
- **Camera:** observational, slightly handheld-soft (lines included), eye-level; wides that put the character inside a community.
- **Lighting:** available-light realism, fluorescent or overcast; no glamour.
- **Grade:** natural, slightly muted, honest skin tones.
- **Performance:** naturalistic, understated; people avoid eye contact, then make it.
- **Behaviour:** strangers notice, hesitate, then help; small acts of dignity.
- **Dialogue:** everyday speech, local idiom when the script's language has it.
- **Structure:** an everyday injustice or difficulty → someone notices → an act of help or change (the brand's value made concrete) → the community shifts.
- **Editing:** steady, 2–5 s; reaction shots of bystanders carry the meaning.
- **Sound:** layered city or room ambience, overheard voices kept unintelligible. Music brief: restrained, enters at the act of help.
- **Emotion:** discomfort → empathy → dignity.
- **Ending:** a changed relationship or a small public gesture; brand as the enabler, never the hero.
- **Rules:** never exploit hardship for the product; avoid real-world political symbols, protests or real organisations.

### tragedy
- **Visual identity:** formal, composed frames; an important space that will be lost or changed.
- **Camera:** static, symmetrical or centred compositions; wide shots that isolate the character; very few close-ups.
- **Lighting:** low-key, strong single source, deep shadows; the light dims across the story.
- **Grade:** cold, low saturation, dense blacks; a single warm accent kept for memory or hope.
- **Performance:** restrained grief; stillness, a long look, a hand resting on something.
- **Behaviour:** characters move slowly and avoid each other's eyes; ritual actions (setting a table for two).
- **Dialogue:** almost none; one line can carry the whole story.
- **Structure:** what was → the loss (implied, never shown graphically) → the aftermath → a small act of remembrance or continuation the brand supports.
- **Editing:** the slowest profile: 2.5–6 s; silence up to `pause_s` at the turn.
- **Sound:** emptiness: room tone, wind, a clock. Music brief: a single low cello or piano, late.
- **Emotion:** loss → stillness → acceptance.
- **Ending:** bittersweet; meaning is restored, not happiness. The brand lands with dignity, never a sales line.
- **Rules:** brand-safety first: no death, illness, accident or violence shown; implication only (an empty chair, a coat on a hook). Ask the editor before using tragedy for a consumer product; flag it in decisions.

### melodrama
- **Visual identity:** heightened telenovela staging: rich interiors, bold colours, dramatic doorways and staircases.
- **Camera:** dramatic reveals (a character enters frame), quick snap to close-ups on shocked faces, low angles for the antagonist.
- **Lighting:** high contrast, coloured accents, strong rim light.
- **Grade:** saturated, rich reds and golds, glossy skin.
- **Performance:** big and sincere, never winking: gasps, slow turns to camera-side, a hand to the chest. The over-statement is the style.
- **Behaviour:** confrontations, reveals, characters storm in and out; reaction shots stacked for impact.
- **Dialogue:** declarative, emotional, quotable lines; a twist line.
- **Structure:** a shocking reveal → confrontation → twist where the product is the reveal or the solution → a triumphant resolution.
- **Editing:** punchy for reveals (1.5–2.5 s), with a held reaction shot after each twist line.
- **Sound:** stingers on reveals, dramatic hits. Music brief: orchestral swells timed to the twist.
- **Emotion:** shock → outrage → twist → vindication.
- **Ending:** a tableau of the winner with the product; the viewer is entertained and remembers the twist.
- **Rules:** use the zoom-like impact through cut size (wide → tight), never a generated zoom. Keep it sincere; a winking melodrama is a comedy-ad.
