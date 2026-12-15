# TakeFive implementation progress

Target four connected vertical episodes from new scripts through Make-Film. The first pair runs 20–30 seconds each. The second pair runs at least a minute each.

- Planning checkpoint `dd85893`. Baseline 32 tests passed. Local RTX 4060 Ti has 16 GB of VRAM.
- Portrait mastering now carries explicit width and height through cropping, editing, verification and review boards. 33 tests passed, including a real two-shot FFmpeg edit with padded source frames.

- Screenplay and cast storage support named speakers, recurring locations, costume changes, prop holders and versioned portraits. Tests cover reusing a performer under a new name and a changed library file.

- The episode launcher now compiles scripts into individual recordings, timed dialogue, camera guides and portrait H3 jobs. 39 tests passed. The first *Spare Key* pilot has five shots and six recorded lines over 21.04 seconds. Reviewed the dialogue and both new cast portraits.

- `--extend` retains the previous edit, offsets new lines and checks the old shot hashes. The extension tests cover the soundtrack join and damaged source files.

The first pilot's staged frames are complete. H3 barely moved June's lips during her opening line. Testing a separate speech pass on the existing takes.
