# TakeFive production notes

The [December 15 release table](progress.md#earlier-releases-from-december-15) links to the six original native H3 exports. Use the [episode launcher](../TakeFive/README.md#produce-a-vertical-series) on this Windows workstation. Each command starts with a UTF-8 screenplay. The production versions use `--score` for a clean vertical picture and stereo music mix. The launcher prints the final MP4 path.

## Current native H3 releases

For the four December 20 studio cuts, use [the new films and commands](studio-results.md).
They include two one-minute episodes of Second Slice and two short
continuations of The Spare Key. The remaining notes here
cover the original six films.

All six files in the [release table](progress.md#earlier-releases-from-december-15) are 9:16 H.264, 24 frames per second with 48 kHz stereo AAC. The four short exports use 352 × 640 generation, 360 × 640 masters and 720 × 1280 delivery. The two longer ones use 576 × 1024 generation and 1080 × 1920 delivery. The resolution increase happens during encoding. Captions are off. The score and dialogue are mixed in the exported movies.

Use the [numbered launcher for The Spare Key](../TakeFive/README.md#produce-a-vertical-series) or [the two Night Desk commands](../TakeFive/README.md#reproduce-night-desk). A new project can start with an empty actor library. The Night Desk commands use the saved June and Eli actors. The archive at `films/spare-key/earlier-musetalk` preserves the previous four releases. The files in `h3-dialogue` match the new main copies. Ignore the older local `native-h3` comparison folder for playback.

### Launch and replay

From `F:\film-pipeline\TakeFive`, these commands put the checked movies into `Watch\spare-key` and `Watch\night-desk`. The existing local actors `june` and `eli` are included in the project. For a new show the launcher can create the cast automatically.

~~~powershell
.\Make-Episode.cmd .\examples\spare-key\01.txt .\examples\spare-key\02.txt --preview
.\Make-Episode.cmd .\examples\spare-key\03.txt .\examples\spare-key\04.txt --score
.\Make-Episode.cmd .\examples\night-desk\01.txt --preview --seed 7180 --cast Nora=june --cast Leon=eli --guide shot001=.\examples\night-desk\nora-walk.mp4
.\Make-Episode.cmd .\examples\night-desk\02.txt --preview --seed 7181 --retake shot002=718102
~~~

I checked the hashes of all six Watch copies against the releases. The two long movies reused their verified full-size exports. Both pilots reused all five shots apiece. Night Desk 1 retained the approved walking picture with SHA-256 starting `22631b415906943c`. For Night Desk 2, `--retake shot002=718102` changed just the second picture. The script, dialogue, mix, stage and continuity were identical. The original stays under `output\series\night-desk\e02\65992acd6d05068a`. The planner titled both episodes “Midnight Liar”. The second release uses the filename `02-the-will.mp4` to distinguish them.

### Render costs

One local 16 GB RTX 4060 Ti, no paid inference. The selected times include the original generation time of reused shots. All speech animation is part of H3. The selected job receipts list zero seconds for separate mouth generation. Development counts the measured GPU stages for native revisions, including retries and the interrupted episode three run. It excludes waiting for the GPU, planning, Blender, assembly, separate experiments and the earlier MuseTalk releases. These two accounting methods overlap. Reusing previously generated photos and silent reactions can make development time shorter than the total for selected jobs. Do not add the columns together.

| Episode | FLUX s | H3 s | Selected | Export s | Development stages | GPU Wh |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| The Guest | 118.03 | 464.90 | 9m 43s | 5.26 | 13m 32s | 21.59 |
| Something Borrowed | 54.82 | 474.43 | 8m 49s | 6.32 | 11m 47s | 19.16 |
| The Last Page | 201.05 | 3833.23 | 1h 07m 14s | 21.85 | 1h 11m 13s | 130.41 |
| Six Minutes | 304.10 | 4467.03 | 1h 19m 31s | 27.28 | 1h 04m 45s | 139.02 |
| Night Desk 1 | 93.71 | 504.04 | 9m 58s | 5.73 | 27m 29s | 38.92 |
| Night Desk 2 | 58.29 | 394.19 | 7m 32s | 4.64 | 14m 28s | 18.66 |

- The Spare Key took **2h 45m 18s** for selected work and 60.71 s for exports. The recorded development stages took 2h 41m 18s and 0.310 kWh.
- Night Desk took **17m 30s** for selected work and 10.37 s for exports. The recorded development stages took 41m 57s and 0.058 kWh.
- Across all six, selected work totaled **3h 02m 48s**. The board meter recorded 0.368 kWh across 3h 23m 15s of development. It covers the GPU, including any concurrent GPU use. The computer's full power draw and electricity rate are unknown.
- The highest sampled board allocation was 16,283 MiB during the interrupted run. Keep other GPU models unloaded on this card. In episode three, the retry kept seven completed shots. The Blender steering input for full-size footage now uses the smaller guide grid while the photograph and final video stay at production size.

### Picture, sound and continuity

| Episode | Revision | Export | Frames | Speaking shots | Lowest audio match | Mouth peaks within 2 frames |
| --- | --- | --- | ---: | ---: | ---: | ---: |
| The Guest | `7e7ed6402d5bbcaa` | `0d5d95f46ce6622e` | 505 | 5 | 0.9904 | 5/5 |
| Something Borrowed | `12f4e10116cf2aae` | `6c4bc4a055533665` | 529 | 4 | 0.9872 | 4/4 |
| The Last Page | `d4455e373cdfc43a` | `40a99d0e6b0b96b4` | 1620 | 14 | 0.9872 | 11/14 |
| Six Minutes | `974b75249ecd0b6d` | `020ab5b6206e4a5b` | 1953 | 15 | 0.9875 | 14/15 |
| Night Desk 1 | `d912da972d86a243` | `1e0d2f2ef88a8e95` | 480 | 4 | 0.9473 | 2/4 |
| Night Desk 2 | `9348099e035948e0` | `be01e4eeb45f4cbf` | 480 | 4 | 0.9915 | 2/4 |

All 5,567 video frames decoded. I listened to the exported mixes and inspected sampled frames, mouth motion, cuts and reference continuity. The audio match compares each dry recording with its scheduled position in the decoded soundtrack. It checks placement. The last column compares mouth opening with speech energy over each shot. The tracker detected one face on 4,720 of 4,720 frames in speaking shots. Those checks cannot certify phoneme accuracy. [Controlled voice delay test](../TakeFive/generation/SPEECH.md#does-the-recording-control-the-mouth)

The Spare Key kept the same recordings in all four episodes. Every one of the 38 speaking shots has a different edit hash from the corresponding MuseTalk shot. In episode three all 14 speaking shots use native H3. The three listening and detail shots retained their exact edits. In episode four the script has Eli reach for his bow tie and changes his wardrobe to an open collar on his next appearance. The faces, voices and stored set images carry through the transition. The [key and red fob](../TakeFive/films/spare-key/key-continuity.jpg) appear under June's chin, between her fingers, in her palm and hanging at the lock. A separate show uses [one sealed envelope](../TakeFive/films/night-desk/envelope-continuity.jpg) across three shots. The handoff happens across a cut. Its proportions change slightly.

Camera and performance still need a human pass. The second Spare Key episode pushes in on June looking at the key, and episode three's guided close-up on June is stronger than the written move. Inspect episode four shot 18 in particular. Eli looks down as he reads the times. His lips move but the measured match to speech is weak. In Night Desk, Leon looks well above Nora's likely eyeline and a few short replies leave long pauses. The local Piper voices have a limited emotional range.

### Recheck the installed movies

Run in PowerShell from `F:\film-pipeline\TakeFive`. These point to the actual project receipts used for release. A cache hit on a later software revision can have a different folder ID.

~~~powershell
$python = '.\runtime\inference-env\Scripts\python.exe'
& $python -B -m unittest discover -s tests
if ($LASTEXITCODE) { throw 'Test failure' }
$cuts = @(
    'spare-key\e01\7e7ed6402d5bbcaa\exports\0d5d95f46ce6622e'
    'spare-key\e02\12f4e10116cf2aae\exports\6c4bc4a055533665'
    'spare-key\e03\d4455e373cdfc43a\exports\40a99d0e6b0b96b4'
    'spare-key\e04\974b75249ecd0b6d\exports\020ab5b6206e4a5b'
    'night-desk\e01\d912da972d86a243\exports\1e0d2f2ef88a8e95'
    'night-desk\e02\9348099e035948e0\exports\be01e4eeb45f4cbf'
)
$movies = foreach ($cut in $cuts) {
    Join-Path '.\output\series' "$cut\episode.mp4"
}
& $python -B -m takefive.review --costs --prop key --sheet .\work\check-key.jpg $movies[0..3]
if ($LASTEXITCODE) { throw 'Spare Key verification failed' }
& $python -B -m takefive.review --costs $movies[4]
if ($LASTEXITCODE) { throw 'Night Desk opening verification failed' }
& $python -B -m takefive.review --costs --prop envelope --sheet .\work\check-envelope.jpg $movies[5]
if ($LASTEXITCODE) { throw 'Night Desk handoff verification failed' }
foreach ($movie in $movies) {
    $project = Split-Path -Parent (Split-Path -Parent (Split-Path -Parent $movie))
    & .\runtime\sync\python.exe -I -B .\generation\review_sync.py $project --video $movie
    if ($LASTEXITCODE) { throw "Speech check failed for $movie" }
    & .\runtime\sync\python.exe -I -B .\generation\review_camera.py $project
    if ($LASTEXITCODE) { throw "Camera check failed for $movie" }
}
~~~

## Earlier MuseTalk editions

The following figures and revision IDs describe the first release, before native H3 dialogue was working reliably. The [current handoff](progress.md) lists the native H3 replacements. The camera experiment below used the earlier reference recipe.

### Earlier render costs

Local RTX 4060 Ti with 16 GB of VRAM. No paid inference services were used. Times in the three job columns are seconds spent on the selected FLUX stills, H3 footage and MuseTalk passes. Reused jobs retain their original generation times. The export column is the separate CPU encoding and audio pass for the clean release.

| Episode | Stills | H3 | Speech | Total selected | Export | Development stages | GPU energy |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 1 | 103.48 | 494.64 | 45.62 | 10m 44s | 6.11 s | ≥16m 11s | ≥14.19 Wh |
| 2 | 60.92 | 460.19 | 37.85 | 9m 19s | 6.38 s | 15m 28s | 18.55 Wh |
| 3 | 201.05 | 2537.67 | 142.88 | 48m 02s | 26.87 s | 92m 22s | 149.40 Wh |
| 4 | 304.10 | 3049.38 | 160.21 | 58m 34s | 32.54 s | 86m 06s | 138.27 Wh |

Selected jobs took **2h 06m 38s** in total. The four phone exports took another 71.90 seconds. The development stages accounted for at least 3h 30m and 0.320 kWh of GPU energy. Peak board memory was 15,908 MiB.

Development sums the recorded GPU stages for each episode across revisions, including startup, tests, discarded takes, staging checks and retries. It excludes the GPU queue, CPU planning, assembly, separate experiments and replay runs. The earliest pilot jobs preceded the meter. Their available job times and partial run receipts give lower bounds. Energy measures the graphics board during these stages and can include other GPU work. Whole-machine electricity and a tariff were unavailable.

A one-shot correction to episode three took 285.73 seconds in the three stages and 6.41 Wh. Thirteen speaking shots reused their mouth renders, three shots needed no speech pass and only one shot needed new footage. No intermediate files were edited.

## Fixed camera test

The October 28 graphics card scene in `overflow/local-film-jobs/20261028-020933-cb5b4077` held its framing within 0.5% in both segments. Its prompt fixed the tripod position, lens, distance and background while allowing expressions and small gestures. This archived scene is only a reference. TakeFive runs without it.

I tested that direction on episode three, shot 3, holding the starting picture, recording, duration and H3 seed `543569392` constant.

| Raw H3 take | Peak apparent scale |
| --- | ---: |
| Original | 1.732× |
| Tripod direction alone | 1.599× |
| Same direction with the opening reference at frames 0 and 51 | 1.001× |

The earlier reference recipe repeats the composition two thirds of the way through an explicitly locked single. The voice runs uninterrupted. In shot 15, the original 3.05× move lost June. The revised shot held her face for all 117 frames. In shot 11 the hotel window appeared to slide up behind her. Changing one camera line kept the other 16 shots and all 25 recordings.

These figures are optical flow estimates on the original takes. A moving face can influence the result. Check background details and performance as well. On a shot with a Blender guide the guide controls movement after the opening frame.

The first pilot also tested “The camera stays still.” in an action line. With the script, still and motion seed held constant, peak apparent scale in shot 4 fell from 1.807× to 1.003× in the edited clips. Both upper lamps stay in place. The four other clips and six voice recordings matched byte for byte. In episode two, Eli's confession went from 1.935× to 1.005×. In episode four, the tighter direction kept the camera on his reaction to the necklace and reduced 2.256× to 1.025×.

## Continuity and selective edits

[Return Ticket](../TakeFive/output/series/return-ticket/e01/cbda5f7fc02318fc/film.mp4) tests the clerk and passenger story from the [plan](implementation-plan.md). The [booking hall](../TakeFive/examples/continuity/booking-hall.txt) starts with an empty cast. The [platform](../TakeFive/examples/continuity/platform.txt) extends that original cut. [Run both scripts](../TakeFive/README.md#cast-a-returning-actor-or-extend-a-cut) from TakeFive.

Nora's last 0.55 seconds continue over Owen looking down. His entire listening guide is silent. The orange ticket with a black star passes to him and reappears on the platform. The ticket changes proportions slightly. He keeps the same face, mustache and yellow coat. All 266 frames have exact 24 fps timestamps.

| Independent change from the booking hall | Actual effect | Stage time | Board energy |
| --- | --- | ---: | ---: |
| Replace “ten years” with “one year” | Only Nora's recording and shot 1 changed | 146 s | 2.14 Wh |
| Replace “Mustard yellow” with “Cobalt blue” | Only Owen's shot 2 changed. Both other shots and all speech matched | 158 s | 1.90 Wh |
| Append the platform after restoring the original | Shot 4 added. All three cut hashes and the first 368,000 audio samples matched | 188 s | 2.74 Wh |

The ticket runs including the first render used 15m 13s and 13.34 Wh in measured stages. [Last Train](../TakeFive/output/series/last-train/e01/cdb17f4a0d9459ac/film.mp4) tests recasting June as Iris in a navy uniform with a Blender guide and timed dialogue. Its measured stages took 6m 00s and 6.06 Wh. These are separate from the episode totals.

## Earlier release checks

The four scripts produced 191.96 seconds across 48 cuts. Each release is a 9:16 H.264 MP4 with 24 fps video and stereo 48 kHz AAC. The two pilots were generated at 352 × 640, mastered at 360 × 640 and upscaled to 720 × 1280. Episodes three and four were generated at 576 × 1024 and upscaled to 1080 × 1920. Each measured −16.0 LUFS integrated. The highest true peak was −1.9 dBTP.

| Episode | Revision | Export | Frames | Speaking shots | Lowest dialogue match |
| --- | --- | --- | ---: | ---: | ---: |
| 1 | `78295b365e52e61b` | `b34ec20a22dc148f` | 505 | 5 | 0.9904 |
| 2 | `c41178182d17cb39` | `a765663fcc5d694d` | 529 | 4 | 0.9872 |
| 3 | `c5ba294794016d5d` | `64fe0083b267f59c` | 1,620 | 14 | 0.9872 |
| 4 | `ab60a3ca175a559c` | `5c58cfbecdda6efd` | 1,953 | 15 | 0.9875 |

Run these checks in PowerShell from `TakeFive` on this workstation. Use the receipt folders for the checks. The archived MuseTalk copies are under `films/spare-key/earlier-musetalk`.

~~~powershell
$python = '.\runtime\inference-env\Scripts\python.exe'
& $python -B -m unittest discover -s tests
if ($LASTEXITCODE) { throw 'Test failure' }
$cuts = @(
    'e01\78295b365e52e61b\exports\b34ec20a22dc148f'
    'e02\c41178182d17cb39\exports\a765663fcc5d694d'
    'e03\c5ba294794016d5d\exports\64fe0083b267f59c'
    'e04\ab60a3ca175a559c\exports\5c58cfbecdda6efd'
)
foreach ($cut in $cuts) {
    $file = Join-Path '.\output\series\spare-key' "$cut\episode.mp4"
    & $python -B -m takefive.review --costs $file
    if ($LASTEXITCODE) { throw "Review failed for $cut" }
}
~~~

The archived replay used the earlier scripts and model setup. For a separate replay of the current workflow, append `--out .\work\release-replay\series --library .\work\release-replay\actors` to each of the four production commands. These directories started empty during the earlier verification. No new image, video or lip generation ran. SHA-256 matched for the portraits, all 48 edits, 70 WAV recordings, four masters and four scored exports. The shot plans and continuity records matched too. A cold generation on another model or driver can differ.

The review decodes both streams and checks each timestamp, visible speaker guide and recorded line. Dialogue match compares the waveform of the dry recording with the decoded mix at the exact scheduled sample. The score measures audio alignment. It cannot certify pronunciation or phoneme-level lip sync. I listened to the mixes and inspected sampled frames and mouth sequences. All 2,093 voiced frames in the 38 speaking shots had a tracked face. The three dialogue bridges end on the listener or prop without assigning that voice to another actor.

## Notes on the earlier editions

- The writer supplies the next events. The series preserves the cast, voices, costumes, sets, props and history. It does not decide whether a new plot twist contradicts an older one.
- Kristin and Ryan are synthetic English voices. Delivery can sound even under pressure. Beards, side angles and close-ups can soften or exaggerate lips. A shot with both actors speaking is split into singles.
- Camera movement is generative. In the earlier recipe, locked singles had a second framing reference. Inserts can drift. The camera pushes toward the hospital bands in episode four. Their colors and the dialogue identify them. Small text, precise hand contact and the geometry of props can vary.
- Captions are optional after the edit. Use `--social` on a completed revision. The releases use `--score`. The local models, production receipts and caches stay on the workstation. The release MP4s, scripts and actor library are in Git.
