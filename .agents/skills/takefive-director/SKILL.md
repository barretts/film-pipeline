---
name: takefive-director
description: Direct a TakeFive scene from a screenplay. Use for people talking to each other, over-the-shoulder shots, reverses, eyelines, actor movement, camera placement, living performances, reaction cuts, mid-line dialogue, or preserving screen direction. Converts creative intent into supported screenplay directions and checks the Blender cut.
---

# DeepSeek scene direction

For a direct animation use [the runtime direction brief](../takefive-blender/references/direct-animation.md). The writer and authored camera timeline take precedence over the dialogue suggestions below. Use [FLUX.3 endpoint direction](../takefive-flux3/SKILL.md) for Last Gear. Evaluate production metadata only when the writer owns visual review.

## Dialogue coverage suggestions

For a new TakeFive production, use an off-axis camera with a little vertical tilt in **every** view. Keep the horizon level. Avoid straight-on, symmetrical and overhead coverage. For contact, use a low three-quarter detail or an oblique high angle. Preserve the item's height and support. If the hand hides it, move the camera to another diagonal. Choose the side from the staged eyeline and keep it through the exchange. The director handles these choices when a writer supplies ordinary prose to Studio.

Read the active script, any approved prior cut, and [the coverage guide](references/coverage.md). Preserve spoken text and plot unless the user requested a rewrite. If asked for advice only, describe the shots and stop.

## Build the scene around movement

1. Identify the change of belief. Decide whose face the viewer needs at each word. Give every person a goal and a physical response that someone could actually play. Let them walk, sit, reach, turn away or cross paths as the action requires.
2. Map the room once. Choose distinct landmarks on opposite walls, entrances, furniture, and the line between the actors. Track each actor's position, facing, gaze target, hand and held object **at both ends of the beat**. Follow moving actors across cuts and keep track of people while they are offscreen. Screen coordinates change when the camera moves.
3. Compose every shot with a camera in that Blender scene. Change camera position to cover the action. A walk can motivate a track, a confession a push, a handoff a steady insert. A tripod can hold within a shot. Re-establish a new line when actors cross. Keep furniture anchored and let perspective change around it.
4. Put decisions in the original numbered script. Use `Camera: shoulder over Cal, locked tripod` to show **Tess speaking past Cal's shoulder**. Reverse over Tess to show Cal. Frame a quiet listener for a pivotal `[cut]`. Give prop contact its own insert. Use `Follow Blender: yes` once before the first scene. This requests the projected layout and Blender motion throughout the episode. For automatic coverage, leave selected `Camera` lines open to the director while still requesting the Blender motion.
5. Check [the worked exchange](../takefive-script/assets/last-caller/01.txt). Select shots for the story. Avoid mechanically alternating close-ups, random gestures and a constant camera push. Write a short end pose only where a cut needs it. Preserve pauses that let a reaction read.
6. If rehearsal is in scope, use [TakeFive Blender](../takefive-blender/SKILL.md). Compare the actual camera, shoulder, visible mouth, end marks, opposing looks and landmark positions with the script. Inspect any fallback to a single. If the angle fails, revise that beat and check its neighbors. For a finished movie use [TakeFive Review](../takefive-review/SKILL.md) to verify that first photos and motion followed the same cameras.

Return the revised source and the important shot choices. For a shot list include beat, camera/foreground, subject and movement, gaze target, background landmark, sound across the cut, and end position. Distinguish intended blocking, observed Blender behavior and observed movie behavior.

These instructions direct the project agent. The launcher supplies its own [scene prompt](../../../TakeFive/takefive/scene-direction.md) and [legal choices](../../../TakeFive/takefive/scene_director.py) to a model when enabled. Do not pass new screenplay fields or rewrite runtime prompts to simulate a camera choice.
