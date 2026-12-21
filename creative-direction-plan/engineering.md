# Implementation map and durable decisions

[Plan](README.md) / [Work packages](work-packages.md) / [Illustrative data](examples/decision.json)

All new modules and record names here are proposals. Keep this a small addition to the existing pipeline. A phase can start as functions in an existing module. No new service, database or autonomous agent framework is needed.

## 1 · Integrate at the right time

The [editable launcher](../TakeFive/generation/editable.py) sets up the project and calls [episodes.produce](../TakeFive/generation/episodes.py) through `run`. It currently derives an episode key and folder **before** the final `write_performances`, `blocking.stage_plan` and `blocking.render` calls. Inserting a stochastic camera choice after that key risks two different movies with the same identity. Code that loads the saved project also needs the chosen camera. Resolve both concerns deliberately.

**First experiment.** Run the [read-only audition](02-camera-audition.md) against an immutable completed rehearsal. Put every proposal and comparison under a separate proposed `work/direction-trials/<input-digest>/`. Never write trial views into `blocking/` or overwrite a finished revision. Promote exactly one verified camera through a scoped edit in a test production.

**Automatic path after that proof.** Factor only the preparation needed for a shot audition into a resumable planning step.

1. Load the selected predecessor and locks. Parse prose and quoted spans, bind performers, inventory capabilities, gather a scene brief and establish event order using [production_plan.py](../TakeFive/takefive/production_plan.py). Keep [production_director.py](../TakeFive/takefive/production_director.py) as the model boundary.
2. Build a **planning identity** from the source and predecessor hashes, provider/model and template versions, applicable skill excerpts, creative settings, room or sketch receipt, user selections, seed and effective implementation versions. Exclude timestamps, output paths, scores and descriptive reasons from media identity. A changed spending limit can resume an interrupted attempt without changing the art.
3. Use [story_audio.py](../TakeFive/takefive/story_audio.py) to materialize the actual recording schedule in staging. Reuse its dry-voice cache. Validate any supplied performance and word alignment. The planning profile is an estimate. An imported recording or an L-cut can change final time ranges.
4. Build the continuous performance with [production_stage.py](../TakeFive/steering/production_stage.py). Evaluate the same poses in Blender used for final production. Generate observations and proposed cameras. Avoid nested acquisition of the project's GPU lock. Finish a text-model session before launching a vision session on the same constrained machine.
5. Choose view ranges. Recompute only the affected timing and camera samples if the selected edit changes coverage. Freeze the underlying performance clock. Where an edit actually changes performance, create a new performance version first. Limit the timing reconciliation to one extra pass in the pilot. If it cannot agree, use the earlier verified schedule.
6. Validate and atomically save the approved **selection record** in the work area. Lock by planning identity for concurrent launches. Keep the model receipts alongside it. On a repeated launch validate required hashes and reuse the record before contacting a model. An explicit new interpretation uses its own seed or decision revision.
7. Include the selected semantic data and implementation signature in the ordinary **render identity**. Materialize the selected direction, stage, timing, camera and media inputs under a new immutable revision. Copy or reuse verified staged audio. Assert identical frame counts and performance fingerprints. A cached planning choice must not be inferred from display order or a mutable pointer.
8. Render using the normal code path. If preflight substitutes a camera, record the realized change. Re-enter selection with that concrete fallback and finalize a new identity before accepting changed media. Cap attempts and compare against the approved composition. No invisible replacement of a locked shot.
9. Publish through [projects.create or accept](../TakeFive/takefive/projects.py). Never add unowned scratch files to the replaceable working folder. Leave trial sheets in work and copy final evidence into the renderer revision so it survives cleanup. Studio can reference that revision.

`--through plan` should remain an inexpensive text/geometry stop. Mark camera choices provisional until actual images are evaluated. `--through guides` owns the first visual decisions. Resuming a plan loads its saved brief and runs only pending steps. A completed guide or movie reuses its recorded decision unless the writer explicitly requests a change. A forecast must not hide new generation, cloud calls or a wholesale director rerun.

## 2 · Record the smallest useful state

| Proposed record | Required content | Current place to connect |
| --- | --- | --- |
| Scene intent | Version, source IDs, desired viewer understanding, surprises to withhold, viewpoint, style, explicit choices and allowed alternatives | `production.json` near cast and actions |
| Set and cast versions | Room ID, layout inputs, local axes, fixtures, surfaces, dressing, light, asset and rig revisions, actor and outfit intervals | `continuity.json`, existing actor library and staged world |
| Performance | Stable event IDs, time range, actor/prop transforms, contacts and gaze/gesture targets. Hash baked implementation and sampled evidence separately | `blocking.json` plus evaluated stage |
| Camera choice | Setup ID, basis, transform or keys, target, sensor, lens, focus, occlusion policy and crop | `director.json`, `blocking.json` and camera markers |
| View span | Unique span ID, source intervals with ranges, absolute half-open frame range, camera ID, visible roles, foreground and sound bridge | Ordered shot adapter and `render.json` |
| Audition evidence | Input fingerprints, candidate IDs, image references, objective failures, observed tradeoffs, winner, cost, locks and review status | Proposed `direction-review.json` in renderer revision |
| Actual delivery | Camera and guide identity, selected photo indices, actual graph mode, audio samples, crop and handles, attempts and output checksums | Existing `motion.json`, `take-selection.json`, `handles.json` and `run.json` |

Use additive schema versions with legacy readers. Avoid writing the same authoritative value in three places. Designate the saved selection as authoritative for choices and the evaluated stage as evidence of what actually happened. Refuse to certify them when they disagree. Distinguish automatic, user, inherited and fallback sources.

### Coordinate and time conventions

Use metres, documented scene axes, local +Z up and explicit handedness. Store world-to-camera convention, local forward vector and normalized screen convention. Convert once at the boundary. For a Blender normalized point with Y up, a displayed image point with top-left origin needs `1 - y`, followed by the recorded crop and scaling. Never compare a camera-space depth to a screen coordinate. Reject points behind the lens.

Use stable source quotation and action IDs plus occurrence numbers to distinguish repeated lines. A section or beat may map to several spans. For each span preserve source frame offsets, audio sample interval, shot-local trimming, guide padding and final film time. A child view beginning at event frame 29 starts with the actual pose at 29. Review and UI seeking follow the published timing after a slip.

The [JSON example](examples/decision.json) is simulated, deliberately small and unsuitable as input to today's launcher. A persisted production also needs full source hashes, resolved transforms for moving cameras and consistent revision identifiers. Validate finite numbers, limits, distinct IDs, referential integrity, allowed cadence, no unintentional time gaps, no duplicated samples and paths relative to the owning evidence directory.

## 3 · Connect controls to existing consumers

| Current source | Proposed responsibility |
| --- | --- |
| [production_director](../TakeFive/takefive/production_director.py), [local_direction](../TakeFive/takefive/local_direction.py), [OpenRouter adapter](../TakeFive/steering/openrouter_client.py) | Approved prompts, structured choices, receipts, local and authorized remote parity. New visual review calls can share a single budget even when the original text session has ended. |
| [floorplan](../TakeFive/takefive/floorplan.py), [choreography](../TakeFive/takefive/choreography.py), [physical sets](../TakeFive/steering/physical_sets.py) | Same geometry from sketch to staged landmarks and paths. Candidate cameras cannot edit fixture transforms. |
| [acting](../TakeFive/takefive/acting.py), [production Blender](../TakeFive/steering/production_blender.py), [stage edits](../TakeFive/takefive/stage_edits.py) | Absolute event sampling, rig binding and explicit performance overrides. A shot that shows one person may still need the other actor in the world. |
| [sightlines](../TakeFive/takefive/sightlines.py), [episode rendering](../TakeFive/steering/episode.py), [guide bundle](../TakeFive/steering/guide_bundle.py) | Candidate clearance, realized-camera checks, same-time masks, views and contact evidence. Test camera bindings under animation. |
| [story pictures](../TakeFive/generation/story_pictures.py), [physical photos](../TakeFive/generation/physical_photos.py), [episode guides](../TakeFive/generation/episode_guides.py), [H3](../TakeFive/generation/h3.py) | Projections, visibility, photo recipes, guide conformance and effective generation mode. A camera label is insufficient evidence. |
| [project edits](../TakeFive/generation/project_edits.py), [Studio data](../TakeFive/takefive/studio_data.py), [Studio server](../TakeFive/generation/studio.py), [client](../TakeFive/generation/studio/studio.js) | One edit path for CLI and UI, stale-token guard, comparison, approval, save, project history and forecast. Preserve existing voice audition behavior. |
| [allowance](../TakeFive/takefive/allowance.py), [costs](../TakeFive/generation/render_cost.py), [reuse](../TakeFive/takefive/reuse.py), [handles](../TakeFive/takefive/handles.py) | Reserve before work, reconcile actual attempts, keep compatible takes, support edits without new synthesis. |

## 4 · Dependency and recovery rules

Track separate dependencies for intent, scene geography, actor rig, outfit, event performance, camera, visibility, photo, guide, motion, voice, mix and final edit. Use the current shot cache and dependency report. Hash a stage change broadly for safety, then establish actual per-view equivalence before skipping a dependent job.

| Edit | Recheck first | Keep when compatible |
| --- | --- | --- |
| Change an unused skill or preference | Only future affected decisions | All existing approvals and media |
| Choose an earlier angle | Lens, view, occlusion, projected people and adjacent cuts | Room, performance, dry sound, exact matching previous take |
| Change height or body | Reach, eyes, seated pose, silhouette, relevant contacts and cameras | Role, voice and unaffected cast |
| Move a shelf | Paths, opening and shadow visibility, reach and reflected views | Other rooms and verified unchanged views |
| Replace one recording | Duration, onsets, lips, bridges and visible action windows | Unchanged performance segments and any compatible retained footage |
| Change a gesture or grip | Actual affected time span, hand assignment, dependent object paths and next pose | Unseen unaffected angles and independent voices |
| Slip inside handles | Source head/tail, compatible timing, listener speech and edit | Motion, source photos and the continuous mix |
| Change music or lower thirds | Final mix or export | All picture generation and acting |

Rebuilding the entire `.blend` file can change bytes without changing a view. Compare evaluated results and actual downstream inputs. A geometry hash alone cannot prove equivalence when a light changed. If uncertain, state what needs checking. Use [the current edit tests](../docs/editable-production-checks.md#edit-tests) to compare forecasts and actual generated jobs.

For cancellation, reserve work before submission, persist each verified result independently and resume from the first incomplete dependency. Record discarded candidates and failed model calls in costs. Keep the previous published film accessible until replacement succeeds. A changed script, manual stage or concurrent edit during rendering must invalidate publication into that folder and preserve the completed revision for review.
