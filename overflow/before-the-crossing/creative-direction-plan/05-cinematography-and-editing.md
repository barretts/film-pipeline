# 5 · Film one performance from many positions

[Plan](README.md) / [Acting](04-cast-and-performance.md) / [Next · Review and taste](06-review-and-taste.md)

**Deliverable.** The director can stage a deliberate long take, an over-the-shoulder conversation, a discovery in the foreground or a mid-line reaction. Realized camera paths, framing and cuts are visible and editable in Blender. Actors and objects continue moving on their own clock.

## 5.1 · Define the visual language of this scene

Ask for a point of view, an opening relationship, one choice to reserve for a change in the story and the feeling of the final image. Use a few principles, such as “stay outside their intimacy until someone lies” or “let action lead the camera”. Protect a writer's explicit framing. Establish a baseline lens family and vary distance when the viewer's relationship to a person changes.

Consider at least two **plans** for a pivotal exchange. An observer might keep both people in the same frame and let them move through it. A more subjective plan might move from a shared master to singles and hold the listener after the reveal. Each plan should have at least one moment where it intentionally refrains from cutting.

## 5.2 · Expand the camera's actual controls

| Control | Proposed representation | Test |
| --- | --- | --- |
| Placement | World-space eye and aim point, or a relative anchor plus offsets in the named anchor's basis | Turn a diagonal counter and confirm that attached cameras rotate predictably. A world-locked camera remains fixed. |
| Lens and gate | Focal length in mm, sensor fit, sensor dimensions, portrait crop, shift and clipping | Reproject the eyes in Blender. Match normalized coordinates after delivery cropping. |
| Composition | Subject, perspective, intended headroom/look room, foreground identity and optional secondary point | Require a clean speaking mouth past the correct listener's shoulder. |
| Focus | Named target or distance, depth-of-field strength and scheduled target change | A focus pull reveals the clue. Omit blur from diagnostic passes. |
| Motion | Static, follow, reveal, lateral move, motivated push or editable path. World keyframes, timing, easing, target and lead | Check velocities, acceleration, horizon, end settle, collisions and target lag. |
| Editorial intent | Required recognition moment, allowed reveal interval, sound bridge, preferred hold and candidate cut window | Scrub exact incoming and outgoing frames with the continuous audio. |

Use existing names as shortcuts to fully described cameras. Preserve old projects and their interpretation of `overhead` or `high-angle`. A true vertical overhead, a deliberate symmetrical composition or a gaze into the lens can be available when supported and requested. Record the actual optical axis. Do not infer the finished angle from the preset name.

Start by sampling roughly 24–85 mm with the actual recorded sensor setting. Allow other focal lengths when the shot calls for them. Hold the lens and move the camera to change perspective. Hold position and change focal length to test framing. Watch for facial distortion, oversize hands and a shelf that disappears at the wrong end of a push. Offer numeric and direct Blender control outside the automatic search range.

## 5.3 · Block and select as a sequence

1. Solve and bake the shared performance first. Give clips stable time intervals and named gestures. A cut may be inside a single movement. A long take may span several actions.
2. Establish the line of action from the people or from the direction of travel. Project each gaze target into every candidate. For a reverse, confirm the pair really looks toward one another from the current actor transforms. If actors move across the line, show the crossing, bridge on a clear neutral angle or deliberately establish the new geography.
3. Propose a small pool of setups around the line. Start with the existing solution, then vary shoulder side, height, foreground, distance and target. Check camera radius and props along the entire path. Never move a counter out of the way for a single lens. A removable set wall requires explicit visibility and a projected check for missing reflections and openings.
4. Compare the useful candidates using [the audition](02-camera-audition.md). Score the outgoing and incoming frames together. Penalize an unintended position jump, repeated near-identical cut, direction reversal, premature reveal or missing reaction. Moving from a wide to a single can keep the same eye position in the portrait frame. A continuous hold has zero cut penalty.
5. Keep the best few partial sequences and evaluate the whole short scene before locking cuts. For example, retain three alternatives at each junction and consider all legal transitions to the next moment. Compare the best two **moving edits** with sound. If the first scene is long, carry screen positions, dramatic focus and recurring setup IDs across batches.
6. Reuse an established angle when a change in performance is the point. Varying a camera for variety alone earns no reward. The director may propose a new piece of blocking where movement would communicate more. Treat that as a separate performance revision with its own route and contact checks.

## 5.4 · Decouple events from cuts without losing timing

Today [production_plan.shot](../TakeFive/takefive/production_plan.py) creates a shot from an interval and [production_stage.py](../TakeFive/steering/production_stage.py) binds interval data to that shot. Introduce a separate list of view ranges over a master performance. Begin with a one-to-one adapter that produces the same guides as today. Then allow one split interval, then merge two intervals into a continuous master.

Use scene frame zero and exclusive ends. Keep dry audio and cue positions in samples. At the existing 24 fps and 48 kHz each frame spans 2,000 samples. For a cut at frame 188, the outgoing view ends at frame 187 and the incoming view starts at 188. Evaluate body, prop, door and gaze from absolute time. Preserve original interval progress on both sides. Never resample a whole pickup from zero after a split.

Several consumers need coordinated changes. Replace assumptions about one interval per shot in production casting, contact preparation, sound scheduling, Blender baking, stage edits and review. A span crossing two events collects both actions and the union of relevant visible items. A split references the original line and audio segment. It does not synthesize it twice. Preserve old shot aliases for saved projects. Reject an ambiguous alias with a precise choice of child spans.

## 5.5 · Cut on thought and sound

For Afterimage, try a cut to Theo as Mara finishes “last April.” Measure the actual onset of “last” in [story_audio.py](../TakeFive/takefive/story_audio.py). Keep her recorded phrase uninterrupted. Theo listens through the tail, then takes his own breath. Compare holding Mara through the whole line. Use the same voice and volume for both. Do not force a reaction cut on the store's short routine reply.

For the scan, the beep belongs to alignment. For payment, confirmation follows the near pass. On the exit, the second bell comes from the same moving door. Carry appropriate room tone under the cut. Test the audible event against the staged frame and final film separately.

Use [handles.py](../TakeFive/takefive/handles.py) for available retained head or tail footage. Confirm the extra frames actually contain usable performance. Cloned model padding cannot substitute for a reaction. If a requested shift exceeds available footage, report which shot, side and frame count are missing before generation. A J-cut may introduce offscreen audio early only where the script, timing and correct visible mouth allow it.

## Exit

A continuous carry looks unbroken across an insert. Opposing faces and landmarks agree. The listener reacts to the right word without speaking it. A saved camera path survives reopening. The hold wins at least one deliberately designed control. The system preserves dialogue samples and cue positions when only coverage changes. Keep the current one-view-per-interval adapter available until split and merged views pass the full downstream test.
