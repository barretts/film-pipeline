# Editable production trials

[Studio guide](../TakeFive/STUDIO.md) · [Plan](editable-production-plan.md) · [Acceptance checks](editable-production-checks.md) · [Work log](progress.md)

These results are from the local installation on 21 December 2026. The links to Projects, work and output open local files outside Git. Use the film to judge the story. The rehearsal shows the intended performance. A clear rehearsal can still produce a poor take.

## Reproduce a first cut

Use PowerShell in `F:\film-pipeline\TakeFive`. The local profile uses Gemma 4 26B A4B for text direction, Blender, FLUX.2 Klein for photos, local speech, and MiniMax H3 with its own lip sync. Qwen3-VL checks images locally. All these trials used 360 × 640 preview pictures at 24 frames per second and 48 kHz audio. No API fees were incurred. Live paid direction remains untested on this material.

~~~powershell
.\Open-Studio.cmd
~~~

For the same workflow in the terminal, choose one of the inputs below. Running a new story creates a numbered folder. An identical request can reuse earlier direction and media. Keep the folder reported by the command. Add `--through guides` or `--through frames` to pause before photos or video. Resume from the selected folder with `--project <folder> --render-changes`. Rebuilding with changed renderer code is a separate test.

~~~powershell
.\Make-Episode.cmd --editable .\examples\pump-four\01.txt --series pump-four-store --preview --director-model local --floor-plan .\examples\pump-four\store.layout.json
.\Make-Episode.cmd --editable .\examples\pump-four\01.txt --series pumps-at-sunset --preview --director-model local
.\Make-Episode.cmd --editable .\examples\alternate-stop\01.txt --series last-stop-test --preview --director-model local
.\Make-Episode.cmd --editable .\examples\overdue\01.txt --series overdue --preview --director-model local
.\Make-Episode.cmd --editable .\examples\something-borrowed\01.txt --series something-borrowed --preview --director-model local
.\Make-Episode.cmd --editable .\examples\lot-nine\01.txt --series lot-nine --preview --director-model local
.\Make-Episode.cmd --editable .\examples\last-curtain\01.txt --series last-curtain --preview --director-model local
~~~

[Pump Four script](../TakeFive/examples/pump-four/01.txt) · [Paraphrase](../TakeFive/examples/alternate-stop/01.txt) · [Reusable layout](../TakeFive/examples/pump-four/store.layout.json) · [Local sketch editor](../TakeFive/Layouts/Pump-Four/layout.html)

The 7.6 × 4.75 m footprint is an estimate. The red arrow on the original drawing indicates the way to the restroom. The layout file captures the interpretation with a diagonal counter. To try automatic interpretation instead, attach the original drawing and note the arrow's meaning. The drawing-only trial missed a small fixture and misread one label.

## Phone copies

[Afterimage 1](../TakeFive/Watch/afterimage/01-preview.mp4) · [Afterimage 2](../TakeFive/Watch/afterimage/02-preview.mp4) · [Pump Four without a drawing](../TakeFive/Watch/pumps-at-sunset/01-preview.mp4) · [Pump Four with the sketch](../TakeFive/Watch/pump-four-store/01-preview.mp4) · [Studio controls](../TakeFive/STUDIO.md#save-or-share-a-finished-cut)

Each 720 × 1280 copy is a 24 fps upscale with stereo AAC. The master pictures are still 360 × 640. The first two copies measured −16.2 and −16.1 LUFS and the two Pump Four cuts measured −16.2 and −16.3 LUFS. Picture and audio lengths were checked after encoding. Chrome at 390 px and desktop width downloaded the [earlier episode 1](../TakeFive/work/editable/phone-first-phone.png) and [episode 2](../TakeFive/work/editable/phone-episode2.png) with identical checksums to the verified phone files. The [optional captions](../TakeFive/work/editable/phone-captions-check.jpg) were tested on a separate copy. The plain movie remains in the production folder. No posts or uploads were made.

## What failed in earlier cuts

| Test and retained first evidence | Duration | Measured GPU Wh | Viewing result |
|---|---:|---:|---|
| [R1 original prose](../TakeFive/output/series/pumps-at-sunset/e01/9fcad17dcb8eaa1c/film.mp4) | 26.46 s | 33.318 | The speaker assignment and scanner direction failed. |
| [R1 later trial](../TakeFive/output/series/pumps-at-sunset/e01/b8e39b27b92cb765/film.mp4) | 26.46 s | 32.140 | Improved dialogue and payment. Exit direction and location failed. |
| [Drawing, before the camera change](../TakeFive/output/series/pump-four-drawing/e01/ada767f24fdc0b21/film.mp4) | 25.08 s | 14.186 | Five of nine clips reused. Correct words, weak object continuity. The drink grows and lies on its side during checkout. |
| [R2 The Overdue Book](../TakeFive/output/series/overdue/e01/046ea5a677bf5ff5/film.mp4) | 11.63 s | 17.132 | Unprepared [library script](../TakeFive/examples/overdue/01.txt). The stamp reaches the book and leaves a red mark. Its shape changes during the action, and the tabletop shifts during the opening. |
| [R3 early Afterimage](../TakeFive/output/series/afterimage/e01/4014c0483078796b/film.mp4) | 24.33 s | 30.516 | Both actors and the five lines are clear. A window and the envelope's location contradict the script. |

In the drawing trial the Blender can was 13 cm high and upright. A close product reference and a near-vertical view gave the photo model conflicting scale and orientation cues. See the [comparison](../TakeFive/work/editable/can-height-compare.jpg). The revised shelf photo uses nearby products for scale. Cameras look down or up from one side. The scanner view in the [angled rehearsal](../TakeFive/output/series/pump-four-store/e01/d0a0e5c1bb11fda4/blocking/preview.mp4) has 30.43° of pitch.

### Camera angles through the motion

[Pump Four](../TakeFive/work/editable/store-camera-review.mp4) and [Lot Nine](../TakeFive/work/editable/lot-camera-review.mp4) compare the planned movement on the left with the film on the right. Pitch is measured in Blender. The finished film supplies the only audio. All frames in both columns were checked against the source movies after encoding. See the [602-frame](../TakeFive/work/editable/store-camera-review.json) and [263-frame](../TakeFive/work/editable/lot-camera-review.json) measurements. On the original films in Studio choose **Compare** to pause, scrub or jump to any shot.

The [Blender check](../TakeFive/work/editable/angle-frame-review.json) read each camera transform and animated head pose in the saved scenes at all 8,346 frames. The sample includes multiple versions of a story. It covers 120 shots in 13 versions, with 15 moving cameras and 68 speaking shots. Absolute pitch was 4.33°–47.41°. The smallest horizontal departure from either room axis was 2.38°. Speaker faces stayed at least 12.6° from head-on, with zero horizon roll. In the nine-shot sketch cut, pitch was 5.14°–41.41° and the smallest room-axis offset was 7.06°.

The [sketch movie](../TakeFive/work/editable/turns-20d8742fed537b93.json) and [prose movie](../TakeFive/work/editable/turns-68b39f43c35b883a.json) each have 107 frames in the two speaking shots. The measured nose direction agreed with the planned side throughout. The same check on the [rejected reply](../TakeFive/work/editable/turns-92214a0dacc08523.json) found 58 of 58 frames reversed. Across ten reviewed films, 3,242 of 3,285 speaking-shot frames had a detectable head on the intended side. The other 43 were undetected. A slight turn can still feel frontal, as seen in [Afterimage 3](../TakeFive/work/editable/turns-d4b6ef17b417ed0b.json) shot 2. These measurements do not establish eye contact or exact lens matching in a generated frame.

The local visual reviewer misclassified known sideways cans. Its uncertainty flags are prompts for inspection. Local speech recognition, movement and alignment measurements are supporting evidence. A lag estimate derived from mouth opening and speech amplitude is noisy, particularly on short lines.

The movie review also measures the bell, scanner and payment chirp in the decoded soundtrack at the scheduled sample. A waveform match close to 1 indicates the tone landed on time. A missing value means the effect has no reproducible template, no exact time or too little isolated sound to measure. Watch the picture at the same instant to check what caused the sound. An extended episode carries both sections' cues on one timeline.

### Action review on the actual payment

The original local reviewer called both a tap and an unrelated smiling woman uncertain. With the camera cuts in the same question it also rejected an accurately described tap. The revised check judges the current strip alone. A separate observation describes any shared subject in the adjacent shot. The raw frame numbers and image hashes are saved with each decision.

| Test with the same preceding reaction | Local Qwen3-VL verdict |
|---|---|
| [Real tap](../TakeFive/work/editable/verified-visual-review/actual-payment/visual/shot007.jpg) | [Match](../TakeFive/work/editable/verified-visual-review/actual-payment/performance-review.json) |
| [Smiling customer instead of tap](../TakeFive/work/editable/verified-visual-review/actor-instead-of-payment/visual/shot007.jpg) | [Mismatch](../TakeFive/work/editable/verified-visual-review/actor-instead-of-payment/performance-review.json) |
| [Picking up a can instead of tapping a card](../TakeFive/work/editable/verified-visual-review/pickup-instead-of-tap/visual/shot007.jpg) | [Mismatch](../TakeFive/work/editable/verified-visual-review/pickup-instead-of-tap/performance-review.json) |
| Vision off | [Unavailable](../TakeFive/work/editable/verified-visual-review/unavailable/performance-review.json) |

An additional direction check is independent of the image model. The [wrong-way reply](../TakeFive/work/editable/eyeline-duo.jpg) looks right in all 58 frames even though the guide looks left. Across six completed films the new screen direction check flagged that opening alone in 20 speaking shots. It measures nose displacement between the cheeks. A head turn can differ from the eyes. The language model also named the scanner incorrectly in a separate test, so judge the moving film before accepting it.

## Prose only

[Pump Four, cut 07](../TakeFive/Projects/pumps-at-sunset/e01/cut-07/film.mp4) · [Actions](../TakeFive/work/editable/p1-cut07-events.jpg) · [Reply correction](../TakeFive/work/editable/p1-eyeline-correction.jpg) · [Conversation in motion](../TakeFive/work/editable/p1-new-dialogue.jpg) · [Measurements](../TakeFive/work/editable/review-68b39f43c35b883a.json)

The director’s two sides of the counter now agree with the finished scene. The clerk faces screen right for 49 frames and the customer faces screen left for 58. The new check asked for one replacement opening photo in shot 6. The other eight takes, all contacts, dialogue, effects and audio mix kept their previous hashes. The cut is 26.46 s with estimated mouth offsets of +1 and −2 frames. The 12.9–17.78 s dialogue window transcribes as written, including the pump number. The new revision `68b39f43c35b883a` took 221 recorded stage seconds and 3.994 Wh. Wall time was 1,645 seconds including the render queue.

### Earlier Pump Four take

[Pump Four, cut 06](../TakeFive/Projects/pumps-at-sunset/e01/cut-06/film.mp4) · [Guide and actual contacts](../TakeFive/work/editable/p1-06-events.jpg) · [Tap](../TakeFive/work/editable/p1-better-reader-h3.jpg) · [Exit](../TakeFive/work/editable/p1-better-exit-h3.jpg) · [Timing](../TakeFive/work/editable/review-92214a0dacc08523.json)

The [previous payment](../TakeFive/work/editable/p1-at-reader.jpg) obscured the reader. A [camera move](../TakeFive/work/editable/measure-table-angle.jpg) increased the projected gap between it and the standing drink from −3.88 to +9.67 px in the guide. A new exit uses the opening grip. Revision `92214a0dacc08523` kept seven shots, recording 361 stage seconds and 7.691 Wh after `64bb1f5cd1e805c1` took 1,203 and 35.130 Wh. The cut lasts 26.46 s. Both door bells, scan and payment are within half a frame of the contact markers. The estimated mouth offsets are +1 and −1 frames, with a minimum voice match of 0.9988. Full-film Whisper hallucinated repeated words in the quiet ending. The isolated dialogue matched, and the decoded ending matched the intended mix at 0.99995. Review the size of the can and the direction of the reply.

### Paraphrase with a different cast

[Script](../TakeFive/examples/alternate-stop/01.txt) · [The Filling Station](../TakeFive/Projects/last-stop-test/e01/cut-05/film.mp4) · [Guide and filmed action](../TakeFive/work/editable/p2-cut05-events.jpg) · [Dialogue and timing](../TakeFive/work/editable/review-8b901bc622ed10db.json)

The unedited angled run `8b901bc622ed10db` made nine shots in 24.50 s. It used 1,224 recorded stage seconds, 2,974 seconds elapsed, 34.780 Wh and one automatic second take of shot 8. Both lines and the pump number are correct. The minimum voice match was 0.9989. Head direction agreed throughout both lines. Estimated lip offsets were +2 and −2 frames. The four action sounds were within half a frame of their cues. The [payment](../TakeFive/work/editable/p2-view-tap.jpg) has a visible contact and green response. Maya obscures the moment she sets the can down. A [teal finish](../TakeFive/work/editable/p2-view-scan.jpg) replaces the silver body after scanning. A [second person's hand](../TakeFive/work/editable/p2-view-retrieve.jpg) appears at the pickup. The [door](../TakeFive/work/editable/p2-exit-door-contrast.jpg) changes from glass to wood and the can changes sides at the exit. Keep this example as a failed continuity test.

## Pump Four with the supplied drawing

The [25.08 s movie](../TakeFive/Projects/pump-four-store/e01/cut-04/film.mp4) is the first full angled version using the [measured layout](../TakeFive/examples/pump-four/store.layout.json). The [rehearsal](../TakeFive/Projects/pump-four-store/e01/cut-04/rehearsal.mp4) and [comparison at the nine action cues](../TakeFive/work/editable/store-events.jpg) show the approach, shelf pickup, set-down, scanner, both speakers, credit card, pickup and exit. Compare [the previous drawing trial](../TakeFive/work/editable/sketch-events.jpg). An oblique view shows the side and lid together. The photographed size varies. The can stays upright and silver with a teal design. The photo model added a screen by the terminal.

Revision `24f31af1b60a7dbe` has 602 frames. The nine first takes took 1,018 recorded stage seconds and 29.454 Wh. Elapsed time was 1,173 seconds. [Movie checks](../TakeFive/work/editable/review-24f31af1b60a7dbe.json) put the minimum voice match at 0.9994. Both speakers have visible speech. Estimated mouth offsets are +1 and −2 frames. The opening bell, scanner, payment and exit bell match at 0.395, 11.192, 17.815 and 23.235 seconds. The lowest measured tone match is 0.9971.

Cut 04 switches the can from right hand to left. The [old exit guides](../TakeFive/work/editable/door-hand-plan.jpg) hid the prop, and the door opened early. The [revised travel](../TakeFive/work/editable/store-hand-path.jpg) keeps the can in sight. At frame 566 the Blender actor pushes the door with her left hand while the right holds the can.

[Cut 05](../TakeFive/Projects/pump-four-store/e01/cut-05/film.mp4) · [Blender rehearsal](../TakeFive/Projects/pump-four-store/e01/cut-05/rehearsal.mp4) · [Same frames, stage and film](../TakeFive/work/editable/store-05-events.jpg) · [Exit sequence](../TakeFive/work/editable/store05-exit.jpg) · [Sound and lip measurements](../TakeFive/work/editable/review-158988ca4eee26e2.json)

Revision `158988ca4eee26e2` kept six shots. Shots 5, 6 and 9 took 412 more stage seconds, 667 elapsed and 10.519 Wh. The can stays vertical, fits the hand and leaves the counter in her right hand. On the way out the free arm hangs low and the door swings ahead of her. The can crosses in front of her body, obscuring her final grip. Both lines match the script when spoken numbers are normalized. Timing estimates are +1 and −2 frames. The second bell moved to 23.577 s. All four sound cues land within half a frame of the stage cues. This example uses the supplied layout and is separate from the prose-only test.

**[Watch the selected cut 06](../TakeFive/Watch/pump-four-store/01-preview.mp4)** · [Source movie](../TakeFive/Projects/pump-four-store/e01/cut-06/film.mp4) · [Stage and movie at every cue](../TakeFive/work/editable/store06-events.jpg) · [Exit in motion](../TakeFive/work/editable/store06-exit.jpg) · [Dialogue and timing](../TakeFive/work/editable/review-20d8742fed537b93.json) · [Play Blender and film side by side](../TakeFive/work/editable/store-camera-review.mp4) · [Card before, during and after the tap](../TakeFive/work/editable/selected-store-card.jpg)

Revision `20d8742fed537b93` changed the exit’s last picture and motion only. Eight clips, the stage, action cues, dialogue and mix matched cut 05 byte for byte. The final view references the earlier grip. She leaves holding the same upright can in her right hand. Her left hand is obscured when the glass door swings, so the planned push is hard to read. Both lines match, with estimated +1 and −2 frame mouth offsets. Four sound cues are within 0.47 frames of the corresponding actions. Recorded stages took 249 s and 4.875 Wh, with substantial queue time. Cumulative measured board energy for these three cuts is 44.848 Wh. The 602-frame phone export hashes to `fa5ab02fbcad…` and peaks at −1.4 dBTP.

### Production size samples

Two samples used the selected shot command with the same measured room and no preview flag. Both export H.264 and AAC at 576 × 1024, 24 fps. These are short proofs. The films below use the faster 360 × 640 preview profile.

| Sample | Frames | Stage seconds | GPU Wh | Inspection |
|---|---:|---:|---:|---|
| [Clerk over the customer's shoulder](../TakeFive/output/series/pump-four-resolution/e01/c0f00dad9922c448/samples/shot005.mp4) · [frames](../TakeFive/work/editable/speech-576.jpg) | 49 | 230.73 | 4.829 | Looks down at the scanner and back up, one face tracked through every frame, 23 voiced frames, estimated one-frame lip delay |
| [Terminal](../TakeFive/output/series/pump-four-resolution/e01/cee4ac111ef9fce3/samples/shot007.mp4) · [frames](../TakeFive/work/editable/payment-576.jpg) | 53 | 230.71 | 4.969 | Card at the terminal, green response, can upright |

~~~powershell
.\Make-Episode.cmd --editable .\examples\pump-four\01.txt --series pump-four-resolution --director-model local --floor-plan .\examples\pump-four\store.layout.json --through guides
.\Make-Episode.cmd --project .\Projects\pump-four-resolution\e01\cut-01 --sample shot005
.\Make-Episode.cmd --project .\Projects\pump-four-resolution\e01\cut-01 --sample shot007
~~~

## New locations and actions

[Something Borrowed script](../TakeFive/examples/something-borrowed/01.txt) · [Rehearsal](../TakeFive/Projects/something-borrowed/e01/cut-01/rehearsal.mp4) · [Untouched first movie](../TakeFive/Projects/something-borrowed/e01/cut-01/film.mp4) · [Box closing](../TakeFive/work/editable/borrowed-action.jpg) · [All four shots](../TakeFive/work/editable/borrow-playback.jpg) · [Sound and lip measurements](../TakeFive/work/editable/review-530e2d29522cc294.json)

A fresh bridal boutique script used only prose and existing capabilities. The first direction built the room, people, empty green ring box and closing action without custom assets or intermediate edits. The rehearsal was saved before rendering from the same folder. All four first takes were used. Revision `530e2d29522cc294` is 9.04 s, 217 frames. The measured stages took 603 s and 13.490 Wh, with 1,053 elapsed seconds including waiting. The women face each other. The arched window stays with the bride, though its trim changes. The mother braces the box with an additional hand. All three spoken lines transcribe correctly and the minimum voice match is 0.9992. The timing estimates of +3, +6 and +3 frames have weak confidence on the middle line. It has visible movement, with no claim of precise syllable sync.

[Lot Nine script](../TakeFive/examples/lot-nine/01.txt) · [First film](../TakeFive/Projects/lot-nine/e01/cut-02/film.mp4) · [Hinge in Blender](../TakeFive/work/editable/lot2-hinge.jpg) · [First and revised take](../TakeFive/work/editable/lot-hinge-guide-follow.jpg) · [Selected cut](../TakeFive/Projects/lot-nine/e01/cut-03/film.mp4) · [All five shots](../TakeFive/work/editable/lot-cut-03.jpg) · [Measurements](../TakeFive/work/editable/review-9269bc6d911769cc.json) · [Blender and film together](../TakeFive/work/editable/lot-camera-review.mp4)

The empty blue case in the auction house opened on the wrong side in the first film. The simulated base stayed still and the lid swept 102°. Using the perspective of the two staged views for the supported case restored the hinge on screen right and removed a second hand. The revised movie uses the second opening performance. Only shot 1 changed, as forecast. The four other clips, both lines, mix, stage and sound cues held their checksums. Local transcription was exact and the minimum voice match was 0.9995. The films run 10.96 s. The first took 751 stage seconds and 18.207 Wh. The revision took 240 stage seconds, 8,931 elapsed including a long queue, and 4.953 Wh.

A separate [CPU-directed rehearsal](../TakeFive/Projects/lot-nine-cpu-replay/e01/cut-01/rehearsal.mp4) tested the queue while another episode held the GPU slot. [Five camera views](../TakeFive/work/editable/lot-cpu-rehearsal.jpg) sampled at three points each had 4.33°–41.23° of pitch. The direction pass needed two new answers and used 168 seconds of local allowance. Input, contact markers, lines, effects and the mix matched the first film. The layout and coverage prompts had changed. This run stopped at the requested rehearsal.

[The Dressing Room script](../TakeFive/examples/last-curtain/01.txt) · [First movie](../TakeFive/Projects/last-curtain/e01/cut-01/film.mp4) · [Handoff rehearsal](../TakeFive/work/editable/curtain-hand-rehearsal.jpg) · [Playback](../TakeFive/work/editable/curtain-all.jpg) · [Product and hands](../TakeFive/work/editable/curtain-before-key.jpg) · [Dialogue](../TakeFive/work/editable/review-92a27972bb1186fa.json)

The first rehearsal hid a carried key near the hip. A change to the shared staging logic put both wrists at the same spot at frame 87. The resulting first full movie, `92a27972bb1186fa`, has six first takes, 341 frames, 14.21 s, 776 recorded stage seconds, 3,750 elapsed and 20.007 Wh. Three lines transcribed correctly. Estimated mouth offsets were +1, −1 and −2 frames and minimum voice match 0.9982. The handoff reads, but the key became a brass tube and a mirror went missing. Automated checks missed both. The director assigned the right Blender mesh and described a cylinder. The product photo used the words alone. This is a failed first-cut test for the prop.

In [cut 02](../TakeFive/Projects/last-curtain/e01/cut-02/film.mp4), only the two predicted shots changed, the handoff and the tighter grip. [Four other performances and the soundtrack](../TakeFive/work/editable/review-7deb8b890ab7bf2a.json) stayed identical. The [mesh, photo and both endpoints](../TakeFive/work/editable/curtain-changed-references.jpg) explain the next continuity failure. The selected asset has the tag requested by the writer. Describing the entire object as gold during photography changed the red tag. The [filmed comparison](../TakeFive/work/editable/curtain-key-improved.jpg) also shows a duplicate on the table. The changed shots took 382 stage seconds, 2,800 elapsed with the queue and 9.586 Wh. All three lines still match.

[Reference study](../TakeFive/work/editable/reference-tags.jpg), from left to right, shows the Blender model, the all-gold photograph, a result without the palette swatch and one using the art direction for surface finish. The last shows one brass key with a red tag. In the [handoff and grip study](../TakeFive/work/editable/key-poses-test.jpg), the columns show cut 02, that last photograph, the raw mesh and initialization from the entire Blender view. The second column is the new method for single-owner hand details. It uses the owner's screen side, wardrobe and the projected width. The last column produced a second tag and retained the artificial stand-in. The first pass stopped when a product-only reference was used in a mode requiring a scene view. The two jobs used 0.331 and 1.696 Wh. The forecast for the next film retained four takes. Both hand angles have the same prompts and seeds as the selected experiment.

## Afterimage

Silver Street Photo is a continuous exchange at a cream counter. Theo Park and Mara Vale are the same two people through the story. The bright red envelope changes hands. The first short took no manual intervention after launch. The first synthesis dropped the short “I” in “I buried Daniel.” The edit corrects pronunciation in Kokoro and keeps the written line intact. The table lists the exact predecessors used for the sequels. Timing measurements estimate shifts from lip opening and audio energy. They do not establish phoneme alignment.

| Film and text | Seconds | Shots | Measured GPU Wh | Observations |
|---|---:|---:|---:|---|
| [1](../TakeFive/Projects/afterimage/e01/cut-06/film.mp4) · [text](../TakeFive/examples/afterimage/01.txt) · [frames](../TakeFive/work/editable/af1c-whole-review.jpg) | 24.33 | 7 | 35.840 | The envelope goes from Theo to the counter to Mara. Her words “last April” carry over Theo's reaction. The window stays on her side. Theo's sleeves and the finish of the counter vary. Review shot 4 for speech timing and shot 5 for a slight camera shift. |
| [2](../TakeFive/Projects/afterimage/e02/cut-02/film.mp4) · [text](../TakeFive/examples/afterimage/02.txt) · [grip](../TakeFive/work/editable/af2-grip-live.jpg) | 24.00 | 8 | 40.466 | Mara holds the envelope, puts it down and Theo picks it up. He reacts while she finishes “that code.” The grip is visible. The third shot drifts and her mouth opens early during the [fourth shot](../TakeFive/work/editable/af2-at-code.jpg). |
| [3](../TakeFive/Projects/afterimage/e03/cut-02/film.mp4) · [text](../TakeFive/examples/afterimage/03.txt) · [20 shots](../TakeFive/work/editable/af3-first-movie.jpg) · [rehearsal](../TakeFive/Projects/afterimage/e03/cut-02/rehearsal.mp4) | 63.54 | 20 | 88.377 | Theo gives up the envelope as Mara pieces together who took the last picture. The cut moves to the listener during “in her coat?” and “the camera had to be.” Watch Theo's glance toward the camera in shot 2 and the moving backdrop when he [puts the envelope down](../TakeFive/work/editable/a3-transfer-position.jpg). |

Episode 1 revision `cd28cac97e0a85a9`, SHA-256 prefix `38c3a154f4`, has 584 frames, five lines and minimum audio match 0.9989. Five shots use first takes. The automatic second choices replaced shots 4 and 5. The speech timing estimate for shot 4 was still seven frames from zero. Rendering stages took 1,279 seconds out of 3,832 wall seconds including queueing. [Review observations](../TakeFive/work/editable/review-cd28cac97e0a85a9.json) include the exact film hash.

**[Selected episode 1](../TakeFive/Watch/afterimage/01-preview.mp4)** · [Earlier phone copy](../TakeFive/Watch/afterimage/Earlier/01-preview-2a84e9cbd0db31c0.mp4) · [Before and after](../TakeFive/work/editable/a1-voice-frames.jpg) · [Listener cut](../TakeFive/work/editable/a1-listener-change.jpg) · [Pronunciation](../TakeFive/work/editable/pronounce-episode-one.log) · [Final film check](../TakeFive/work/editable/review-d47a0a6b95390ca5.json)

The revised cut, `d47a0a6b95390ca5`, runs 24.50 s. Only shots 4, 6 and 7 changed, as forecast. It keeps four takes and uses one automatic retry of the question in shot 4. The revised speech on shot 6 adds four frames while the words “last April” continue over Theo. All 56 words transcribed correctly. Minimum voice-track match 0.9990. The replacement took 636 stage seconds, 832 elapsed and 17.247 Wh, bringing these two versions to 53.087 Wh. The visible mouth on shot 6 has a two-frame timing estimate. Theo's earlier question still has [early mouth motion](../TakeFive/work/editable/episode01-onset-compare.log) and the retained envelope pickup has a small camera shift. Episode 2 was made from cut 06. Its original parent stays intact. Both versions of episode 1 have the same continuity checksum `962f6ca927b9…`, final staging and six reference images.

The [first episode 2 export](../TakeFive/Projects/afterimage/e02/cut-01/film.mp4) cropped the envelope on entry. It used 33.666 Wh and 1,143 stage seconds, 1,934 elapsed. Framing the held object in the generator [corrected the opener](../TakeFive/work/editable/af2-hand-corrected.jpg) and kept seven shots. That added 4.161 Wh, 264 stage seconds and 491 elapsed. A further automatic speech comparison added 2.639 Wh, 156 stage seconds and 562 elapsed. The extra performance still had an early onset, so the selected film stayed byte-identical. [Revision d5fc4a65d576b699](../TakeFive/work/editable/review-d5fc4a65d576b699.json) has 576 frames, six lines and minimum voice match 0.9989. Local recognition split “darkroom” and heard “made” for the one-word “me.” Opening marks, prop holder, two voices, wardrobe, portraits and set match episode 1.

~~~powershell
.\Make-Episode.cmd --editable .\examples\afterimage\01.txt --series afterimage --preview --director-model local
.\Make-Episode.cmd --editable .\examples\afterimage\02.txt --continue-from .\Projects\afterimage\e01\cut-06 --preview --director-model local
.\Make-Episode.cmd --editable .\examples\afterimage\03.txt --continue-from .\Projects\afterimage\e02\cut-02 --preview --director-model local
~~~

For a new run, give each sequel the actual folder of its predecessor. The cut numbers below identify retained trials on this machine.

Episode 3 took the selected episode 2 folder as its predecessor. The [first complete film](../TakeFive/output/series/afterimage/e03/d4b6ef17b417ed0b/film.mp4) has 1,525 frames and 18 spoken lines. Recorded stages ran for 2,781 seconds, 4,922 elapsed with the queue. The automatic second take won for shot 9. The first won for shot 5, where a timing concern remains. [Movie inspection](../TakeFive/work/editable/review-d4b6ef17b417ed0b.json) found a minimum voice-track match of 0.9984. Full-track correlation with the intended mix was 0.99946. Recognition omitted two short “I” sounds and normalized numbers and a contraction. The [mouth check](../TakeFive/work/editable/a3-voice-onsets.log) found early movement in shots 3 and 5. In [shot 19](../TakeFive/work/editable/a3-line19.jpg), the short answer “I know” had a large estimated offset, though the lip movement tracked the word in the finished cut.

The [original set-down](../TakeFive/work/editable/flat-matte.jpg) enlarged the envelope and changed a shelf to a bright window. In [shot 18](../TakeFive/work/editable/a3-guide-vs-actual.jpg), Blender cropped out both wrists after the [pickup](../TakeFive/work/editable/a3-mara-pickup.jpg). The generated portrait showed empty hands. The next production uses the projected corners of flat objects and the actual wrist positions for framing. The original movie is preserved.

A controlled test kept both seeds, poses and the product photo fixed. [Enlarging the guide alone](../TakeFive/work/editable/guide-area/choices.jpg) enlarged the product and retained the invented window. The [second comparison](../TakeFive/work/editable/guide-depth/choices.jpg) shows the guide, measured prompt, initialization from the guide and smaller product photo, left to right. The second row is release. Measured prompt widths were 2.18× and 2.20× the intended widths. Starting from Blender brought them to 1.54× and 1.15×. The first photo's folded corner still needed attention. Red pixels were measured against the projected bounds. These two photo trials used 1.322 and 1.198 Wh. The new setting is restricted to a single thin object with a measured footprint on pickup or release.

## Editing and recovery

| Check | Verified result |
|---|---|
| S6 | [In-memory test](../TakeFive/work/editable/occlusion-reach-check.log) on the angled store rehearsal. A synthetic obstruction at scan time switched only shot 4 from detail to high angle. All nine sets of contact data stayed the same. Persistent obstruction stopped production. Displacing the terminal interaction 1.4 m produced a 1.61 m reach error on shot 7 with its camera intact. The original clearance is 8 mm at frame 428. |
| S6, actual Blender geometry | [Camera test](../TakeFive/work/editable/framing-challenge.json) on the sketch-based stage. A sign in front of the drink at the exact scan frame cleared the start, middle and end checks. Initially only a name like “Divider” triggered a correction. With the fixture hierarchy and action frame checked, Blender switched from 30.43° to 41.41° downward pitch with zero prop movement. A separate 1.2 m reader displacement was rejected at 1.64 m of required reach. Rechecked [24 inserts in ten stages](../TakeFive/work/editable/contact-frames.json) with no new false alarms. |
| S8 | [Local and remote selection](../TakeFive/tests/test_production_direction.py), [authorization](../TakeFive/tests/test_studio.py) and [budget and duplicate receipts](../TakeFive/tests/test_scene_director.py) passed under controlled provider fixtures. The trial films used local models. Live OpenRouter direction for this series remains untested. |
| S9 | The [local vision trial](../TakeFive/work/editable/verified-s9.log) reported review unavailable with the model disabled, flagged a speaker and a shelf pickup substituted for the payment, and recognized the real tap. It still missed smaller failures in the actual films. |
| E12 | A protected library take with a revised spoken line stopped before generation and explained how to release the take. The original film still hashes to `d0091702ee…`. A new interpretation opened a separate folder with no manual edits. |
| E3, E4, E9, E11 | On [The Deposit](../TakeFive/output/series/bakery-camera-check/e01/7d943b075c9f1678/film.mp4), changing the acting direction replaced shot 2. A saved Blender lens change replaced shot 1. A longer recording extended the film 11 frames and replaced shot 3. A chime and crop reused all three clips. The source movie SHA-256 still begins `7418f507`. |
| E4, rehearsal | Replaced only the final bell with a different 60,576-sample WAV. [Before and after](../TakeFive/work/editable/bell-picture-reuse.log) on the real layout cut took 151.64 and 3.95 seconds. Replay took 0.26 seconds. The coded picture stream kept SHA-256 prefix `1e4ccdb6…`. Only the preview and editable Blender container changed among 25 recorded files. [Reopening both stages](../TakeFive/work/editable/bell-packed-check.log) found exactly one embedded soundtrack each, 602 frames, with the expected WAV checksums. |
| E4, movie | In [the edited film](../TakeFive/Projects/sound-trial/e01/cut-01/film.mp4) the [forecast](../TakeFive/output/series/sound-trial/e01/b6a318aebe93826a/forecast.json) predicted zero new takes. The nine locked takes and final coded picture stream kept their hashes. All samples outside the 60,576-sample final bell were identical in the mix. All four onset positions are unchanged. Final AAC against mix measured 0.99961. The stages took 14.82 s, zero inference seconds and 0.04 Wh. The queued job took 1,336 s elapsed. |
| E5 | In [Blender 5.2.2](../TakeFive/Projects/terminal-alt/e01/cut-01/stage.blend) I rotated shot 7 by 11° and increased its downward pitch from 41.41° to 47.41°. The first forecast included two composition updates from older code. Pinning those two replies and the previous exit isolated the payment. [Forecast](../TakeFive/output/series/terminal-alt/e01/9ff1eb33f50050a1/forecast.json) and [actual movie](../TakeFive/Projects/terminal-alt/e01/cut-01/film.mp4) agreed. The two photos and one take changed. All eight other clips and the mix, effects, contacts and dialogue kept their checksums. The tap is at frame 428. [Guide and generated photo](../TakeFive/work/editable/terminal-angles-real.jpg) · [Card in motion](../TakeFive/work/editable/alternate-reader.jpg). The new angle has one reader. The can appears farther from the card than planned. This edit took 196 stage seconds and 3.474 Wh. The original cut’s nine files stayed intact. |
| E1 and E2 | [First recast cut](../TakeFive/Projects/store-rehearsal-edits/e01/cut-01/film.mp4) · [Before and after](../TakeFive/work/editable/june-recast.jpg) · [Measurements](../TakeFive/work/editable/review-e2dab05f905be78e.json). Replacing Elena with June from the actor library kept the original clerk and both voice tracks. The first two shots retain the white shirt. The rust shirt starts at shot 3 and is visible on her shoulder in the reverse. All nine forecast shots changed, including the contact and camera edits in the same trial. The dialogue, effects and 25.08 s mix kept their hashes. 1,142 stage seconds, 1,448 elapsed, 31.949 Wh. Mouth estimates +1 and −1 frames. The [pickup malfunction](../TakeFive/work/editable/june-grip.jpg) first appears in the [last photo](../TakeFive/work/editable/cast-both-endpoints.jpg). This is a recasting test, with a deliberate costume change in mid-scene. |
| E6 and E7 | In the [store rehearsal](../TakeFive/output/series/store-rehearsal-edits/e01/36b59b44b4f475e2/blocking/preview.mp4), changing the contact fraction to 0.61 delayed the grip from frame 125 to 135. A separate [8 cm move](../TakeFive/output/series/store-rehearsal-edits/e01/7e1be3e6bcfd63a5/blocking/preview.mp4) took the shelf, customer and wrist together. Undo returned the shelf to x = −2.0824 m and restored the guide image and whole mix to `372bc79fc199` and `d7c946307ad9`. The camera still shows the hand at the new time. |
| E7, movie | [Recast pickup](../TakeFive/Projects/store-rehearsal-edits/e01/cut-02/film.mp4) · [Original and corrected positions](../TakeFive/work/editable/june-position-opening.jpg) · [Rehearsal](../TakeFive/work/editable/june-grip-staged.jpg) · [Movie](../TakeFive/work/editable/june-corrected-take.jpg). The second photo now shows June’s right arm in front of her torso. Only shot 2 was regenerated. The upright can stays in the right hand. Her fingers appear to touch it around frame 10 of 53, ahead of the intended frame 32. Both attempts triggered the camera review. The timing check remains open. 233 stage seconds, 4.743 Wh. |
| E10 | A [five-frame cut shift](../TakeFive/output/series/bakery-slip/e01/103d08db53c8e654/film.mp4) kept all three clips and the original audio mix. A 12-frame request identified four missing frames before rendering. |
| F2, F3 | New direction in `folder-trial/e01/cut-02` started clean. A subsequent overwrite of that disposable folder removed its 47 mm lens edit and acting note. It kept the script, changed the production ID, and left all ten checksums in cut 01 intact. |
| F1 | [Reopened project](../TakeFive/Projects/folder-trial/e01/cut-01/TakeFive.json) · [Edited movie](../TakeFive/Projects/folder-trial/e01/cut-01/film.mp4) · [Forecast](../TakeFive/output/series/folder-trial/e01/1af8d4d8b29415ba/forecast.json) · [Replay log](../TakeFive/work/editable/folder-006-f1-replay.log). The imported recording, 48 mm lens and acting note survived. Eight takes were locked. Only shot 6 changed, both its opening and its performance. First render 247 stage seconds, 4.325 Wh. Replay reused the verified project with no new generation. All ten files kept their checksums, including the movie `209034e2b70c` and the original recording `2405f7231e13`. |
| F1, R5 · cache | Before the [budget fix](../TakeFive/work/editable/cache-check-before.log), selecting existing alternatives could exhaust the correction limit. With both generators disabled and no corrections available, the [store replay](../TakeFive/work/editable/cache-check-folder.log) reproduced 25/25 photos and 9/9 clips. The [auction replay](../TakeFive/work/editable/cache-check-separated.log) selected 12 existing photos. The newer face comparison preferred the first of two stored photos on shot 5. Replaying motion separately from the original selected images reproduced all five selected clips. Neither check consumed time or correction allowance. |
| F4 | [Folder tests](../TakeFive/tests/test_projects.py) exercise an interruption between swaps, reopening recovery, invalid destinations, a sibling collision, changed edits and preservation of the prior film. Real overwrite was exercised only on a disposable folder. |
| R5 | [Resumed film](../TakeFive/Projects/resume-trial/e01/cut-01/film.mp4). The first attempt submitted shot 2 only, stopping before shot 3. Resuming submitted shot 3 only. Shot 2 kept SHA-256 prefix `52a57df6`. Replay submitted zero jobs and preserved the movie prefix `e6824734`. |

For R5 the two-minute limit left 13 seconds when the next job needed an estimated 69 seconds. The two GPU jobs used 212.255 seconds in total. Measured rendering stages used 5.2679 Wh, including 2.619 Wh on the last run. Queue wait affects elapsed wall time. The board counter covers GPU stages only. It excludes unmetered CPU work. A cached rerun can finish without reaching the original limit.

~~~powershell
.\Make-Episode.cmd --from-cut .\output\series\bakery-camera-check\e01\7d943b075c9f1678 --series resume-trial
$cut = '.\Projects\resume-trial\e01\cut-01'
.\Make-Episode.cmd --project $cut --keep shot001 --retake shot002=8114007 --retake shot003=8114008 --render-changes --gpu-minutes 2
.\Make-Episode.cmd --project $cut --render-changes --gpu-minutes 20
.\Make-Episode.cmd --project $cut --render-changes --gpu-minutes 20
~~~

Use a fresh copy and the actual returned folder name for an independent experiment. To inspect the stored results without changing a project, use the following checks.

~~~powershell
$py = '.\runtime\inference-env\Scripts\python.exe'
& $py -B -m unittest discover -s tests -p 'test_*.py'
& $py -B -m takefive.review --costs .\output\series\resume-trial\e01\d45678c054bc5ee3\film.mp4
~~~

The local Chrome test exercised the tabs, playback, voice preview, a saved edit, director advice and a 390 px viewport. The first keyboard test found that skipping to the editor replaced the URL fragment with #desk and lost the project on reload. The repaired test used Tab and Enter to skip, open Voice, search for “pump four.”, select the matching shot, save and revert its voice and reload the same project. The [focused selector](../TakeFive/work/editable/studio-keyboard.png) has a visible outline. Chrome returned names for all 62 controls examined in this view. The voice preview measured 1.57 seconds. Independent use by the writer and partner and testing with screen readers remain unverified.
