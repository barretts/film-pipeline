# TakeFive implementation progress

Target four connected vertical episodes from new scripts through Make-Film. The first pair runs 20–30 seconds each. The second pair runs at least a minute each.

- Planning checkpoint `dd85893`. Baseline 32 tests passed. Local RTX 4060 Ti has 16 GB of VRAM.
- Portrait mastering now carries explicit width and height through cropping, editing, verification and review boards. 33 tests passed, including a real two-shot FFmpeg edit with padded source frames.

- Screenplay and cast storage support named speakers, recurring locations, costume changes, prop holders and versioned portraits. Tests cover reusing a performer under a new name and a changed library file.

- The episode launcher now compiles scripts into individual recordings, timed dialogue, camera guides and portrait H3 jobs. 39 tests passed. The first *Spare Key* pilot has five shots and six recorded lines over 21.04 seconds. Reviewed the dialogue and both new cast portraits.

- `--extend` retains the previous edit, offsets new lines and checks the old shot hashes. The extension tests cover the soundtrack join and damaged source files.

- [The Guest](../TakeFive/output/series/spare-key/e01/f7160d9bc8dd46aa/exports/4f78eddc772fc986/episode.mp4) runs 21.04 seconds. Native H3 barely moved June's lips during her opening line. A local MuseTalk pass now follows each visible speaker. The camera tracker found the speaker on 505/505 frames. Changing the fourth shot's blocking removed an unwanted face and reused four H3 takes.

- Optional `--social` delivery keeps the clean film and creates a scored stereo copy with a phone-safe title, burned-in captions and a separate SRT. The first export measured −16 LUFS integrated and −2 dB true peak.

- [Something Borrowed](../TakeFive/output/series/spare-key/e02/9464217514f5bc03/exports/c4addb92f670f227/episode.mp4) runs 22.04 seconds. Both pilots passed full decode, dialogue and frame review. Confirmed six identical cast, wardrobe, set and key reference hashes. June stays silent during Eli's offscreen lines. Fixed color metadata at the listener cut and lowered captions clear of the actors' lips.
- 47 tests passed. New shots can take a timed Blender guide. Each run records expected changes, actual reuse and stage costs.

- The first long episode is staged from 17 scripted shots and 25 lines, timed at 67.5 seconds. A pronunciation override fixes Eli's name and preserves the caption spelling. The preflight now screens speaking shots for a usable face and bounds retries to one alternate.

- The prose director now sees the selected actor before it plans the camera and action. A one-shot test casts June as Iris in a railway uniform and conforms a five-second Blender guide to 124 model frames. 50 tests passed.

- `python -m takefive.review` verifies the edit and reference hashes, dry speaker routing and full decoded audio and picture. Both pilot exports passed. All 16 lines matched at their intended sample positions. The two bridges in the long episode's mix continue through the cuts to the listener and the key.

- 53 tests passed. A returning character can start a new scene with just a line. The extension report now separates retained footage from changes to an appended scene. The new ticket test has a 0.55-second dialogue bridge into the passenger's reaction.

- Added single-shot playback with the real production mix and no episode publication. The camera review measured a 1.73× push in the first version of the elevator reverse. The older locked vertical reference measured 1.00×.

Next compare the tripod direction on matched inputs, then inspect the finished elevator sequence and ticket handoff.
