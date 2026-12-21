# 0 · Prove what is on screen today

[Plan](README.md) / [Next · Creative brief](01-director-and-skills.md)

**Question.** Can a different directorial choice tell the same story better, with the same actor, room, sound and timing? Start at the counter in Pump Four. The clerk has just scanned a can. We need to understand who is asking a question and why the customer smiles.

## Trace the active path

These are observations from the inspected checkout. Record the implementation commit again at the start of development. The project has multiple paths into Blender.

| Decision | Current source | Consequence for the experiment |
| --- | --- | --- |
| How the agent thinks | [Director skill](../.agents/skills/takefive-director/SKILL.md) and [coverage reference](../.agents/skills/takefive-director/references/coverage.md) | Good instructions already describe goals, eyelines, opposing landmarks and the listener. These are instructions for the coding assistant. |
| How an editable story starts | [editable.py](../TakeFive/generation/editable.py) and [episodes.py](../TakeFive/generation/episodes.py) | A new editable run sets `production_director`. A saved production takes `plan_for` and uses its existing choices. Test both. |
| What the production model reads | [production_director.py](../TakeFive/takefive/production_director.py) | `Producer.ask` combines `GUIDANCE`, a task prompt, compact inputs and a response schema. The project skills are not automatically included. Changing only [scene-direction.md](../TakeFive/takefive/scene-direction.md) misses this path. |
| What it can select | [production_plan.py](../TakeFive/takefive/production_plan.py) | `coverage` constrains view, lens and hold. The inspected lens choices are 32, 38, 46 and 52 mm. One continuous shot covers each interval. `reaction_cuts` considers selected tails in longer exchanges. |
| What moves | [choreography.py](../TakeFive/takefive/choreography.py), [acting.py](../TakeFive/takefive/acting.py) and [production_stage.py](../TakeFive/steering/production_stage.py) | Chronological actions, holder state, route, shot timing, contacts and sightlines already exist. Preserve these. Investigate whether an acting note changes the sampled pose. |
| What an actor looks like | [blender_stage.py](../TakeFive/steering/blender_stage.py) and [production_blender.py](../TakeFive/steering/production_blender.py) | `build_rig` constructs a rigidly weighted proxy. `animate_actor` adds procedural poses, IK, speech and expressions. Changing the model's prose alone cannot supply articulated fingers. |
| How the shot becomes visible | [production_blender.py](../TakeFive/steering/production_blender.py) and [episode.py](../TakeFive/steering/episode.py) | `camera_pose` calculates actual positions. `verify_framing` can change coverage. The approved and realized camera must both be recorded. |
| What is already checked | [visual_review.py](../TakeFive/generation/visual_review.py), [physical_photos.py](../TakeFive/generation/physical_photos.py) and [review skill](../.agents/skills/takefive-review/SKILL.md) | Reuse cast, transfer and finished-picture evidence. Add comparative judgment before final guides and before expensive renders. |

## 0.1 · Freeze four controls

1. **Script alone.** Use [Pump Four](../TakeFive/examples/pump-four/01.txt). Save the unedited first run, including any failed choice. Keep the checklist out of the model input.
2. **Same story with the writer's room.** Use the [optional layout](../TakeFive/examples/pump-four/store.layout.json). Keep the script identical. Treat this as separate evidence for spatial control. Use this room for the first camera audition.
3. **Reaction.** Use [Afterimage 01](../TakeFive/examples/afterimage/01.txt). Keep the shot where Mara says she buried Daniel. Compare staying with Mara against seeing Theo understand. Preserve the exact selected performance.
4. **An unrelated physical problem.** The [library](../TakeFive/examples/overdue/01.txt) tests sitting, a book and stamp contact. It is a development fixture. Reserve at least one different room, action, tone and pair of names unseen until release testing.

Use a verified frozen revision if it already exists. Otherwise these are **current launcher commands for future baseline collection**, run in PowerShell from `TakeFive`. Use an unused test series name when the named one is already in use. These generate local work. They are not executed by this document.

~~~powershell
.\Make-Episode.cmd --editable .\examples\pump-four\01.txt --series direction-control --director-model local --preview --through guides
.\Make-Episode.cmd --editable .\examples\pump-four\01.txt --series direction-layout --director-model local --preview --floor-plan .\examples\pump-four\store.layout.json --through guides
.\Make-Episode.cmd --editable .\examples\afterimage\01.txt --series direction-dialogue --director-model local --preview --through guides
~~~

Record the exact printed folder and renderer revision. A changing `current.json` is insufficient. In another test folder, reopen the production and use `--project <folder> --render-changes --through guides` to verify unchanged replay. Use complete existing movies where available. Generate matched video pairs only after a rehearsal change earns testing.

## 0.2 · Save a shot before trying to improve it

- Fill the [run ledger](templates/run-ledger.md). Capture the command, project ID, source hash, seed, provider, model file or identifier, skill text actually sent, stage hash, lens, effective camera transform, target distance, frame range and recording hash. Record missing fields explicitly.
- Resolve the interval from `production.json` to `director.json` and `blocking.json`. Follow `blocking/timeline.json`, `blocking/guides.json`, opening and ending recipe, selected motion graph and exported time. Look for fallback or an endpoint that disappeared during conformance.
- Save low-resolution entry, action, contact or recognition, and exit views at matching times. Include the tails of both neighboring shots and the continuous audio in the moving comparison. Do one muted viewing and one with sound.
- Mark the first failure layer. A missing assignment needs direction work. A good assignment with a hidden object needs staging or a new camera. A good guide with a static hand in both photos needs the photo path. A correct pair followed by a reversed action needs the video path.
- Trace angle terminology end to end. The inspected stage accepts `high-angle` and older `overhead` values. An observed insert prompt branch tests only `overhead`. Recheck the live checkout and compare prompt intent with actual camera elevation. Confirm any discrepancy against the movie before changing code.

## 0.3 · Decide the comparison before seeing a winner

Pick one observable gain. For the question at checkout, viewers should see the clerk include the pump in the purchase and know whom he addresses. Failure includes hiding his mouth, turning the customer into the speaker or making the counter look like a second location. For the envelope, identify the first instant a viewer can tell who holds it.

Randomize A/B order and withhold explanatory labels. Ask for a free retelling before asking about technical quality. Use the [viewing card](templates/viewing-card.md). A beautiful image that changes the story fails. A tie is useful information.

## Exit

A second person can locate the exact controls and source of each decision without generating media. A same-input replay spends zero on generation. Record unknowns and keep going with the fixtures that are available. Baseline evidence belongs in the production work area, outside this plan and outside the writer's editable folder.
