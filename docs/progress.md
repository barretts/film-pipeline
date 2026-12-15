# TakeFive implementation progress

Target four connected vertical episodes from new scripts through Make-Film. The first pair runs 20–30 seconds each. The second pair runs at least a minute each.

- Planning checkpoint `dd85893`. Baseline 32 tests passed. Local RTX 4060 Ti has 16 GB of VRAM.
- Portrait mastering now carries explicit width and height through cropping, editing, verification and review boards. 33 tests passed, including a real two-shot FFmpeg edit with padded source frames.

- Screenplay and cast storage support named speakers, recurring locations, costume changes, prop holders and versioned portraits. Tests cover reusing a performer under a new name and a changed library file.

- The episode launcher now compiles scripts into individual recordings, timed dialogue, camera guides and portrait H3 jobs. 39 tests passed. The first *Spare Key* pilot has five shots and six recorded lines over 21.04 seconds. Reviewed the dialogue and both new cast portraits.

- `--extend` retains the previous edit, offsets new lines and checks the old shot hashes. The extension tests cover the soundtrack join and damaged source files.

- [The Guest](../TakeFive/output/series/spare-key/e01/20b002589877bc3f/film.mp4) runs 21.04 seconds. Native H3 barely moved June's lips during her opening line. A local MuseTalk pass now follows each visible speaker. Reviewed six lines and all four cuts. The camera tracker found the speaker on 505/505 frames. Changing the fourth shot's blocking removed an unwanted face and reused four H3 takes. 42 tests passed.

- Optional `--social` delivery keeps the clean film and creates a scored stereo copy with a phone-safe title, burned-in captions and a separate SRT. The first export measured −16 LUFS integrated and −2 dB true peak.

Pilot two is rendering. Check the silent reaction, the inherited cast and the recurring key. Vary the angles and camera moves for longer scenes.
