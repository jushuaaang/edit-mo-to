# Pixar look (3D animated feature film)

Shared by the `pixar` agent and the `drama` agent's `look: pixar`. It is the job's fixed look: every keyframe, sheet and clip uses it, so the ad never slides into a photo look. The editor's own rules (my-preferences.md) still win on conflict.

## Likely causes of realistic frames (from past Pixar prompt files; not yet proven on new generations)
- The look drifted job to job: each job wrote its own style bible, with no fixed render words and no "never photoreal" line.
- Realism words in the style bible and prompts pulled the image to a photo: "natural skin texture", "crisp detailed textures", "creamy shallow depth of field", "cinematic", "35mm", "believable proportions".
- Raw photos (client people, the product, a realistic reference or layout image) were attached to scene keyframes. Image models copy the photo look of an attachment into the whole frame.
- The style line sat at the end of a long prompt. `plan_tools.py prompts` now puts the `style_bible` lock first for this look.

## The style bible (the `style_bible` lock; fill the brackets once per job, keep the rest word for word)
"Style: Pixar-style 3D animated feature-film frame, fully CG-rendered, stylised characters with [adult: normal adult Pixar proportions | child: …] and big expressive eyes, simplified rounded shapes, smooth matte stylised skin with soft subsurface glow, clean painterly textures, soft global illumination, [palette and grade per scene]. Never photoreal, never live-action, never a photograph: no real skin pores, no film grain, no lens noise, no photographic textures. All objects, buttons and props are plain inanimate objects with no eyes, no faces and no facial features."
- Keep it about this length (Flow blocks long lock blocks). Talking-object ads: name the object characters in the eyes clause, e.g. "only the characters (and the talking [object]) get big expressive eyes".
- The `notext` lock: "No text, no letters, no subtitles, no logos, no watermarks." (hero text shots override it, below).
- **Never write these in a Pixar prompt** except after "never" or "no" (`plan_tools.py check-prompts` flags them): photoreal, photorealistic, realistic, hyperrealistic, live-action, real person, photographic, DSLR, 35mm, 50mm, film grain, skin pores, skin texture, natural skin, cinematic still, documentary, RAW photo, 8K. Say a lens feel as framing ("tight close-up on her face"), not as a camera.

## With the director modules
The genre profile gives story, emotion, rhythm and sound; light and camera follow it in a stylised 3D way (high-key family-film light unless the story needs night or tension). A voice-over narrator is the speaker `VO` in the script and the board (`"offscreen": true`; no sheet, never on screen, laid in the edit), so narrated shots may move the camera within the genre's `moves`. On-screen talking characters speak their own lines like drama's talking clips.

## Keyframes first (the look is set here: the clips copy their start frame)
1. **Style master, before anything else:** one keyframe of the hero character in the main set, from text only (nothing attached). It sets the render look, palette and proportions. The editor approves the look on it (storyboard gate); save it as `<video_folder>/storyboard/STYLE-REF.png`.
2. **Convert every realistic input once, then never attach the raw photo to a scene:**
   - client people photos → a Pixar character sheet by image edit ("redraw this person as a Pixar-style 3D animated character: same face shape, hair, skin tone and outfit; not a photo"), STYLE-REF attached as the look;
   - the product photo → a **product master render** by image edit ("render this exact product as a 3D animated prop in the style of image 1; shape, colours and label exactly as in image 2, never redrawn"), checked letter by letter against the photo;
   - a realistic reference or layout frame → describe its layout in words; never attach it.
3. **Attach order on every keyframe and clip:** STYLE-REF (or an approved Pixar keyframe of the same set) first, as "style reference: match this 3D animated render look"; then the character sheets / face crops; then the product master render. A clean product photo, when the editor's rules want it for the label, goes last and is labelled "label reference only; render it in the 3D style of image 1".
4. **Look gate before any clip:** put all keyframes in one contact sheet beside STYLE-REF and check each by eye: skin, hair, eyes, proportions, light. A frame that reads as a photo (pores, real hair strands, photographic light, realistic proportions, photo background) is regenerated, never fixed in the clip prompt. Say the result in the storyboard hand-back ("look gate: 12/12 Pixar" or which ones were redone).

## Not the Pixar look
A brief that wants another look in the `pixar` style (felt stop-motion, a 2D storybook, live-action mixed with 3D characters) sets `"look": "<name>"` in `prompts2.json` (e.g. `"felt"`, `"hybrid"`): the Pixar look check is skipped and that look's own style bible applies. Say why in the hand-back. The rest of this file (convert inputs, style master, look gate) still applies to that look.

## Clips
- **Start frame:** a new shot (new angle or size) starts on its approved keyframe. A same-angle continuation starts on the previous clip's frame at its **kept out-point** (the end of its `use` range, not the file's last frame, which the edit trims away), at most ~3 in a chain; that frame goes through the look gate like a keyframe. The `style_bible` lock comes first; add to the action "the whole clip keeps the 3D animated look of the start frame and never turns photoreal".
- A clip that drifts to a photo look mid-clip is regenerated (Clip QC), never kept and graded.

## Hero text shots
When the brief or the editor's rules want text built into a hero product shot, spell it letter by letter in that prompt (`lock_overrides` for `notext` on that prompt only) and check the spelling on every take; otherwise text goes in the edit.
