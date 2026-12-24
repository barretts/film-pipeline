# DeepSeek directs Blender, TakeFive produces the film

**Partially implemented.** This revises the direction in [PLAN.md](PLAN.md). The photographic reference connection has had one preview. Full production integration remains open.

### Current guide settings

Material colors separate overlapping forms throughout the Blender guide. FLUX starts from the corresponding colored Blender frame at each endpoint and retains the photographic references for appearance. Both cache keys changed to preserve the earlier preview separately. Visual verification is pending.

### Earlier Last Gear preview, 2026-12-21

Blender owns camera, composition and movement. TakeFive's photographs own appearance. This trial used neutral guides, existing episode portrait, wardrobe, location and prop recipes, and fresh noise for both endpoints. The camera match was **not acceptable**.

From the TakeFive directory, the preview command was

```powershell
./Make-Film.cmd examples/floodline/last-gear.txt --blend ../inbox/deepseek_jungle_chase/jungle_jeep_allosaurus_guide.blend --blender 'F:\ue\Blender 5.2\blender.exe' --preview
```

Output in `work/direct-guide/film-51cb6118502dc179/film.mp4`. The 192-frame edit and native H3 audio last eight seconds. The seven photographic assets persisted across shots. The opening lost the aerial angle and duplicated the driver. Lena appears outside the Jeep in the final shot. The next investigation should compare projected screen positions with the old episode layout conditioning before another render. Preserve the existing preview.

This trial used a marked screenplay with one beat per cut. Free prose currently gets a shared scene photograph. Automatic role and cut binding for arbitrary scripts, dialogue preparation on the direct path and full project editing remain open.

## Objective

Give TakeFive a multiline script and get an editable, watchable first cut through one production path. DeepSeek has full creative control of the Blender scene, including the world, performances, movement, camera work and cuts. TakeFive carries the cast, wardrobe, location, props, voices and sound through to a realistic film. The writer can revise any stage afterward.

**Script → DeepSeek → editable Blender animation → existing TakeFive production → film**

Use `a857f97` to recover the useful production connections. At `ab35863`, fresh scripts go through `generation/direct_guide_video.py`, which sets an empty cast, uses guide images without the persistent reference stack and defaults to silence. Saved projects still reach the richer workflow in `generation/episodes.py`. Reunite those paths at episode preparation. Keep the working DeepSeek authoring and camera export.

## Procedure

Paths below are relative to `TakeFive/`. Each phase leaves a usable artifact for the next. Keep the current launchers working until the shared path is ready.

### 1. Build the director prompt from the writer’s script

**TakeFive prepares context.** Start in `generation/direct_guide.py` and reuse the casting and previous-episode lookup in `generation/episodes.py` and `generation/editable.py`.

The current request already accepts the entire UTF-8 file as its user message. Preserve it verbatim, including multiline dialogue, notes and deliberate changes. Keep the Blender execution instructions separate. Add relevant project context dynamically when available.

For example, a writer could supply this entire file.

> Pump Four, late afternoon. Vertical, intimate, slightly off-axis.
>
> Elena is wearing yesterday’s denim jacket. Marcus is behind the counter.
> She puts the cold can upright beside the terminal. He scans it.
>
> MARCUS — This and the gas?
> Cut to Elena before he finishes. She’s already reaching for her card.
> ELENA — Yeah, thanks.
>
> She taps the card. A beep. The doorbell rings as she leaves.

Plain prose and a one-line idea are equally valid. No required headings, keywords or shot taxonomy. Supply relevant actor and wardrobe IDs, voice assignments, previous continuity, prop appearances and any writer-provided layout notes. Keep asset suggestions optional. Explicit story changes take precedence over inherited state. Keep local media and credentials out of the text request.

**Ready when** a local prompt preview shows the full script, relevant context and technical instructions separately. Changing the script changes the request without editing code. A standalone jungle chase needs no pre-existing library entries.

### 2. Let DeepSeek author the whole animation

**DeepSeek directs once.** Keep the existing Blender Python response and local build. Ask it to attach production information to the scene it creates using Blender custom properties and camera markers. Reuse `generation/build_direct_guide.py` and `steering/direct_guide_scene.py` where possible.

- Bind recurring people, locations and hero props to stable IDs. A parent object or collection can identify a character built from many meshes. Scenery needs no exhaustive inventory.
- Identify dialogue by speaker and source line, including a cue for any intended mid-line cut, offscreen delivery or sound effect. Keep identity separate from visibility. Marcus can still be speaking while Elena is on screen.
- Leave geometry, rigging, actions, camera placement, motion and cuts to DeepSeek. Library assets are helpers. Outdoor worlds, invented props and original animation remain valid.

**Ready when** the saved `.blend` can be reopened and its actual camera timeline and production bindings read locally. Keep the original reply and build output. No second model gets to restage the scene.

### 3. Feed the authored scene into episode production

**TakeFive reads the animation.** Extend `steering/export_direct_guide_scene.py` and `generation/export_direct_guide.py` to export shot ranges, sampled camera view, visible identities, projected positions, first and last frames and motion clips from the same timeline. Respect edits made in Blender.

Use `generation/direct_production.py` to translate this information into the existing episode plan and guide inputs. Recover the useful continuity and shot-record assembly from the old `takefive/production_plan.py` selectively. In `generation/episodes.py` and `steering/episode.py`, let an authored stage supply the data previously produced by `stage_plan()` and `blocking.render()`. Avoid generating a second stage, assigning reverse angles or substituting cameras.

Reuse the existing production steps in order.

1. Resolve cast, views, wardrobe, voices and prior state through `takefive/casting.py`. Preserve the distinction between a recurring actor and the role or outfit in this episode.
2. Use `takefive/story_audio.py` and `write_performances()` for dialogue, recordings, effects and the mix. Reuse `across_cut` and word-boundary timing for speech spanning a reaction shot. Speech handles provide render padding. Keep one continuous utterance across the cut.
3. Use `episode_recipes()`, `match_blocking()`, `dress()` and prop photos for realistic start and end imagery. Carry the same face, outfit, set and object references across angles. Use Blender projections for composition and eyelines. Adapt `generation/story_pictures.py`, `generation/physical_photos.py` or `takefive/prop_photos.py` only where they require the former room representation.
4. Pass the motion clips through `generation/episode_guides.py` and the existing per-shot camera WAVs into `generation/h3.py` for native lip sync. Keep the established assembly, take selection and continuity output.

**Ready when** a prepared dialogue shot and its reverse show the expected reference files, synchronized guide lengths, speaker audio and changing camera views. Check the actual planned inputs before spending GPU time.

### 4. Restore normal creation and editing

**TakeFive publishes the project.** Reconnect `generation/make_film.py`, `generation/episode_start.py` and `generation/editable.py` to the shared production path. Restore fresh-project creation and continuation using `takefive/projects.py`. Connect Studio through `generation/studio.py`, `generation/studio/index.html` and `generation/studio/studio.js` as needed.

Preserve source text, editable `stage.blend`, rehearsal, shot settings and finished film. In `generation/project_edits.py`, reopen the authored stage even when its file is unchanged. Let users replace actors, voices, prompts or camera animation and regenerate affected shots. Reuse unaffected takes. Running the director again creates a new cut by default, with explicit overwrite available.

**Ready when** CLI and Studio open the same editable project, a saved cut remains usable and the existing change forecast identifies affected shots. Retire the separate `direct_guide_video.py` renderer once the shared route passes the film review.

## Stopping Conditions

- This document stops at review. No implementation, paid request or render is authorized by the plan.
- During implementation follow [the project limits](../../AGENTS.md). Work in bounded milestones. Reuse saved responses and stages. No automatic paid retries, alternate takes or hand repairs.
- If an essential binding is missing or speech cannot fit even with the intended overlap, report the specific role, line or frame range. Preserve the stage and stop before an expensive unusable render. Unfamiliar scenery and creative choices are valid.
- For an authorized preview, stop after the first completed render and report the file, elapsed time, cost and visible defects. Further changes require a separate request.

## Procedure Risks

| Risk | Response |
|---|---|
| The old planner quietly takes camera control again | Compare exported cuts and views against the reopened Blender timeline. Keep old room, action and coverage selection out of fresh direction. |
| Audio scheduling moves a camera cut | Compare measured speech with the authored timeline. Use existing overlap support. Flag unresolved mismatches before rendering. |
| Familiar assets disappear during translation | Inspect actual photo references and H3 audio inputs. An empty cast is legitimate for an empty room. A recurring visible character needs its intended look. |
| An edit reuses stale media | Include the relevant stage, reference and audio changes in existing reuse decisions. Preserve the original cut. |

## Evaluation

**Baseline** — [Pump Four, episode 1, cut 07](../../TakeFive/Projects/pump-four-store/e01/cut-07/TakeFive.json), revision `e0b4f27f934865ed`, seed 4101, native lip sync. Keep it untouched. Compare its [script](../../TakeFive/Projects/pump-four-store/e01/cut-07/source.txt), [stage](../../TakeFive/Projects/pump-four-store/e01/cut-07/stage.blend) and [film](../../TakeFive/Projects/pump-four-store/e01/cut-07/film.mp4) with a separate fresh production.

1. **Local comparison first.** Inspect the saved Pump Four reference stack and the existing DeepSeek jungle chase camera export. The chase demonstrates creative freedom. Pump Four supplies the production-quality comparison.
2. **First authorized film.** Run the Pump Four script through the normal fresh-script workflow at preview resolution. Compare Elena and Marcus, clothing, store geography, can, scanner, card and terminal across cuts. Watch for realistic faces, eye contact, object handling, stable backgrounds, intelligible voices, native lip sync and sound cues. Compare framing against the new Blender guide. Allow different creative coverage from Cut 07.
3. **Editing and continuation.** On a separate copy, inspect the forecast for one camera or voice change. Verify previous-episode context carries the same identities into the next script. Where the baseline lacks a mid-line cut, use the example above for a separate authorized check.

Success means a writer can supply a script, watch a coherent first cut and revise individual choices without an assistant repairing intermediate files. A successful Blender build alone proves only the directing step.
