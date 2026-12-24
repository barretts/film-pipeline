# TakeFive tips and tricks

## What the human should do for now

Act as the producer. Decide what the audience must understand, choose the references that define the cast and setting, and decide whether the generated shots tell the story. Give DeepSeek room to direct the scene. Let TakeFive handle frame counts, file preparation, rendering and assembly wherever the workflow already supports them.

The fastest useful review is to watch the Blender guide once, then check the opening and closing photographs side by side before spending GPU time on motion. These are suggested review points. The full production command can run straight through them.

## Before handing the script to DeepSeek

1. **Say what changes.** “Finn thinks they escaped. The water falls away and the animal is closer.” That gives the director a reason to cut.
2. **Name the facts that must survive every cut.** Use stable names for actors and recurring props. Describe seats relative to the vehicle, hands relative to the actor, and windows relative to the room. A camera reversal changes screen position.
3. **Choose the references.** Check faces, wardrobe, props and location against the script. Tell the director which details to ignore. For example, the Allosaurus photo defines its markings while the animated rig keeps its tail raised.
4. **Specify format and sound.** Give the running time, portrait or landscape framing, spoken lines and key sounds. Say what the audience should hear over everything else.
5. **Leave choices open.** Describe a reveal or a reaction and let DeepSeek choose the lens and camera path. Reserve exact shot instructions for moments where a different angle would hide essential information.

## Copy this into the directing brief

Replace the brackets. Keep the creative brief separate from the screenplay when the screenplay parser expects only story text. The current launcher does not automatically insert this template. The execution record linked below shows how the extra brief was supplied.

~~~text
The audience should first believe [X]. The moment that changes their mind is [Y].
Make a [duration] film in [aspect ratio]. Use [number] shots at [frame rate].
Keep [actors, wardrobe, props and physical relationships] consistent.
Use [reference] for [appearance]. Follow Blender for movement, pose and camera.
Maintain one continuous space. Move the people naturally and choose camera
positions that make their eyelines, travel and the important action readable.
Use oblique views unless a direct angle has a specific dramatic purpose.
At the cut, carry forward [position, ownership, speed or emotional state].
The last shot ends while [action still in progress].
The dominant sound is [cue]. Dialogue is [exact lines or none].
Choose the remaining staging, camera movement and performance.
~~~

**Add the technical handoff for this particular production.** Match the scene’s cut count to the screenplay beats. Give the Blender director the required frame range, camera marker frames, mesh prefixes and tracking markers from the chosen recipe. For The Crossing, two shots at 24 fps occupied frames 1–72 and 73–144. Its Jeep and dinosaur names belong to that production. A new cast or location needs matching IDs and photographs.

## What to look for

| Review point | Ask this first | If it fails |
|---|---|---|
| Blender guide | With the sound off, can I follow who moves where and why the cut happens? | Revise the direction or staging before making stills. |
| FLUX stills | Do the same people occupy the same seats, hold the same objects and face the right way? | Check the reference assignments, box descriptions and prompt against the guide. |
| Cut between shots | Does the last image of one shot agree with the first image of the next? | Compare a fixed landmark, the moving subject and the prop owner across the cut. |
| H3 motion | Does the subject drift and then snap back near the end? | Compare the moving guide with the film. For a shot that ends in motion, consider one approved opening-only comparison. |
| Sound | Does the main sound carry through the cut, and can I hear the reveal? | Check the cue and audio edit before asking for new picture. |

## Spend the next render wisely

- Keep the best take. Change one variable on one shot and save the result separately.
- If the final pose matters, such as a key landing in someone’s hand, keep the closing photograph available. For continuous travel, an opening-only take worked well on one Last Gear shot. It remains an experiment.
- Check the actual guide resolution, output resolution and sampling steps separately. Drift appeared at preview size too. Higher resolution alone is no guarantee of steadier motion.
- Review the stacked film and guide at normal speed first. Pause at the first mismatch. Write down the shot, time, what should happen and what happened instead.
- Distinguish a new creative take from a technical rerun. Reuse approved direction, photographs and seeds when comparing settings. Save a new revision when asking DeepSeek to reinterpret the scene.

## What still needs a person

For The Crossing, the operator chose a compatible photo library and FLUX recipe, added a production brief, inspected the generated Python before running it locally, and passed the resulting Blender file to the film launcher. DeepSeek reviewed text and camera measurements. A person still needs to judge the actual pictures and sound.

Start with [the exact execution record](THE-CROSSING-EXECUTION.md) for the operator steps and commands, [the first-cut review](THE-CROSSING-REVIEW.md) for concrete examples, and [the production guide](TakeFive/README.md) for the current entry point.
