# TakeFive production handoff

[Start with a text file](../TakeFive/WRITING.md) · [Exact commands](../TakeFive/README.md#produce-a-vertical-series) · [Render costs and checks](production.md) · [Original plan](implementation-plan.md)

## Verified episodes

| Series and film | Source | Duration | Phone export | Shots | Lines |
| --- | --- | ---: | ---: | ---: | ---: |
| The Spare Key 1 · [The Guest](../TakeFive/films/spare-key/01-the-guest.mp4) | [01.txt](../TakeFive/examples/spare-key/01.txt) | 21.04 s | 720 × 1280 | 5 | 6 |
| The Spare Key 2 · [Something Borrowed](../TakeFive/films/spare-key/02-something-borrowed.mp4) | [02.txt](../TakeFive/examples/spare-key/02.txt) | 22.04 s | 720 × 1280 | 5 | 10 |
| Night Desk 1 · [Midnight Liar](../TakeFive/films/night-desk/01-midnight-liar.mp4) | [01.txt](../TakeFive/examples/night-desk/01.txt) | 20.00 s | 720 × 1280 | 4 | 4 |

Native H3 replacements for the longer Spare Key episodes and the second Night Desk are in production. The original [MuseTalk pilots](../TakeFive/films/spare-key/earlier-musetalk/) are archived.

## What works now

- Drop numbered text files onto [Make-Episode.cmd](../TakeFive/Make-Episode.cmd) or double-click it. Enter makes a quick movie, **2** a voiced Blender rehearsal, **3** a production movie. Watch the result under `TakeFive\Watch`. Revise the text and run it again. Matching footage is reused.
- The text supplies dialogue and story facts. The local Qwen 2.5 3B planner directs prose. Screenplays give the writer exact control over turns, pauses, camera moves and offscreen lines. An 85-second CPU rehearsal kept all 16 quotes and a key handoff across two planning calls. It used 17 shots and an editable Blender stage.
- The series carries forward faces, voices, clothing, sets, camera views and props. In [The Guest](../TakeFive/examples/spare-key/01.txt), `View Eli:` puts Eli by the stairs and June by the desk. Night Desk uses the automatic reverse angle, with the lift behind Nora and a telephone behind Leon. [Its first command](../TakeFive/README.md#reproduce-night-desk) recasts June and Eli and selects the original walking guide.
- H3 uses the recording directly. Static singles use FL2VA here. Selected moves use REF2VA with the Blender guide. In a [controlled test](../TakeFive/films/review/h3-voice-delay.mp4), shifting the audio by 36 frames moved the mouth response 35–37 frames. [Method and limitations](../TakeFive/generation/SPEECH.md#does-the-recording-control-the-mouth)
- A writer can declare a prop once and tag each visible appearance, such as `@envelope`. The [continuity tests](production.md#continuity-and-selective-edits) also cover adding a scene, changing a single line and changing one costume. Changing one camera lens in a Blender test altered that one H3 job. The other guides and audio stayed unchanged.
- Planning was committed first in `dd85893`. All 90 automated tests passed. The actual films require separate picture, speech and continuity checks.

Keep `TakeFive\output`, `work` and `runtime` together on this machine. They contain editable projects, cache entries and local models needed to continue or regenerate selected shots.
