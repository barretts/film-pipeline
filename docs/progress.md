# TakeFive implementation progress

[Production commands](../TakeFive/README.md#produce-a-vertical-series) · [Plan](implementation-plan.md) · [Screenplays](../TakeFive/examples/spare-key/)

The plan was committed first in `dd85893`. The project started with 32 tests. The local RTX 4060 Ti has 16 GB of VRAM.

## Verified episodes

| Clean scored export | Seconds | Shots | Lines |
| --- | ---: | ---: | ---: |
| [The Guest](../TakeFive/output/series/spare-key/e01/f7160d9bc8dd46aa/exports/f55e7dccbd655d34/episode.mp4) | 21.04 | 5 | 6 |
| [Something Borrowed](../TakeFive/output/series/spare-key/e02/9464217514f5bc03/exports/51357410ef869241/episode.mp4) | 22.04 | 5 | 10 |
| [The Last Page](../TakeFive/output/series/spare-key/e03/9dd536902e6d38d5/exports/5ede58ed90a0d1ae/episode.mp4) | 67.50 | 17 | 25 |

- The three edits passed full decode. The recorded lines matched at their planned positions. In episode three, Eli's line finishes over June's silent reaction and June's next line carries across the cut to the key.
- The pilots reproduced byte for byte in an independent output directory using the local cache. The cast, voices, outfits, key and lobby match across episodes. June and Eli are saved in the versioned actor library.
- A matched [camera test](production.md#fixed-camera-test) reduced a 1.73× zoom to 1.001×. This kept June in frame in shot 15. A separate fix in shot 11 preserved the other 16 cut files and all 25 recordings.
- [Last Train](../TakeFive/output/series/last-train/e01/cdb17f4a0d9459ac/film.mp4) recasts June as Iris in a navy uniform. The same portrait and voice, a five-second Blender guide and timed speech reached H3 together. The face was visible for 120/120 frames. The turn follows the guide approximately.

## In production

*Six Minutes* has 21 shots and 29 lines over 81.38 seconds. The final staging keeps nine inherited references and opens Eli's collar after he loosens his tie. Revised the window lighting and the hospital bands before animation.

Next verify the fourth cut, replay the two longer episodes and test the passenger's ticket through selective edits and an extension. All 57 tests pass.
