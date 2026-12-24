---
name: takefive-review
description: Inspect finished TakeFive episodes against their exact Blender guides and opening photos. Use for room drift, reversed movement, missing shoulders, prop continuity, lip sync, take selection, demo reels and selective retakes. Separates script, staging, generated still, video and edit failures.
---

# Locate the first mismatch

For editable productions start with `Projects/<series>/eNN/cut-NN/film.mp4`. Follow the `published` entry of `TakeFive.json` to the exact renderer revision. Compare each cut's projected tilt and off-axis view with both generated endpoints and the moving footage. Flag any overhead or straight-on drift. Check object size relative to hands and surrounding products, upright or flat orientation, contact and ownership, including the next two shots. A repeated product in the shop must remain distinct from a duplicated object during transfer.

Start with the specific movie the user watched and its paired HTML, or a saved revision. Preserve the original cut. A later rehearsal with the same episode number can differ. Use `takefive.review.watch_source` to locate the delivery associated with a Watch movie. For a question or review alone, diagnose and stop.

## Compare the same frames

Run in `TakeFive`. Replace paths and beat IDs with the user's. Choose a fresh PNG path under `work`. The first command checks the export, audio placement and receipts. The second reads the selected edit, validates its timeline against the revision's rehearsal, and puts uncropped start, middle and end frames beside the verified opening and separate ending photos where available.

~~~powershell
$py = '.\runtime\inference-env\Scripts\python.exe'
$movie = '.\Watch\second-slice\01.mp4'
& $py -B -m takefive.review --costs $movie
& $py -B ..\.agents\skills\takefive-review\scripts\compare_shots.py $movie opening cakes early confession --out .\work\review\bakery.png
~~~

Use `shot003` or stable beat IDs from `director.json`. The [sheet tool](scripts/compare_shots.py) refuses to overwrite, mix timelines or guess at missing extended footage. For an extension compare its original segments against their own revisions. Check the complete motion with sound as well. A sheet samples three frames per shot.

| Check in this order | What to look for | Fix when authorized |
| --- | --- | --- |
| Script and direction | Intended movement, eye target, camera side, prop owner, ending | Repair the named beat in the script with [TakeFive Director](../takefive-director/SKILL.md). |
| Blender | A jump in world position at the cut, occluded face, wrong wall, moving desk, wrong hand | Run [the camera check](../takefive-blender/scripts/check_camera.py) and fix [staging](../takefive-blender/SKILL.md). Preserve deliberate movement. |
| Opening and any end photo | Landmark on the wrong wall, swapped people, changed object orientation, missing shoulder | Fix the view or pose in the script. A different still can use `Opening seed: 802` or `--restage beat=802`. |
| H3 motion | Correct opening followed by a zoom, missing foreground, reversed prop or drifting character | Check `motion.json` for the guide request and `reuse.json` plus the selected take in HTML. Use `Follow Blender: yes` for new scenes and try a targeted motion seed only when the setup is sound. |
| Dialogue and edit | Dry recording versus final mix, initial and final mouth closures, listener moving their mouth, lost words, jumps or repeated frames | Check `dialogue.json`, the shot camera WAV and native speech handles. Across a cut the listener stays silent. Keep the intended pause and trim only through the supported workflow. |

**Two known traps.** In Second Slice 01, compare the window in the Blender wide with the opening photo, then the foreground shoulder across `confession`. In No Vacancy 02, an opening ring box can finish in the right state with the hinge action flipped. Trace the hand, hinge, direction and landing throughout. For a showcase choose faithful examples such as a verified key slide or pickup. Omit a misleading comparison even if it looks attractive. Never mirror one side to manufacture agreement.

## Acceptance by scene

Check every shot against its matching camera. For each pair of speakers verify eyelines toward the other person's real mark, opposite foreground shoulders, the expected wall, and hand positions at the cut. Cross-check the wide and every return angle. For intended motion verify start, path, end, and next start. Keep actors free to move. If a window appears behind both opposing speakers without support from the actual geometry, if a look misses its target, or if an action reverses, mark that shot for revision. A verified guide request alone never qualifies a film as visually matched.

Before video generation, pass a revision directory from `--through frames` in place of the movie and add `--stills` to the sheet command. The sheet then compares the saved photos directly with the guide. After production check the selected model in `take-selection.json` and play the actual result.

Run `check_camera.py` on the finished revision too. It reads the selected take's measured scale range when available. A scale of 1.00 is the starting size. A large increase during a tripod shot can indicate an unwanted push. Check the counter, window edges and foreground shoulder to distinguish a real camera push from an actor leaning in.

## Check revisions and sequels

~~~powershell
& $py -B -m takefive.review --compare --prop room_key --sheet .\work\review\key.jpg .\Watch\no-vacancy\01-preview.mp4 .\Watch\no-vacancy\02-preview.mp4
~~~

Check the actual hand, cuff, screen direction, silhouette, supporting surface and next holder. Reference checks and audio correlation cannot prove visual fidelity. If no movie or playback is available, state exactly what was inspected.

For an authorized change use the [production controls](../takefive-blender/references/runs.md) to sample the smallest affected beat. Preserve good takes, compare neighboring cuts and replay the result before accepting it. Report the movie and revision, beat and time, first failing stage, observed evidence, next correction and any unverified aspects. Separate existing receipt costs from new work.
