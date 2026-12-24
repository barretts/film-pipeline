# 2 · Let the director see its options

[Plan](README.md) / [Brief](01-director-and-skills.md) / [Next · Production design](03-production-design.md)

**First useful implementation.** Use one shot, one existing voiced stage, the current characters and no new diffusion work. Show the clerk asking “This and the gas?” in context. Keep the original angle available. See whether viewing alternative angles produces a better decision than the current text-only selection.

## 2.1 · Implement an isolated audition

1. Read a verified revision from [phase 0](00-baseline.md). Resolve the selected beat through `beat_id` and `interval`. Never assume the clerk is always shot five.
2. Freeze stage file hash, frame rate, scene frame range, neighboring cuts, scene/view settings, world transforms, materials, rig data, object visibility, door swing, voices, edit clock and sound cue samples. Work on a temporary copy in a single headless Blender process. Disable automatic script execution for imported files. Only the trusted exporter may create cameras.
3. In a proposed `steering/audition.py`, sample the **evaluated** actor eyes, mouth, shoulder edges, checkout plane and can at equivalent frames. Include the original camera exactly as evaluated. Its projection is the control.
4. Obtain up to two alternatives in the first experiment. Expand to six only after a measured benefit. Use the current camera solver to seed them, then vary the observation point in room coordinates. A candidate describes visible subject, foreground, intended revelation, projected position, lens, height and what must stay clear.
5. Assign each choice a short anonymous ID. Store the actual transform and camera intrinsics. A free-text description cannot count as a camera. Validate on the saved scene, including manual Blender changes.
6. Render three or four cheap images per viable camera at the same instants in the same light. Include the adjacent shots in a shared context strip. Ask a local vision model to report the visible differences. Use the ordinary text director to choose among legal IDs from that evidence and the creative brief. An all-local model can do both if it supports the required image input.
7. Write a contact sheet and a comparison movie of the two best candidates. In this first experiment make a report only. The published stage and film must remain byte-identical.

## 2.2 · Compare shots that tell different stories

| Candidate | Intention | What the lens should see | Why it could lose |
| --- | --- | --- | --- |
| Existing choice | Honest control | Exactly the current camera, including any fallback | A comprehensible but disconnected face |
| Shared transaction | The question is a routine check between two people | Camera just behind the customer's near shoulder. Thin edge of sleeve, clerk beyond, can below the face | Shoulder hides the mouth or the angle suggests they stand on the same side |
| Clerk's glance | We catch the question forming | Off-axis medium close-up along the work surface. The clerk's eyes travel from the can to the customer | The can is too low or his gaze lands at the lens |

If the control already matches one proposal, replace the duplicate with a two-shot down the diagonal counter. Use a temporary trial camera and keep the same spoken line. Record whether the delivery path can support a second face. Do not promise that setup in the film until the multi-face test passes.

A meaningful alternative changes the visible relationship, depth, reveal timing or subject hierarchy. A two-millimetre lens change from the same optical center seldom provides that comparison. A repetitive line can deliberately reuse an angle if the changed expression is the point.

## 2.3 · Measure, then look

**Geometry checks.** Use the final portrait crop and camera projection. Ray-test towards both eyes, mouth center, intended contact and hand, using multiple points on important silhouettes. Verify the camera does not intersect geometry on the path, the foreground belongs to the listener and the screen direction agrees with the established line. Confirm the intended world-space owner and landmark are actually visible when required. Record occluder ID and first failing frame. A glass pane and an opaque wall require different treatment.

**Temporal checks.** For a spoken line sample before onset, during an audible vowel, the change of attention and release. For a hand action sample approach, contact, withdrawal and result. Evaluate cheap geometric checks at every active frame or with adaptive subdivision around crossings. Three attractive frames alone cannot rule out an obstruction between them.

**Visual checks.** The local observer sees only actual images and anonymous labels in the first pass. Ask who dominates, where they look, what the hand did, which shape competes with the face and what changed. Allow “unclear”. Then give the text director the observations, the previous and next beat, hard constraints and the intended effect. Request one pick, one visible reason and a possible weakness. Reverse the display order in a test. A choice that always prefers the first tile needs investigation.

**A shot can be intentionally partial.** Check a visible mouth only when the edit relies on visible speech. A reaction cut may intentionally leave the speaker off camera. A foreground shelf may conceal the drink until the hand reveals it. Require evidence over the correct time interval.

## 2.4 · Keep the chosen view reproducible

Within Blender, changing `scene.camera` alone may lose to an animated marker when the frame changes. Set the evaluation time, override the camera binding for this render on a private scene, and read back the active camera ID. Snapshot and restore any timed wall visibility. [The current camera builder](../TakeFive/steering/production_blender.py) can hide scenery behind the camera. Never let one candidate's hidden wall improve another candidate's score.

Store sensor fit, image dimensions, pixel aspect, shift, clipping, projection, world transform, focus, frame mapping and evaluated visibility with each selection. When promoted, replay on a clean copy using the ordinary guide builder. Compare projected landmarks to the selected preview at the same resolution. Investigate any systematic difference. The camera that won must be the camera used.

## 2.5 · Integrate only after a fair comparison

- **Pass A.** Display candidates to the writer with no automatic replacement. Run blind comparison against the control.
- **Pass B.** Select automatically for one unprotected setup. Promote into the saved direction and Blender stage before generating source photos. If framing repair subsequently changes this camera, revalidate the realized result and record the substitution.
- **Pass C.** Repeat on a high-angle tap and an emotionally restrained reaction. Evaluate camera gains separately from new acting and new set assets.
- **Exit.** A fixture that hides the mouth is rejected with frame evidence. A clearly stronger alternative can win. A superior control can also win. No actor, object, dialogue timing or prior take has changed. The replay reproduces the winning composition. Expand only if a person watching the cut can identify the improvement.
- **Fallback.** If every alternative fails, retain the verified original. If the original also fails, flag the exact beat for the bounded repair path in [phase 6](06-review-and-taste.md). A local vision outage falls back to geometry and an explicitly unreviewed selection.
