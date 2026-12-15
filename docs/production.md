# The Spare Key production notes

Run the [four Make-Film commands](../TakeFive/README.md#produce-a-vertical-series) in order on the installed Windows workstation. Each starts with one UTF-8 screenplay. The production versions use `--score` for a clean vertical picture and a stereo music mix. The browser-free local workflow writes its final MP4 path to the console. The [release table](progress.md#verified-episodes) links directly to each checked export.

## Render costs

Local RTX 4060 Ti with 16 GB of VRAM. No paid inference services were used. Times in the three job columns are seconds spent on the selected FLUX stills, H3 footage and MuseTalk passes. Reused jobs retain their original generation times. The export column is the separate CPU encoding and audio pass for the clean release.

| Episode | Stills | H3 | Speech | Total selected | Export | Development stages | GPU energy |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 1 | 103.48 | 494.64 | 45.62 | 10m 44s | 6.11 s | ≥16m 11s | ≥14.19 Wh |
| 2 | 53.57 | 454.66 | 38.84 | 9m 07s | 6.50 s | 10m 22s | 13.01 Wh |
| 3 | 201.05 | 2537.67 | 142.88 | 48m 02s | 25.37 s | 92m 22s | 149.40 Wh |

Development sums the recorded GPU stages for each episode across revisions, including startup, tests, discarded takes, staging checks and retries. It excludes the GPU queue, CPU planning, assembly, separate experiments and replay runs. The earliest pilot jobs preceded the meter. Energy measures the graphics board during these stages and can include other GPU work. Whole-machine electricity and a tariff were unavailable.

A one-shot correction to episode three took 285.73 seconds in the three stages and 6.41 Wh. Thirteen speaking shots reused their mouth renders, three shots needed no speech pass and only one shot needed new footage. No intermediate files were edited.

## Fixed camera test

The October 28 graphics card scene in `overflow/local-film-jobs/20261028-020933-cb5b4077` held its framing within 0.5% in both segments. Its prompt fixed the tripod position, lens, distance and background while allowing expressions and small gestures. This archived scene is only a reference. TakeFive runs without it.

I tested that direction on episode three, shot 3, holding the starting picture, recording, duration and H3 seed `543569392` constant.

| Raw H3 take | Peak apparent scale |
| --- | ---: |
| Original | 1.732× |
| Tripod direction alone | 1.599× |
| Same direction with the opening reference at frames 0 and 51 | 1.001× |

The production rule repeats the composition two thirds of the way through an explicitly locked single. The voice runs uninterrupted. In shot 15, the original 3.05× move lost June. The revised shot held her face for all 117 frames. In shot 11 the hotel window appeared to slide up behind her. Changing one camera line kept the other 16 shots and all 25 recordings.

These figures are optical flow estimates on the original takes. A moving face can influence the result. Check background details and performance as well. On a shot with a Blender guide the guide controls movement after the opening frame.

The first pilot also tested “The camera stays still.” in an action line. With the script, still and motion seed held constant, peak apparent scale in shot 4 fell from 1.807× to 1.003× in the edited clips. Both upper lamps stay in place. The four other clips and six voice recordings matched byte for byte.

## Continuity and selective edits

[Return Ticket](../TakeFive/output/series/return-ticket/e01/cbda5f7fc02318fc/film.mp4) tests the clerk and passenger story from the [plan](implementation-plan.md). The [booking hall](../TakeFive/examples/continuity/booking-hall.txt) starts with an empty cast. The [platform](../TakeFive/examples/continuity/platform.txt) extends that original cut. [Run both scripts](../TakeFive/README.md#cast-a-returning-actor-or-extend-a-cut) from TakeFive.

Nora's last 0.55 seconds continue over Owen looking down. His entire listening guide is silent. The orange ticket with a black star passes to him and reappears on the platform. The ticket changes proportions slightly. He keeps the same face, mustache and yellow coat. All 266 frames have exact 24 fps timestamps.

| Independent change from the booking hall | Actual effect | Stage time | Board energy |
| --- | --- | ---: | ---: |
| Replace “ten years” with “one year” | Only Nora's recording and shot 1 changed | 146 s | 2.14 Wh |
| Replace “Mustard yellow” with “Cobalt blue” | Only Owen's shot 2 changed. Both other shots and all speech matched | 158 s | 1.90 Wh |
| Append the platform after restoring the original | Shot 4 added. All three cut hashes and the first 368,000 audio samples matched | 188 s | 2.74 Wh |

The ticket runs including the first render used 15m 13s and 13.34 Wh in measured stages. [Last Train](../TakeFive/output/series/last-train/e01/cdb17f4a0d9459ac/film.mp4) tests recasting June as Iris in a navy uniform with a Blender guide and timed dialogue. Its measured stages took 6m 00s and 6.06 Wh. These are separate from the episode totals.
