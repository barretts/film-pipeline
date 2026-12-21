# Sol handoff — November 20, 2026

Read the [working notes](film-direction-working-notes.md) first. The owner wants to bring a film specification, run commands, and review the result at the stage they requested. Terra remains the pipeline planner when Sol operates the CLI.

## Next implementation work

Read the [core goal](../editable-production-plan.md#objective) before making design decisions. Apply the [decision check](../editable-production-checks.md#decision-check) to each change and start with [milestone 0](../editable-production-plan.md#build-order). The plan is pending implementation. Editing the saved production should reuse its direction. Rerunning the director deliberately starts fresh in a new folder or overwrites the chosen production. Preserve the local Pump Four rehearsal as failure evidence and use the unannotated brief for the automatic test.

## Current vertical workflow

For script-driven episodes see the [project skills](../../README.md#use-the-project-skills-in-codex) and [camera continuity results](../progress.md#december-20-2026--camera-continuity-and-project-skills). Use `Follow Blender: yes` for new scripts. Keep the room connected as the actors move. Check camera positions, opposing looks, foreground shoulders and wall landmarks in the rehearsal, generated photos and final film. The six-second bakery comparison and moving desk rehearsal are separate tests. The older crossing below remains available.

## Where to resume

The [film](../../TakeFive/films/signal-in-the-snow/crossing-first/film.json) and [finished crossing](../../TakeFive/films/signal-in-the-snow/crossing-first/takes/429f483a7a304ae583c4844bb6a2124e/cross/guided-h3/video.mp4) are the baseline from commit `70a35ea`. The [review page](../../TakeFive/films/signal-in-the-snow/crossing-first/takes/429f483a7a304ae583c4844bb6a2124e/cross/guided-h3/review.html) shows the inputs. H3 rendered the six-second crossing in about 53 minutes. The sealed hatch looks raised in both the room asset and the video.

From the repo root, the preparation command is:

```powershell
TakeFive/Directed-Film.cmd TakeFive/films/signal-in-the-snow/crossing-first/film.json video cross --prepare-only
```

## Green-suit test

The owner authorized the run on November 20. The film now adds a `james_green` catalog asset derived from the original James sheet. The `cross` shot maps James to this version through `asset_variants`. Existing catalog assets and the red-suit take are preserved. `--guide-take` pins the source take for one shot, checks shot direction and output format, and prepares a separate video take. Without the flag, the command still looks up a take matching the current film.

```powershell
TakeFive/Directed-Film.cmd TakeFive/films/signal-in-the-snow/crossing-first/film.json video cross --guide-take 429f483a7a304ae583c4844bb6a2124e --seed 51773015869447 --prepare-only
```

To render the prepared take, repeat the command without `--prepare-only`. The H3 seed is optional and was matched to the red take here. The new H3 steering input has SHA-256 `b86b25e74c33cb4760829e11ffe0fd125c14c0fdfaf6c150d3bba48404397dfc`, identical to the red take's input. Kate and the sealed room image also match byte for byte. Terra rewrote the prompt for the green suit and added a charger image, so the output comparison holds steering and seed fixed while the prompt and selected art change. [Green sheet](../../TakeFive/films/signal-in-the-snow/crossing-first/asset-library/looks/james_green.png) · [Prepared inputs](../../TakeFive/films/signal-in-the-snow/crossing-first/takes/pinned-e0f9b2d7ba481ea2258b3714f641f01e/cross/guided-h3/review.html)

The H3 job finished in 54:19. The exported MP4 decodes fully with audio and contains 144 frames at 1024×576 and 24 fps. In the sampled frames, James wears green from the closed hatch to the radio desk, and Kate enters the frame on the right as he approaches. The green take renders the window as an opaque pale rectangle. The original red take retains its original SHA-256. [Green take](../../TakeFive/films/signal-in-the-snow/crossing-first/takes/pinned-e0f9b2d7ba481ea2258b3714f641f01e/cross/guided-h3/video.mp4) · [Matched frames](../../TakeFive/films/signal-in-the-snow/crossing-first/takes/pinned-e0f9b2d7ba481ea2258b3714f641f01e/cross/guided-h3/comparison.jpg)

The owner approved the green crossing on December 14, 2026. Keep the red take as its motion reference.
