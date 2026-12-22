# 4 · Give a digital actor something to play

[Plan](README.md) / [Design](03-production-design.md) / [Next · Cinematography](05-cinematography-and-editing.md)

**Deliverable.** The same actor can walk in, decide where to look, grasp an item, speak, listen and exit. A viewer can see an intention change even with the sound off. A writer can replace an actor or outfit while keeping the role, recording and dramatic timing.

## 4.1 · Establish a visual target before building a library

Choose two contrasting adult doubles. Compare today's proxy, a skinned rig with the same coarse poses, and that rig with a directed performance. Use the same side-lit wide, opposing shoulders, hand insert and slow turn. The first comparison isolates shape. The second isolates motion. Use the same color treatment and framing, then adjust the camera only in a separately labeled trial.

Aim for readable proportions and intentional styling. At 216 × 384 a distinct chin, neck, shoulder line, thumb and hand orientation can matter more than detailed skin texture. Close-ups deserve eyelids, brow movement, jaw, wrist roll and independent fingers. Keep a lightweight diagnostic representation for quick path and collision checks. Use the highest detail that pays for itself in the rehearsal or H3 comparison.

## 4.2 · Prepare an audited body and wardrobe kit

1. Inventory original or permitted meshes, clothes and moves already on the machine. Evaluate a small rigged base before sourcing more. Record creator, source, rights for the intended use, rig version, dependencies, unit scale, revision and test renders. Keep unsupported or ambiguous material out of a distributed library. Retain the current rig as a compatible fallback.
2. Define a role-neutral skeleton map for pelvis, spine, clavicles, neck, head, eyes, jaw, upper and lower limbs, wrists, finger chains, heels and toes. Normalize imported scale and rest pose once. [The existing rig](../TakeFive/steering/blender_stage.py) faces local +X. Record the basis conversion explicitly and test left against right.
3. Build a Blender adapter around [character, animate_actor and costume_changes](../TakeFive/steering/production_blender.py). Read a validated rig descriptor that maps mouth controls, bone names and shoulder anchors for each actor. Provide eye, lip, palm, elbow, toe and shoulder landmarks from the evaluated rig.
4. Separate **performer**, **role**, **outfit** and **performance**. Extend [casting.py](../TakeFive/takefive/casting.py) with an optional immutable body profile alongside face views. Keep voice separately selectable. Store outfit geometry, fitting profile, color, hem, sleeve, footwear and silhouettes by interval. A new role can use the performer with a different voice and history.
5. Create front, profile, back, high and low views plus a five-second bend, reach and walk test. Check deformation, skin poking through cloth, hair clipping, shoulder volume and continuity in the mirror-side views. Save a close hand view. Report unsupported features and identify any substitution.
6. Bind the profile to the actual cast card and stage in [production_stage.py](../TakeFive/steering/production_stage.py). A changed body height must alter eyelines and reach. A sleeve change must appear on a hand insert even when the face is absent. Keep wardrobe cues out of stable identity text where they would contradict a later costume.

## 4.3 · Build a small motion vocabulary with good transitions

| First motions | Controls the director should have | Failure to test |
| --- | --- | --- |
| Start, walk, curve, stop, pivot | Destination, speed, weight, lead foot, hand already occupied | Sliding feet, turning in place through a rack |
| Look, notice, withhold, reply | Target, eye lead, head lag, breath, intensity, recovery | Staring at camera or bobbing on every line |
| Reach, grip, lift, carry, set down, withdraw | Hand, grip type, wrist, contact frame, object orientation | Object jumps, grip changes, duplicate can |
| Push or pull door, release | Hinge, handle, leading side, occupancy, foot clearance | Arm stretching, door through the actor |
| Aim, scan, tap, stow | Emitter, target plane, contact zone, signal, free hand | Beam points backwards or a card becomes the reader |
| Sit, rise, shift, lean | Seat, pelvis depth, foot support, prop support | Floating, crossed knees inside table, resetting posture |

For each motion record start/end support, foot plants, occupied hands, contact markers, root displacement, direction, duration range and compatible transitions. Try a small set of authored clips first. Compare properly permitted motion capture where it improves body mechanics. Favor a few convincing movements over a large collection of unmapped clips.

**Solve in order.** Choose intent and marks, fit root travel, retarget the base clip, preserve planted feet, align pelvis and spine, solve reach with elbow guidance, add finger pose, layer gaze and facial performance, then bake stable keyframes. Place each clip on the shared timeline. Keep the source action, offsets and constraint targets editable. Permit bounded retiming around contacts. A camera cut alone must not restart a walk cycle or breath.

## 4.4 · Direct acting through events

Extend [acting.sample](../TakeFive/takefive/acting.py) to read a sparse, actor-specific performance track. Offer the model named actions with playable targets and time windows. The LLM chooses the motivation, who initiates, who notices, intensity and release. The solver determines joint transforms. Save intent and the resulting controls separately.

**Checkout.** The clerk's eyes move from the scanner to the customer just before “This”. His wrist settles. His eyebrows ask the question. She already has her card available, gives a small smile and answers. Leave her mouth at rest while he speaks. Keep the can on its support during payment. Give each action a start and release so no gesture repeats across the reverse.

**Afterimage.** On “I buried Daniel”, Theo is about to respond. His hand stills. His eyes stay on Mara through “last April”. He takes a breath before his own reply. A controlled stillness after motion is a visible change. A model that adds a smile to every generic reaction fails this example.

Use real word or audio landmarks when available. Otherwise bind to reliable line onset, end or a stable physical event. Avoid synthetic mouth motion on the listener. Preserve final native speech conditioning. The Blender mouth is a timing and face-orientation guide, with optional better visemes if a controlled comparison justifies them.

## 4.5 · Make contact verifiable

- Track **holder, support, hand, grip transform and object state** before, during and after each exchange. During a transfer allow a short overlap of physical contact while logical authority changes once. Animate in world space through the switch. Never duplicate the hero mesh to disguise a discontinuity.
- Use grasp families such as wrap, pinch, handle, edge and flat press. Compute reach from actual shoulder and limb lengths. Change the free stance first, adjust the approach next, then request replanning if the contact remains impossible. Lock hand choice when a sleeve, carried item or script demands it.
- Measure actual evaluated mesh and palm/contact offsets at full-weight grip. Test a static can, a thin card, a moving door and a resting envelope separately. Calibrate tolerances from known correct and visibly failed cases. A contactless near pass is valid where the story calls for one. The librarian's stamp must visibly hit the book.
- When the item leaves frame, preserve its world pose. On the next visible frame verify the same design, ownership and hand. Track hand availability so the card cannot be drawn with a hand already opening a door without a transition.

## Exit and recovery

Pass the two-body shelf and payment test, a seated reversal, one continuous carry through a cut and a silent listener reacting before a reply. Reopen the saved Blender stage and move a wrist or alter one performance key. The change survives and its dependent shots are named. Compare the best proxy and upgraded guide through the same short H3 test. Keep separate rehearsal and conditioning representations if the more detailed rig improves one and harms the other. Fall back per actor with a capability report when an asset is missing.
