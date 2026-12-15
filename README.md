# TakeFive | Start here

**Project goal** — Turn a plain-text script into a shot-by-shot video script and a finished film in one workflow. Start with a fresh cast or reuse actors and voices across films.

Start with the [implementation plan](docs/implementation-plan.md) for casting, dialogue and longer films. The [H3 feature breakdown](docs/script-to-video.md) covers the research behind it.

**Green take approved on December 14, 2026.** Watch [James in green](TakeFive/films/signal-in-the-snow/crossing-first/takes/pinned-e0f9b2d7ba481ea2258b3714f641f01e/cross/guided-h3/video.mp4) beside the [red original](TakeFive/films/signal-in-the-snow/crossing-first/takes/429f483a7a304ae583c4844bb6a2124e/cross/guided-h3/video.mp4), or open the [matched frames](TakeFive/films/signal-in-the-snow/crossing-first/takes/pinned-e0f9b2d7ba481ea2258b3714f641f01e/cross/guided-h3/comparison.jpg).

## Continue Three Taps

The [active film](TakeFive/films/signal-in-the-snow/crossing-first/film.json) selects `james_green` for the six-second `cross` shot. The retake reuses the approved Blender movement and seed. The prompt and reference images changed. [Run notes and commands](docs/handoff/sol.md#green-suit-test) · [Working preferences](docs/handoff/film-direction-working-notes.md)

## Go from text to a full film

The earlier automatic run produced a [25-second film](TakeFive/output/text-films/snow-25deed3219ce/film.mp4) from [this script](TakeFive/output/text-films/snow-25deed3219ce/input.txt). The green retake is separate.

For a new film, drag a UTF-8 text file onto [Make-Film.cmd](TakeFive/Make-Film.cmd). This starts generation. Results go under `TakeFive/output/text-films/`. See the [TakeFive guide](TakeFive/README.md) for options.

## Where things live

Keep `TakeFive` together. It contains the launchers, source, models, runtime, takes and working files. The root `tools` and `logs` support the project audit hook.

Older projects, environments, experiments and previous startup instructions are in [overflow](overflow/). Original paths are mirrored there. To restore an old workflow, move its files and dependencies back to their original relative paths, checking for conflicts first. Some launchers and environments depend on those paths. Keep a local backup because Git excludes generated media and models.
