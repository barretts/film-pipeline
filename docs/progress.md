# TakeFive implementation progress

[Run the four scripts](../TakeFive/README.md#produce-a-vertical-series) · [Render costs and review](production.md) · [Plan](implementation-plan.md)

## Native dialogue follow-up

The original pilot's opening take barely articulated its line. In a controlled 352 × 640 test with the same June portrait and seed, moving the recording 36 frames moved the strongest match in the FL2VA mouth motion by 35 frames. The original REF2VA recipe missed it. A structured shot prompt also restored visible speech on REF2VA. The existing numbered cuts below use MuseTalk. A separate native workflow is being checked against the actual edits.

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
