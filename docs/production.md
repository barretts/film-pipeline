# TakeFive production notes

Run the [four Make-Film commands](../TakeFive/README.md#produce-a-vertical-series) in order on the installed Windows workstation. Each starts with one UTF-8 screenplay. The production versions use `--score` for a clean vertical picture and a stereo music mix. The browser-free local workflow writes its final MP4 path to the console. The [release table](progress.md#verified-episodes) links directly to each checked export.

## Earlier MuseTalk editions

The following figures and revision IDs describe the first release. The [current handoff](progress.md) lists the native H3 replacements. The camera experiment below used the earlier reference recipe.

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

For a separate replay, append `--out .\work\release-replay\series --library .\work\release-replay\actors` to each of the four production commands. These directories started empty during verification. No new image, video or lip generation ran. SHA-256 matched for the portraits, all 48 edits, 70 WAV recordings, four masters and four scored exports. The shot plans and continuity records matched too. A cold generation on another model or driver can differ.

The review decodes both streams and checks each timestamp, visible speaker guide and recorded line. Dialogue match compares the waveform of the dry recording with the decoded mix at the exact scheduled sample. The score measures audio alignment. It cannot certify pronunciation or phoneme-level lip sync. I listened to the mixes and inspected sampled frames and mouth sequences. All 2,093 voiced frames in the 38 speaking shots had a tracked face. The three dialogue bridges end on the listener or prop without assigning that voice to another actor.

## Notes on the earlier editions

- The writer supplies the next events. The series preserves the cast, voices, costumes, sets, props and history. It does not decide whether a new plot twist contradicts an older one.
- Kristin and Ryan are synthetic English voices. Delivery can sound even under pressure. Beards, side angles and close-ups can soften or exaggerate lips. A shot with both actors speaking is split into singles.
- Camera movement is generative. In the earlier recipe, locked singles had a second framing reference. Inserts can drift. The camera pushes toward the hospital bands in episode four. Their colors and the dialogue identify them. Small text, precise hand contact and the geometry of props can vary.
- Captions are optional after the edit. Use `--social` on a completed revision. The releases use `--score`. The local models, production receipts and caches stay on the workstation. The release MP4s, scripts and actor library are in Git.
