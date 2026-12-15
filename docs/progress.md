# TakeFive implementation progress

[Run the four scripts](../TakeFive/README.md#produce-a-vertical-series) · [Render costs and review](production.md) · [Plan](implementation-plan.md)

## Native dialogue follow-up

The original pilot's opening take barely articulated its line. [Watch the controlled audio test](../TakeFive/films/review/h3-voice-delay.mp4). Moving only the recording by 36 frames shifted the strongest match in June's mouth motion by 35 frames in both FL2VA and structured REF2VA. Nora's motion shifted 37 frames with an unchanged walking guide. [Method and caveats](../TakeFive/generation/SPEECH.md#does-the-recording-control-the-mouth)

New episodes default to [native H3 dialogue](../TakeFive/generation/SPEECH.md). MP3 and mono PCM WAV performances follow the same edit clock. The local face tracker flagged shots 1–3 in the original raw pilot and cleared their replacements. The new [first](../TakeFive/films/spare-key/h3-dialogue/01-the-guest.mp4) and [second](../TakeFive/films/spare-key/h3-dialogue/02-something-borrowed.mp4) episodes passed audio and picture review. The table below preserves the original MuseTalk editions.

## Editable Blender cuts

- `ab3d3dd` keeps a speaking paragraph's actor, exact quote, action and known props together for the local director. [Night Desk](../TakeFive/examples/night-desk/01.txt) recasts June and Eli as Nora and Leon. The [second script](../TakeFive/examples/night-desk/02.txt) names one sealed envelope in three shots.
- `fb9c9db` adds a voiced Blender edit to Make-Film. The walking shot used the Blender clip and dry voice together in REF2VA. Static dialogue defaults to FL2VA. All 75 tests passed.
- Four voiced previews cover 4,607 frames, including the scarlet key fob in June's hand and at the lock. Changing only the second camera's lens in Blender changed only the second H3 job. The other guides decoded identically and all audio was unchanged.

## From a writer's draft

- [Make-Episode.cmd](../TakeFive/Make-Episode.cmd) accepts numbered text files in any order, builds the cast and keeps playable copies under Watch. The [writer's example](../TakeFive/WRITING.md) produced a 10-second voiced edit from an empty project. Its first rehearsal exposed a key outside the frame. With `4ef08ce` the key stays visible in both hands across the cut. All 86 tests passed.
- A writer can declare `Prop envelope: A long ivory envelope with a red wax seal.` once. Use `@envelope` in each action where it should appear. IDs stay out of speech and unknown names stop before rendering. On the [second Night Desk script](../TakeFive/examples/night-desk/02.txt), Qwen 2.5 3B and the script reader tracked Leon, a cutaway, Leon and finally Nora.

## Verified episodes

| The Spare Key | Source | Duration | Phone export | Shots | Lines |
| --- | --- | ---: | ---: | ---: | ---: |
| [The Guest](../TakeFive/films/spare-key/01-the-guest.mp4) | [01.txt](../TakeFive/examples/spare-key/01.txt) | 21.04 s | 720 × 1280 | 5 | 6 |
| [Something Borrowed](../TakeFive/films/spare-key/02-something-borrowed.mp4) | [02.txt](../TakeFive/examples/spare-key/02.txt) | 22.04 s | 720 × 1280 | 5 | 10 |
| [The Last Page](../TakeFive/films/spare-key/03-the-last-page.mp4) | [03.txt](../TakeFive/examples/spare-key/03.txt) | 67.50 s | 1080 × 1920 | 17 | 25 |
| [Six Minutes](../TakeFive/films/spare-key/04-six-minutes.mp4) | [04.txt](../TakeFive/examples/spare-key/04.txt) | 81.38 s | 1080 × 1920 | 21 | 29 |

## What passed

- Planning landed first in `dd85893`. The test suite grew from 32 to 61 passing tests.
- All four episodes came from the normal launcher. Dialogue, camera changes and retakes went through the screenplays and CLI. No intermediate files needed manual repair.
- All 4,607 frames decoded on the 24 fps timeline. The 70 recordings matched their positions. I listened to the mixes and reviewed sampled frames, mouth movement, camera stability, costumes and props across cuts.
- A separate run with an empty output folder and actor library reused the render cache. The edits, voices, actor portraits, continuity records, masters and scored exports matched byte for byte.
- [Fixed cameras](production.md#fixed-camera-test) keep the portraits framed. [Return Ticket and Last Train](production.md#continuity-and-selective-edits) test extending a scene, a one-line revision, a wardrobe change and casting the same actor in another film with a Blender guide.

The numbered releases are clean stereo copies. Captions can be added later. Keep `TakeFive/output`, `work` and `runtime` on this machine to extend or regenerate individual shots.
