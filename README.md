# TakeFive | Start here

**Project goal** — Turn a plain-text script into a shot-by-shot video script and a finished film in one workflow. Start with a fresh cast or reuse actors and voices across films.

**Watch The Spare Key** · [The Guest](TakeFive/films/spare-key/01-the-guest.mp4) · [Something Borrowed](TakeFive/films/spare-key/02-something-borrowed.mp4) · [The Last Page](TakeFive/films/spare-key/03-the-last-page.mp4) · [Six Minutes](TakeFive/films/spare-key/04-six-minutes.mp4)

On the night before her wedding, a hotel clerk checks in a guest whose funeral she attended. The four vertical episodes follow June and Eli from the lobby to room nine. The [production notes](docs/production.md) cover camera direction, render costs and the final checks.

Start with the [vertical series guide](TakeFive/README.md#produce-a-vertical-series) and the [Spare Key scripts](TakeFive/examples/spare-key/). The [progress log](docs/progress.md) records the tests and cuts. The [implementation plan](docs/implementation-plan.md) and [H3 research](docs/script-to-video.md) explain the design.

Run from `TakeFive` in PowerShell. This first step prepares a script, measured performances and a shot list for review. Replace `--through plan` with `--score` for the finished film with music. Add captions later with `--social`.

~~~powershell
.\Make-Film.cmd .\examples\spare-key\01.txt --series spare-key --episode 1 --preview --seed 4101 --through plan
~~~

## Earlier productions

**Green take approved on December 14, 2026.** Watch [James in green](TakeFive/films/signal-in-the-snow/crossing-first/takes/pinned-e0f9b2d7ba481ea2258b3714f641f01e/cross/guided-h3/video.mp4) beside the [red original](TakeFive/films/signal-in-the-snow/crossing-first/takes/429f483a7a304ae583c4844bb6a2124e/cross/guided-h3/video.mp4), or open the [matched frames](TakeFive/films/signal-in-the-snow/crossing-first/takes/pinned-e0f9b2d7ba481ea2258b3714f641f01e/cross/guided-h3/comparison.jpg).

### Continue Three Taps

The [active film](TakeFive/films/signal-in-the-snow/crossing-first/film.json) selects `james_green` for the six-second `cross` shot. The retake reuses the approved Blender movement and seed. The prompt and reference images changed. [Run notes and commands](docs/handoff/sol.md#green-suit-test) · [Working preferences](docs/handoff/film-direction-working-notes.md)

### Make a landscape film

The earlier automatic run produced a [25-second film](TakeFive/output/text-films/snow-25deed3219ce/film.mp4) from [this script](TakeFive/output/text-films/snow-25deed3219ce/input.txt). The green retake is separate.

Drag a UTF-8 prose paragraph onto [Make-Film.cmd](TakeFive/Make-Film.cmd) to start a landscape render under `TakeFive/output/text-films/`. Screenplays and vertical projects use `TakeFive/output/series/`.

## Where things live

Keep `TakeFive` together. It contains the launchers, source, models, runtime, takes and working files. The root `tools` and `logs` support the project audit hook.

Older projects, environments, experiments and previous startup instructions are in [overflow](overflow/). Original paths are mirrored there. To restore an old workflow, move its files and dependencies back to their original relative paths, checking for conflicts first. Some launchers and environments depend on those paths. Keep a local backup because Git excludes generated media and models.
