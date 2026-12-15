# Local speech performance

The episode launcher uses the installed Piper voices, or a supplied performance for an individual line. The clean recording reaches H3 for a visible speaker. A listener, a radio voice and room effects stay separate. Only a shot with a nonempty dry camera recording goes through the optional speech renderer.

## Install once

This Windows workstation already has this renderer in `TakeFive/runtime/sync`. No server or download is required. The rendering environment is isolated from the main ComfyUI Python installation. Run the installer **only** to provision an empty installation from trusted local files. Use PowerShell from `TakeFive`.

~~~powershell
.\runtime\inference-env\Scripts\python.exe -B .\generation\setup_sync.py --python ..\overflow\venvs\python\cpython-3.10.22-windows-x86_64-none --packages ..\overflow\venvs\latentsync\Lib\site-packages --models ..\overflow\tools\MuseTalk\models
~~~

The three paths can point to equivalent offline installations on another drive. Setup copies files or creates local hard links on the same volume. Keep the installed environments read-only. The launcher needs no access to the source directories afterward. The tested environment uses Python 3.10, PyTorch 2.5.1 with CUDA 12.1, MediaPipe 0.10.10, OpenCV 4.11, Transformers 4.48 and Diffusers 0.32.2. The installer lists the required local model files and records their SHA-256 digests. Weights and Python installations are excluded from Git.

## Render and check

- `--lip-sync auto` selects the speech pass when installed. Select `--lip-sync musetalk` to require it. `--lip-sync native` keeps the original H3 motion.
- The single-subject pass tracks the existing moving face, conditions MuseTalk 1.5 on Whisper features, and replaces a feathered area around the lips. It uses one model load per batch. H3 has already exited when this runs. Captions and final sound are separate from this step.
- Keep a clear view of one visible speaker. On a profile or an obstructed face, cut to a listener and mark the words offscreen. A dry track drives the mouth only during the relevant camera shot. If the worker cannot track the speaker, it stops before publishing and keeps the original takes and successful passes.
- `performances.json` lists tracking coverage, missed voiced frames, VRAM allocation, processing time and reuse per shot. Matching video, guide and model inputs reuse the prior pass. A change to the speech code can trigger new mouth renders while leaving accepted H3 clips intact.

Run a CPU review against an episode revision containing the film, scene and camera guides.

~~~powershell
.\runtime\sync\python.exe -I -B .\generation\review_sync.py $revision
~~~

For an individual raw take, append `--shot shot001 --video $clip`. Add `--report $path` to save the output as JSON. The review estimates lip opening relative to mouth width and compares it with the recorded voice level across a few possible delays. Positive delay means the mouth is late. Silence, breaths, consonants and head turns can distort the comparison. Inspect the moving shots, including the speaker's pauses, before accepting an edit.
