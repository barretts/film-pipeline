# TakeFive production handoff

[Start with a text file](../TakeFive/WRITING.md) · [Exact commands](../TakeFive/README.md#produce-a-vertical-series) · [Render costs and checks](production.md) · [Original plan](implementation-plan.md)

## Scene director pilot

The opt-in scene director now compiles text decisions into staged camera angles, gestures and timed reaction cuts. The hotel pilot has a replayable [DeepSeek plan](../TakeFive/examples/spare-key/01-direction.json). [Last Train](../TakeFive/examples/01-last-train.txt) exercises the local path with a different cast, set and prop. Both Blender rehearsals passed the framing checks. Full motion review is pending.

The controlled Eli comparison kept 74 edit frames and identical audio. Adding speech handles reduced the measured range of mouth opening from 0.342 to 0.169, so handles remain optional. The shoulder test showed a collar release and a stronger relationship between voice and mouth movement. This metric alone does not establish phoneme sync.

## Verified episodes

| Series and film | Source | Duration | Phone export | Shots | Lines |
| --- | --- | ---: | ---: | ---: | ---: |
| The Spare Key 1 · [The Guest](../TakeFive/films/spare-key/01-the-guest.mp4) | [01.txt](../TakeFive/examples/spare-key/01.txt) | 21.04 s | 720 × 1280 | 5 | 6 |
| The Spare Key 2 · [Something Borrowed](../TakeFive/films/spare-key/02-something-borrowed.mp4) | [02.txt](../TakeFive/examples/spare-key/02.txt) | 22.04 s | 720 × 1280 | 5 | 10 |
| The Spare Key 3 · [The Last Page](../TakeFive/films/spare-key/03-the-last-page.mp4) | [03.txt](../TakeFive/examples/spare-key/03.txt) | 67.50 s | 1080 × 1920 | 17 | 25 |
| The Spare Key 4 · [Six Minutes](../TakeFive/films/spare-key/04-six-minutes.mp4) | [04.txt](../TakeFive/examples/spare-key/04.txt) | 81.38 s | 1080 × 1920 | 21 | 29 |
| Night Desk 1 · [Midnight Liar](../TakeFive/films/night-desk/01-midnight-liar.mp4) | [01.txt](../TakeFive/examples/night-desk/01.txt) | 20.00 s | 720 × 1280 | 4 | 4 |
| Night Desk 2 · [The Will](../TakeFive/films/night-desk/02-the-will.mp4) | [02.txt](../TakeFive/examples/night-desk/02.txt) | 20.00 s | 720 × 1280 | 4 | 4 |

**Delivered and stopped on December 15, 2026.** All six releases use native H3 speech, music and a clean picture. The four main Spare Key filenames now open the current cuts. The [launcher commands](production.md#launch-and-replay) reproduced the same six movies under `Watch`. The [previous MuseTalk versions](../TakeFive/films/spare-key/earlier-musetalk/) are saved separately. Compare the [key across four episodes](../TakeFive/films/spare-key/key-continuity.jpg) and the [envelope changing hands](../TakeFive/films/night-desk/envelope-continuity.jpg).

## What works now

- Drop numbered text files onto [Make-Episode.cmd](../TakeFive/Make-Episode.cmd) or double-click it. Enter makes a quick movie, **2** a voiced Blender rehearsal, **3** a production movie. Watch the result under `TakeFive\Watch`. Revise the text and run it again. Matching footage is reused.
- The text supplies dialogue and story facts. The local Qwen 2.5 3B planner directs prose. Screenplays give the writer exact control over turns, pauses, camera moves and offscreen lines. An 85-second CPU rehearsal kept all 16 quotes and a key handoff across two planning calls. It used 17 shots and an editable Blender stage.
- The series carries forward faces, voices, clothing, sets, camera views and props. In [The Guest](../TakeFive/examples/spare-key/01.txt), `View Eli:` puts Eli by the stairs and June by the desk. Night Desk uses the automatic reverse angle, with the lift behind Nora and a telephone behind Leon. [Its first command](../TakeFive/README.md#reproduce-night-desk) recasts June and Eli and selects the original walking guide.
- H3 uses the recording directly. Static singles use FL2VA here. Selected moves use REF2VA with the Blender guide. In a [controlled test](../TakeFive/films/review/h3-voice-delay.mp4), shifting the audio by 36 frames moved the mouth response 35–37 frames. [Method and limitations](../TakeFive/generation/SPEECH.md#does-the-recording-control-the-mouth)
- A writer can declare a prop once and tag each visible appearance, such as `@envelope`. The [continuity tests](production.md#continuity-and-selective-edits) also cover adding a scene, changing a single line and changing one costume. Changing one camera lens in a Blender test altered that one H3 job. The other guides and audio stayed unchanged.
- Planning was committed first in `dd85893`. All 90 automated tests passed. All 5,567 frames decoded. Checks covered 78 dialogue lines, 46 speaking shots, the actual soundtrack and sampled images. The [measurements](production.md#current-native-h3-releases) include known weak spots. Night Desk 2 uses one selected alternate for Nora’s line about the seal. The command reproduces that choice.

## When you return

1. **Watch the two long cuts first.** Check June’s push-in in episode three, Eli reading the times in episode four, and the pace of the short replies in Night Desk. Treat these as rough cuts. Voice delivery, gaze, hand contact and prop geometry can still vary.
2. **Try a writer-led episode.** Save the continuation as `TakeFive\examples\spare-key\05.txt`. June and Eli are in the suite. The key is at the corridor lock, June has Rose’s envelope, and the last question is “Where’s my son?” Keep the existing names and prop IDs. Run option **2** to check timing and cuts, then **1** for a quick native movie and **3** for a production export.
3. **Polish only the weak shots.** Change text or camera direction first. Use `--sample`, `--retake`, `--restage`, a recording or an edited Blender guide when needed. The [controls](../TakeFive/README.md#choose-what-to-render) keep unrelated takes intact.

## Later, if work resumes

First test the full workflow with a partner writing a fresh episode unaided. Improve dialogue timing, short pauses, eyelines and physical handoffs where that test exposes friction. Once those are repeatable, extend the same cut-based workflow to two or three minutes and check continuity across a longer run. The one-minute productions used screenplays. Longer Qwen prose has reached the voiced rehearsal stage. A three-minute finished episode remains untested.

Keep `TakeFive\output`, `work` and `runtime` together on this machine. They contain editable projects, cache entries and local models needed to continue or regenerate selected shots.
