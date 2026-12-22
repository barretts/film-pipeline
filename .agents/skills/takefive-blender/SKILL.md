---
name: takefive-blender
description: Turn a TakeFive script into an editable Blender scene and voiced vertical motion guides. Use for staging a room, actor paths and marks, camera blocking, 3D props and furniture, handoffs, the Blender asset library, photographic endpoints, or troubleshooting a rehearsal before video generation.
---

# Rehearse the script in Blender

For direct DeepSeek animation follow [direct animation](references/direct-animation.md). Last Gear uses an existing blend with camera markers and named tracking empties. Preserve it and read both ends of each cut. The following legacy rehearsal advice only applies to the room planner.

For editable prose, use **Voiced rehearsal** in Studio or `--editable ... --through guides`. Attach the optional sketch or saved layout with `--floor-plan`. A plan is a top view for staging only. For filming, use an off-axis position and positive or negative pitch on every shot. Avoid overhead and square-on coverage. Check `tilt_deg`, `azimuth_deg`, `prop_heights` and `visible_props` in `blocking/timeline.json` against the actual guide. Use a hand, adjacent stock and the working surface to judge physical scale. See [Studio](../../../TakeFive/STUDIO.md) for direct edits. The structured script path is also supported.

Start from the numbered source and its prior continuity. Read [staging and assets](references/staging.md) when choosing a kit, paths, supports, grips or object states. Read [the run guide](references/runs.md) for launcher options, editable overrides, stage outputs and recovery. Use [TakeFive Director](../takefive-director/SKILL.md) for the performance and camera plan.

1. Keep one set per real room, with persistent furniture and opposing wall details. Block action in that space. People can move throughout. Every cut inherits where the last movement ended, including facing, seats and held items. Reframe with a Blender camera at the new angle. Preserve the actual path during a traveling shot.
2. Work from the source text. For new episodes write `Follow Blender: yes` once in the header. For existing work use `--follow-blender` when requested. Outside this mode `Motion guide: Blender` selects a clip on one shot, while an unmarked shot can use a staged photo alone. Inspect explicit exceptions in existing scenes. Choose a camera move separately from the actor's movement. Rehearse both together.
3. Run the real launcher through guides. Use the same series, episode, seed and direction settings for later passes. A quick, local exercise from the repository root uses the supplied script and rules.

~~~powershell
.\TakeFive\Make-Episode.cmd .\.agents\skills\takefive-script\assets\last-caller\01.txt --series last-caller-rehearsal --scene-director --lip-sync native --speech-handles all --through guides
~~~

4. Use the exact **Editable files** revision printed by the launcher. Run [the camera check](scripts/check_camera.py) with that directory. Inspect `blocking/storyboard.jpg`, the voiced `blocking/preview.mp4` and the adjacent cuts in the review. Check the incoming and outgoing frames, intermediate contact, opposing looks, foreground clearance, action direction and wall landmarks. Verify that all expected beats request the matching motion guide. Check movement from the projected end mark into the next start mark. A move during the shot is expected.
5. Correct blocking or framing at its source and rerun the rehearsal. Explain any justified offscreen move. If the generator cannot represent the requested path, name the gap and use an editable copy when the task allows it. Keep the originals available.

Deliver the script, exact guide MP4, review HTML and `blocking/stage.blend` with the observed checks. A Blender request stops at guides. When stills or footage are requested, compare the staged camera with the opening and any endpoint photos before accepting video. Use [TakeFive Review](../takefive-review/SKILL.md) for final footage and selective retakes. An enabled guide influences H3 but cannot force an exact match.
