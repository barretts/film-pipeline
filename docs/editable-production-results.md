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
~~~

[Pump Four script](../TakeFive/examples/pump-four/01.txt) · [Paraphrase](../TakeFive/examples/alternate-stop/01.txt) · [Reusable layout](../TakeFive/examples/pump-four/store.layout.json) · [Local sketch editor](../TakeFive/Layouts/Pump-Four/layout.html)

The 7.6 × 4.75 m footprint is an estimate. The red arrow on the original drawing indicates the way to the restroom. The layout file captures the interpretation with a diagonal counter. To try automatic interpretation instead, attach the original drawing and note the arrow's meaning. The drawing-only trial missed a small fixture and misread one label.

## What failed in earlier cuts

| Test and retained first evidence | Duration | Measured GPU Wh | Viewing result |
|---|---:|---:|---|
| [R1 original prose](../TakeFive/output/series/pumps-at-sunset/e01/9fcad17dcb8eaa1c/film.mp4) | 26.46 s | 33.318 | The speaker assignment and scanner direction failed. |
| [R1 later trial](../TakeFive/output/series/pumps-at-sunset/e01/b8e39b27b92cb765/film.mp4) | 26.46 s | 32.140 | Improved dialogue and payment. Exit direction and location failed. |
| [Drawing, before the camera change](../TakeFive/output/series/pump-four-drawing/e01/ada767f24fdc0b21/film.mp4) | 25.08 s | 14.186 | Five of nine clips reused. Correct words, weak object continuity. The drink grows and lies on its side during checkout. |
| [R2 The Overdue Book](../TakeFive/output/series/overdue/e01/046ea5a677bf5ff5/film.mp4) | 11.63 s | 17.132 | Unprepared [library script](../TakeFive/examples/overdue/01.txt). The stamp reaches the book and leaves a red mark. Its shape changes during the action, and the tabletop shifts during the opening. |
| [R3 early Afterimage](../TakeFive/output/series/afterimage/e01/4014c0483078796b/film.mp4) | 24.33 s | 30.516 | Both actors and the five lines are clear. A window and the envelope's location contradict the script. |

In the drawing trial the Blender can was 13 cm high and upright. A close product reference and a near-vertical view gave the photo model conflicting scale and orientation cues. See the [comparison](../TakeFive/work/editable/can-height-compare.jpg). The revised shelf photo uses nearby products for scale. Cameras look down or up from one side. The scanner view in the [angled rehearsal](../TakeFive/output/series/pump-four-store/e01/d0a0e5c1bb11fda4/blocking/preview.mp4) has 30.43° of pitch.

The local visual reviewer misclassified known sideways cans. Its uncertainty flags are prompts for inspection. Local speech recognition, movement and alignment measurements are supporting evidence. A lag estimate derived from mouth opening and speech amplitude is noisy, particularly on short lines.

The movie review also measures the bell, scanner and payment chirp in the decoded soundtrack at the scheduled sample. A waveform match close to 1 indicates the tone landed on time. A missing value means the effect has no reproducible template, no exact time or too little isolated sound to measure. Watch the picture at the same instant to check what caused the sound. An extended episode carries both sections' cues on one timeline.

## Pump Four with the supplied drawing

The [25.08 s movie](../TakeFive/Projects/pump-four-store/e01/cut-04/film.mp4) is the first full angled version using the [measured layout](../TakeFive/examples/pump-four/store.layout.json). The [rehearsal](../TakeFive/Projects/pump-four-store/e01/cut-04/rehearsal.mp4) and [comparison at the nine action cues](../TakeFive/work/editable/store-events.jpg) show the approach, shelf pickup, set-down, scanner, both speakers, credit card, pickup and exit. Compare [the previous drawing trial](../TakeFive/work/editable/sketch-events.jpg). The earlier overheads and oversized drink are gone. The can stays upright and silver with a teal design. The photo model added a screen by the terminal.

Revision `24f31af1b60a7dbe` has 602 frames. The nine first takes took 1,018 recorded stage seconds and 29.454 Wh. Elapsed time was 1,173 seconds. [Movie checks](../TakeFive/work/editable/review-24f31af1b60a7dbe.json) put the minimum voice match at 0.9994. Both speakers have visible speech. Estimated mouth offsets are +1 and −2 frames. The opening bell, scanner, payment and exit bell match at 0.395, 11.192, 17.815 and 23.235 seconds. The lowest measured tone match is 0.9971.

The last cut switches the can from right hand to left. The [old exit guides](../TakeFive/work/editable/door-hand-plan.jpg) hid the prop, and the door opened early. The [revised travel](../TakeFive/work/editable/store-hand-path.jpg) keeps the can in sight. At frame 566 the left hand pushes the door while the right holds the can. This floor-plan example is separate from the prose-only test.

## Afterimage

Silver Street Photo is a continuous exchange at a cream counter. Theo Park and Mara Vale are the same two people through the story. The bright red envelope changes hands. The first short took no manual intervention after launch. A local speech recognizer dropped a brief “I” before “buried” on the mixed soundtrack. The dry line and the exported voice track match. Timing measurements estimate shifts from lip opening and audio energy. They do not establish phoneme alignment.

| Film and text | Seconds | Shots | Measured GPU Wh | Observations |
|---|---:|---:|---:|---|
| [1](../TakeFive/Projects/afterimage/e01/cut-06/film.mp4) · [text](../TakeFive/examples/afterimage/01.txt) · [frames](../TakeFive/work/editable/af1c-whole-review.jpg) | 24.33 | 7 | 35.840 | The envelope goes from Theo to the counter to Mara. Her words “last April” carry over Theo's reaction. The window stays on her side. Theo's sleeves and the finish of the counter vary. Review shot 4 for speech timing and shot 5 for a slight camera shift. |

Episode 1 revision `cd28cac97e0a85a9`, SHA-256 prefix `38c3a154f4`, has 584 frames, five lines and minimum audio match 0.9989. Five shots use first takes. The automatic second choices replaced shots 4 and 5. The speech timing estimate for shot 4 was still seven frames from zero. Rendering stages took 1,279 seconds out of 3,832 wall seconds including queueing. [Review observations](../TakeFive/work/editable/review-cd28cac97e0a85a9.json) include the exact film hash.

~~~powershell
.\Make-Episode.cmd --editable .\examples\afterimage\01.txt --series afterimage --preview --director-model local
~~~

For a new run, give each sequel the actual folder of its predecessor. The cut numbers below identify retained trials on this machine.

## Editing and recovery

| Check | Verified result |
|---|---|
| S6 | [In-memory test](../TakeFive/work/editable/occlusion-reach-check.log) on the angled store rehearsal. A synthetic obstruction at scan time switched only shot 4 from detail to high angle. All nine sets of contact data stayed the same. Persistent obstruction stopped production. Displacing the terminal interaction 1.4 m produced a 1.61 m reach error on shot 7 with its camera intact. The original clearance is 8 mm at frame 428. |
| E12 | A protected library take with a revised spoken line stopped before generation and explained how to release the take. The original film still hashes to `d0091702ee…`. A new interpretation opened a separate folder with no manual edits. |
| E3, E4, E9, E11 | On [The Deposit](../TakeFive/output/series/bakery-camera-check/e01/7d943b075c9f1678/film.mp4), changing the acting direction replaced shot 2. A saved Blender lens change replaced shot 1. A longer recording extended the film 11 frames and replaced shot 3. A chime and crop reused all three clips. The source movie SHA-256 still begins `7418f507`. |
| E10 | A [five-frame cut shift](../TakeFive/output/series/bakery-slip/e01/103d08db53c8e654/film.mp4) kept all three clips and the original audio mix. A 12-frame request identified four missing frames before rendering. |
| F1–F3 | New direction in `folder-trial/e01/cut-02` started clean. A subsequent overwrite of that disposable folder removed its 47 mm lens edit and acting note. It kept the script, changed the production ID, and left all ten checksums in cut 01 intact. |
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
