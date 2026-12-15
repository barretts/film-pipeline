# TakeFive implementation progress

Produce four connected vertical episodes from text through [Make-Film](../TakeFive/README.md). The first pair runs 20–30 seconds each. The second pair runs at least a minute each.

## Verified

- Committed the plan first in `dd85893`. The baseline was 32 tests on the local RTX 4060 Ti with 16 GB of VRAM.
- [The Guest](../TakeFive/output/series/spare-key/e01/f7160d9bc8dd46aa/exports/4f78eddc772fc986/episode.mp4) runs 21.04 seconds. The native opening barely moved June's lips. The local MuseTalk pass follows her speech. Reblocking shot four removed an extra face and reused the other four H3 takes.
- [Something Borrowed](../TakeFive/output/series/spare-key/e02/9464217514f5bc03/exports/c4addb92f670f227/episode.mp4) runs 22.04 seconds. The two episodes share six portrait, wardrobe, lobby and key hashes. The listener stays silent under Eli's offscreen lines.
- Both pilots passed full decode, frame and audio review. All 16 lines matched the recorded performances at the expected times. Social copies include captions and an original score at −16 LUFS. Clean edits remain available.
- Saved the cast in `8b58c52`. Added timed dialogue, portrait staging checks, per-shot samples, extension with shot hash checks, selective reuse and GPU costs.
- The [guide](../TakeFive/README.md) links the clean phone exports. Both passed full decode with byte-identical stereo audio to the captioned versions. `--score` skips titles and subtitles entirely. Passing an edit directory allows a later export without running inference.

## In production

- *The Last Page* runs 67.5 seconds with 17 shots, 25 lines and two bridges. One reaction lost June from frame. In a matched shot 3 test, the older tripod direction reduced the peak scale from 1.73× to 1.60×. A second image reference at frame 51 held it at 1.001×. The new cut uses this on fixed singles and checks speaker angles before animation.
- *Six Minutes* has 21 shots and 29 lines. Fixing the sound of Lily's name and the pauses kept 25 recordings and all the staging recipes intact. Its 81.38-second mix passed the bridge check and the plan inherits all nine prior references.
- [Last Train](../TakeFive/output/series/last-train/e01/cdb17f4a0d9459ac/film.mp4) uses the exact June portrait and voice as Iris in a navy uniform. A five-second Blender guide and dry speech reached H3 together. The face was detected in 120/120 frames. The head turn follows the guide approximately.

Next check both longer exports, then verify the ticket extension and selective edits.
