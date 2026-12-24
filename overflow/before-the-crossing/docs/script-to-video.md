# TakeFive from text script to finished video

For the running system, start with the [writer’s guide](../TakeFive/WRITING.md), [episode results](progress.md) and [native speech test](../TakeFive/generation/SPEECH.md#does-the-recording-control-the-mouth). The notes below describe the original research.

Use the [editable production goal](editable-production-plan.md#objective) and [acceptance tests](editable-production-checks.md) for new work. The [original implementation plan](implementation-plan.md) and the research below provide context.

The filmmaker supplies a plain-text script. TakeFive turns it into a video script that specifies what the audience sees and hears, then uses that plan to render and edit a playable film. A new project should work with an empty cast library. The filmmaker can let it run, stop to review a stage, or revise one choice and continue.

**First priority — connect the stages.** The [automatic workflow](../TakeFive/README.md) produced a [25-second film](../TakeFive/output/text-films/snow-25deed3219ce/film.mp4). The [directed crossing](handoff/sol.md) demonstrated a separate capability. James changed outfits while the approved Blender motion stayed fixed. That six-second test gives us a useful comparison for future changes. The next milestone is getting that control into a complete run from a new script.

## What each stage needs from the previous one

| Stage | What it passes forward |
|---|---|
| Interpret the script | Scenes, roles, exact spoken words, locations, props and actions. Preserve which details the writer specified and which the planner inferred. |
| Write the video script | Ordered shots with framing, movement, visible speakers, offscreen lines, sound cues and continuity between shots. Give each role, prop, line and shot a stable identifier. |
| Cast and dress the film | Consistent faces, voices, costumes, sets and prop references. Create missing assets automatically and honor explicit casting choices. |
| Record dialogue | A clean recording per line and measured timings. Use the actual performances to finalize shot lengths, pauses and cuts. |
| Stage and render | Supply each shot with the relevant references, camera or motion guide, opening frame and audible performance. Save the inputs and selected take together. |
| Edit and review | Assemble selected takes against one soundtrack. Check dialogue, sync, continuity and the final export. Show which shots need attention and let the filmmaker resume there. |

## Three feature areas from the H3 research

### 1. Character and asset continuity

**Medium effort.** Start with consistency inside a single film. A RefMod stores encoded references in a reusable file without training a LoRA. Test it against the image references we already use.

- Generate neutral front, three-quarter, profile, back and face views. Review them together for conflicting clothing, geometry or identity before saving.
- Keep full, separate views initially. Preview the references H3 actually receives, show their token cost and flag dropped views. Bind prompt labels to the correct actors in multi-person shots.
- Keep wardrobe and voice choices separate in the video script. Test whether a costume change preserves the face. A bundled reference can still carry clothing and background details.
- Allow pictures alone for silent shots, voice alone for offscreen speech, or both when appropriate. Keep the original source material so references can be rebuilt.

**Optional cross-film casting.** An actor is a reusable visual identity with an optional default voice. A role belongs to one screenplay. The same actor could play a polar explorer in one film and a shopkeeper in another, each with different clothes, dialogue and direction. A voice could also be cast independently as a narrator. Save a version with each production so changing the shared actor later leaves approved films intact.

### 2. Dialogue and performance

**Medium to high effort.** The automatic path uses Piper. [The existing H3 renderer](../TakeFive/generation/h3.py) already supplies audio to LCH3AudioSync. [The directed renderer](../TakeFive/generation/directed_video.py) uses a steering video and images without that separate dialogue input. Connecting those paths is the first useful experiment.

- Give each speaker a voice and each line its own delivery, pace and pauses. Offer auditions, pronunciation checks and transcription against the original words.
- Preserve clean dialogue for lip sync. Apply radio, phone or room effects in the mix. Keep an offscreen speaker's words out of the visible listener's mouth.
- When a line changes, regenerate its recording, check its duration and update affected shots and edit points. Reuse unaffected performances and footage.
- Explore multilingual dubbing and performance transfer later. The Voice Studio PDF covers multiple versions, so verify which controls are available together.

### 3. Shot-specific rendering

**High effort.** Keep the existing REF2VA route available while testing when FL2VA's first- and last-frame controls help.

| Shot requirement | Proposed test | What to inspect |
|---|---|---|
| Precise blocking or prop handling | REF2VA with Blender steering | Path, hand contact and prop state after the cut |
| Speaker close-up | FL2VA with an approved opening frame, actor references and synced dialogue | Face, mouth timing and jumps when the speaker changes |
| Turn from behind to face camera | Same opening frame with and without multi-angle references | Face and wardrobe after the turn |
| Continuous action across a cut | Use the previous ending frame to start the next shot | Position, lighting and accumulated drift |

Describe the location in every shot. Keep neutral character portraits out of the opening-frame slot. Compare matched takes using the same scene, audio, duration and seeds. Record render time, peak VRAM and visible errors.

The comparison article reported these three-seed averages on an RTX 5090 with five-second clips and eight sampling steps.

| Setup | Face similarity | Time |
|---|---:|---:|
| REF2VA with five pictures | 0.503 | 230 s |
| FL2VA with opening frame only | 0.443 | 114 s |
| FL2VA with opening frame and RefMod | 0.536 | 139 s |

These results justify a local test. Our directed crossing used 20 steps and a motion guide. The article also reported a drop from 0.45 to 0.02 with an older compressed setup, so evaluate compression separately from reference reuse.

## Next end-to-end test

1. Start in an empty project with an unrelated short script. Include two speakers, an offscreen line, a silent reaction and a prop that changes hands.
2. Use the normal text entry point. Inspect the generated video script, then let the pipeline create the cast, time the dialogue, stage the shots and export the film without hand-copying assets or editing intermediate files.
3. Watch the export. Check that the right person speaks each line, the listener stays silent, the prop stays with its new owner and the soundtrack continues across cuts.
4. Change one line and one costume separately. Check which recordings and shots rerun, verify that unrelated takes stay intact, and confirm that the revised film exports successfully.
5. Once that works, try a second screenplay with one returning actor and a new role. Verify that only the chosen appearance and voice carry over.

If a stage needs manual repair, record what information was missing at that handoff. Fix that gap before expanding the shared library.

## Source PDFs

- *Lonecat's Pro Grade Voice Studio (MiniMax H3)*, pp. 2–4. Voice design, dialogue and version-specific editing features.
- *Lonecat's RefMod Maker*, pp. 2–3. Turnarounds, voice selection, reference labels and matching angles.
- *Luisacaotica / ComfyUI-MiniMaxH3Mod*, pp. 3–9. Reference modes, inspection, budgets and audio handling.
- *RefMods, FL2VA vs REF2VA & What You're Doing Wrong*, pp. 2–8 and 13–15. Test settings, comparisons and prompting observations.
