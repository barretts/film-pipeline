# Local speech performance

The episode launcher uses the installed Piper voices or a supplied performance for an individual line. H3 receives the visible speaker's clean recording. A listener, a radio voice and room effects stay separate. The editor uses the original timed recordings for the mix.

## Native H3 dialogue

Use the default or pass `--lip-sync native`. The launcher describes one visible speaker, a camera, a performance and timed `<d>[English] … </d>` lines in the H3 prompt. The same recording conditions the H3 latent and the positive guidance through LCH3AudioSync. There is no separate mouth pass. For the prompt format see [ComfyUI's H3 guide](https://github.com/Comfy-Org/docs/blob/main/tutorials/video/minimax/minimax-h3-prompt-guide.mdx).

On this machine, speaking singles use the FL2VA checkpoint with the cast and location already staged in the first image. The eight-step sampler uses dense attention, beta scheduling (0.5, 0.7), video shift 12 and audio shift 3. A Blender guide requires REF2VA. With just the [base H3 installation](README.md#generate-the-minimax-h3-version), the launcher also uses REF2VA for dialogue and keeps the structured prompt. Silent listeners, props and wide shots retain their original reference recipes.

To add the first-frame checkpoint to another base installation, point this command at its local file. PowerShell should be in `TakeFive`. The installer copies about 21 GB, checks SHA-256 and records the verified installation separately so earlier REF2VA caches remain usable.

~~~powershell
.\runtime\inference-env\Scripts\python.exe -B .\generation\setup_h3.py --fl2va 'F:\path\to\minimax_h3_fl2va_pruned_int8_convrot.safetensors'
~~~

Inspect `motion.json` for the selected model, prompt and framing of each speaker. Use `--sample shot001` to review a take with its original timed sound before rendering the full script.

For prerecorded speech, add `--recording "shot001-l1=C:\takes\june.mp3"` to the episode command. Use the line ID in `dialogue.json` and the matching words in the script. MP3 or mono 16-bit PCM WAV works. Keep music off the recording. The importer matches the level, preserves pauses and places the same performance on the 48 kHz edit and camera tracks. The scored export adds music afterward.

## Does the recording control the mouth?

[Watch the timing experiment](../films/review/h3-voice-delay.mp4). Each pair plays twice. The gold line shows which side you hear. The right side uses the same recording after 72,000 additional samples of silence at 48 kHz. The original had enough silence at the end to remove the same number of samples without dropping speech.

| Start | H3 input | Audio change | Measured shift in mouth movement |
| --- | --- | ---: | ---: |
| 0:00 | June, FL2VA from the first frame | +36 frames | +35 frames |
| 0:09 | June, REF2VA with a structured speech prompt | +36 frames | +35 frames |
| 0:18 | Nora, REF2VA with a moving Blender reference | +36 frames | +37 frames |

The seed, prompt, reference assets and graph stayed fixed within each pair. Even Nora's original dialogue timestamps and animated guide stayed fixed. The only change was the input WAV. These are native outputs at 352 × 640, 24 fps. The end of this comparison includes the normal H3 padding.

For each pair, measure inner lip separation divided by mouth width using `aperture` in [review_sync.py](review_sync.py). Correlate frames 0–53 of the original motion with equal windows in the delayed take, starting 0–53 frames later. The peak correlations were 0.93, 0.74 and 0.82 in playback order. This tests response to a recording. It cannot prove exact phoneme alignment. In the delayed June reference take, the mouth starts to open before the words. Check short lines and turns away from camera carefully.

## Optional MuseTalk installation

This Windows workstation already has this renderer in `TakeFive/runtime/sync`. No server or download is required. The rendering environment is isolated from the main ComfyUI Python installation. Run the installer **only** to provision an empty installation from trusted local files. Use PowerShell from `TakeFive`.

~~~powershell
.\runtime\inference-env\Scripts\python.exe -B .\generation\setup_sync.py --python ..\overflow\venvs\python\cpython-3.10.22-windows-x86_64-none --packages ..\overflow\venvs\latentsync\Lib\site-packages --models ..\overflow\tools\MuseTalk\models
~~~

The three paths can point to equivalent offline installations on another drive. Setup copies files or creates local hard links on the same volume. Keep the installed environments read-only. The launcher needs no access to the source directories afterward. The tested environment uses Python 3.10, PyTorch 2.5.1 with CUDA 12.1, MediaPipe 0.10.10, OpenCV 4.11, Transformers 4.48 and Diffusers 0.32.2. The installer lists the required local model files and records their SHA-256 digests. Weights and Python installations are excluded from Git.

## Render and check

- Only `--lip-sync musetalk` selects the older REF2VA recipe and speech pass. An installed face tracker can still check opening photographs in native mode.
- The single-subject pass tracks the existing moving face, conditions MuseTalk 1.5 on Whisper features, and replaces a feathered area around the lips. It uses one model load per batch. H3 has already exited when this runs. Captions and final sound are separate from this step.
- Keep a clear view of one visible speaker. On a profile or an obstructed face, cut to a listener and mark the words offscreen. A dry track drives the mouth only during the relevant camera shot. If the worker cannot track the speaker, it stops before publishing and keeps the original takes and successful passes.
- `performances.json` lists tracking coverage, missed voiced frames, VRAM allocation, processing time and reuse per shot. Matching video, guide and model inputs reuse the prior pass. A change to the speech code can trigger new mouth renders while leaving accepted H3 clips intact.

Run a CPU review against an episode revision containing the film, scene and camera guides.

~~~powershell
.\runtime\sync\python.exe -I -B .\generation\review_sync.py $revision
~~~

For an individual raw take, append `--shot shot001 --video $clip`. Add `--report $path` to save the output as JSON. The review estimates lip opening relative to mouth width and compares it with the recorded voice level across a few possible delays. Positive delay means the mouth is late. Silence, breaths, consonants and head turns can distort the comparison. Inspect the moving shots, including the speaker's pauses, before accepting an edit.

With the local face tracker installed, Make-Film checks raw native dialogue before the edit. For shots with at least 12 voiced frames it flags a missing face on more than half those frames, or a change in mouth opening below 7% of mouth width between the 10th and 90th percentiles. That threshold caught the frozen mouths in the original pilot. It cannot verify individual consonants.

A flagged shot gets one alternative seed. For a speech warning the second prompt gives the speaking face priority. It keeps the words, recording, shot length and any steering video. In an unguided shot with a second to spare, a turn away can wait until the line ends. Inspect both prompts in `motion.json` and the selection in `take-selection.json`. If neither attempt passes, the launcher stops before publishing and names the shot. Use `--retake` or `--restage` on that shot.
