# TakeFive implementation plan

For new work start with the [editable production goal and build order](editable-production-plan.md) and [acceptance tests](editable-production-checks.md). They extend the original casting, dialogue and continuation work below. Use the current goal to resolve any difference in direction.

See the [current releases, checks and next steps](progress.md) and [writer’s guide](../TakeFive/WRITING.md) for the implemented workflow.

## Objective

Turn a text script into a shot-by-shot video script and a finished film through [Make-Film.cmd](../TakeFive/Make-Film.cmd). The filmmaker can start with an empty library, cast a familiar actor in a new role, or continue an existing film. Each path should work without hand-editing JSON, copying files or opening ComfyUI.

**Build longer films with cuts.** A scene can contain many shots. Each new camera angle starts from the chosen cast, wardrobe and current scene state. A continuous soundtrack carries dialogue across the edit. Only shots that need uninterrupted motion should depend on the previous segment's final frames.

## Procedure

### 1. Build casting into the text workflow

**First deliverable** — Make a short from plain text, save one performer and cast them under a different name in another short. Keep automatic casting as the default. Add commands to list actors, save a performer from a film and assign a saved version to a role.

| Record | What travels with it |
|---|---|
| Actor | Stable ID, version, neutral identity references and optional default voice. Keep source images and voice settings. |
| Role in a film | Character name, chosen actor version, voice override, wardrobe and appearance changes. |
| Scene and shot | Location, visible roles, current looks, props, speaker, exact words, action and camera direction. |

Separate identity from clothing in [director.py](../TakeFive/takefive/director.py). Resolve roles in [make_film.py](../TakeFive/generation/make_film.py) before recording or generating frames. Save the selected files and versions with the film. Include casting in the film reuse check so changing an actor cannot return an old MP4.

Start with a neutral portrait and derive a costume reference from it. Feed the same performer into [opening frames](../TakeFive/generation/story_pictures.py) and final footage. Add side or back views where a turn exposes identity drift. Keep voice selection independent, starting with the two installed Piper voices.

**Pass when** the actor looks and sounds consistent across cuts and in a second film with a new role, outfit and location. An update to the library leaves the first film's selected references intact.

### 2. Direct the shots around one recorded performance

Use the generated video script for both automatic and Blender-guided shots. Keep stable role, shot and line IDs. Replace the current one-quoted-turn-per-shot restriction with a timed list of lines. One shot can contain several lines and one line can cross a cut.

- Extend [story_audio.py](../TakeFive/takefive/story_audio.py) to keep each recording's speaker, words, delivery, start and measured length. Allow an expressive recording to replace a synthesized line. Derive clean lip-sync guides only for visible speakers. Keep radio effects and offscreen speech in the master mix.
- Keep the current [H3 audio sync](../TakeFive/generation/h3.py). For precise movement, give [directed_video.py](../TakeFive/generation/directed_video.py) the same timing and cast alongside its Blender guide. Check guide duration before rendering.
- Let the filmmaker optionally stop to review the cast, performances and shot inputs. Otherwise, continue to [assembly](../TakeFive/takefive/finishing.py).

**First continuity test** — A clerk begins a sentence. Cut to a passenger listening as the line finishes. Cut to the ticket changing hands, then show the passenger holding it on the platform in the next scene. Generate this from a new script with no saved cast.

**Pass when** the sentence plays once without a gap, the listener stays silent, both actors retain their appearance and the passenger still has the ticket after the scene change.

### 3. Extend an existing film scene by scene

Add a continuation command that takes a saved film and new text. Carry over the cast, costumes, locations, prop ownership and last selected takes. For a new film reusing an actor, bring over only the requested identity and voice.

Plan the new scene in a separate batch, initially within the existing 16-shot limit per planner call. Append it to the film timeline with unique IDs. Use a fresh opening frame for each cut, informed by the preceding action. Review the outgoing and incoming frames together where continuity matters.

Save a new edit. Reuse shots whose actual inputs match, including cast references, timing, motion and audio guides. Rebuild the soundtrack and export from selected takes.

**Pass when** appending a scene leaves previous take hashes unchanged. Change one line and one costume separately. Report which shots need rerendering and why. A timing change can affect adjacent shots. Interrupt and resume once to confirm that completed work survives.

### Optional experiment — hold one shot past a normal generation

Lonecat describes a 47-second performance made from seven segments. Each continuation uses the preceding frames for motion and about a second of the first segment's picture and sound for identity. The author suggests roughly 13–15 segments before noticeable drift. The comparison used different seeds, so this is a rough observation. It places no limit on edited film length.

After the core workflow passes, compare two 20–30 second monologues using the same recording, seeds and pause boundaries. Both continue the previous motion. Give only one the first-segment reference. Trim overlap and model padding, then play the original recording once. Compare the face, color, movement and sync at each join. Try 45–60 seconds only if the extra reference helps. Use a planned reaction shot or insert when a cut tells the story better.

## Stopping Conditions

Keep the last good edit. Flag missing cast versions, dropped references or mismatched guide lengths before GPU work. For a defective take, allow one replacement after changing a specific input. If it still fails, stop that shot for review and preserve the others. A failed continuous-take experiment does not block the edited film.

## Procedure Risks

A costume reference can change the face. A cut can hide accumulating drift but expose a changed prop or eyeline. Compare the actual frames on both sides of the cut with the saved cast and scene state. Start with native references and REF2VA. Defer RefMod packaging, renderer changes, dubbing and a studio UI until a demonstrated problem warrants them.

## Evaluation

For each milestone, retain the script, resolved cast, timed shot list, selected takes, reuse report and playable export. Check hashes, frame counts and audio timing automatically. Review likeness, acting and continuity in playback. The [25-second film](../TakeFive/output/text-films/snow-25deed3219ce/film.mp4) and [approved wardrobe change](handoff/sol.md#green-suit-test) are separate baselines. The integrated tests above are proposed work.

See the [H3 feature breakdown](script-to-video.md) and Lonecat's *Big Acting, Long Videos, High Quality on a Potato* (pp. 2–7) and *H3 Lip Sync Long Movie on a Potato* (pp. 2–4) for the long-take method and its reported limits.
