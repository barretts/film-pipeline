# TakeFive | Start here

**Make a vertical episode** — Double-click [Make-Episode.cmd](TakeFive/Make-Episode.cmd) and choose a text script, or drop the file onto the launcher. Press Enter for a quick movie, 2 for a voiced Blender preview or 3 for a production movie. Look in `TakeFive\Watch` for the result.

Start with the [writer's guide and copyable prompt](TakeFive/WRITING.md). Save scripts as `01.txt`, `02.txt` and so on in a folder named for your series. The next episode inherits the cast, voices, wardrobe, settings and props. A writer can name a recurring object once and use its ID, such as `@room_key`, in each shot that shows it.

**Watch The Spare Key** · [The Guest](TakeFive/films/spare-key/01-the-guest.mp4) · [Something Borrowed](TakeFive/films/spare-key/02-something-borrowed.mp4) · [The Last Page](TakeFive/films/spare-key/03-the-last-page.mp4) · [Six Minutes](TakeFive/films/spare-key/04-six-minutes.mp4)

On the night before her wedding, a hotel clerk checks in a guest whose funeral she attended. The four vertical episodes follow June and Eli from the lobby to room nine. [See how the key carries through the cuts](TakeFive/films/spare-key/key-continuity.jpg). All four links open the native H3 versions. The [earlier MuseTalk cuts](TakeFive/films/spare-key/earlier-musetalk/) remain available.

**Watch Night Desk** · [Midnight Liar](TakeFive/films/night-desk/01-midnight-liar.mp4) · [The Will](TakeFive/films/night-desk/02-the-will.mp4) · [Sealed envelope handoff](TakeFive/films/night-desk/envelope-continuity.jpg)

[Where to resume](docs/progress.md#when-you-return) · [Reproduce all six releases](docs/production.md#launch-and-replay) · [Costs and checks](docs/production.md#render-costs)

The [vertical series guide](TakeFive/README.md#produce-a-vertical-series) covers the command line and controls for a single shot. Compare [Night Desk in prose](TakeFive/examples/night-desk/) with [The Spare Key in screenplay format](TakeFive/examples/spare-key/). The [progress log](docs/progress.md) records the tests and cuts. The [implementation plan](docs/implementation-plan.md) and [H3 research](docs/script-to-video.md) explain the design.

From PowerShell in `TakeFive`, rehearse the first episode with Blender. Replace `--through guides` with `--preview` for the quick movie with music.

~~~powershell
.\Make-Episode.cmd .\examples\spare-key\01.txt --through guides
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

## License and film credits

TakeFive software is available under the [MIT License](LICENSE).

If you publish a film made with TakeFive, we'd love a credit in the end titles, video description, or project page.

> Made with TakeFive

This credit is optional, including for commercial releases. You can link to [TakeFive](https://github.com/barretts/film-pipeline) to help other filmmakers find the tools.
