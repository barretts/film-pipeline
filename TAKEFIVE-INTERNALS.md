# TakeFive internals

Facts about how this repository actually runs that are not in [README.md](README.md), [TakeFive/README.md](TakeFive/README.md) or [STUDIO.md](TakeFive/STUDIO.md). Every line was read from source or executed at commit `f012152` (2026-12-22). Verified runs are marked **ran**; everything else is a source read. Correct a line when it stops matching, instead of letting it drift.

## Interpreter and launchers

The only interpreter is the vendored one: `TakeFive\runtime\inference-env\Scripts\python.exe`, always with `-B` (no `.pyc`), plus `-u` where a launcher streams progress.

| Launcher | Module |
|---|---|
| `Make-Film.cmd` | `generation\make_film.py` |
| `Make-Episode.cmd` | `generation\make_film.py --episode-files` |
| `Make-Blender-Guide.cmd` | `generation\direct_guide.py` |
| `Build-Blender-Guide.cmd` | `generation\build_direct_guide.py` |
| `Open-Studio.cmd` | `generation\studio.py` |
| `Check-Studio.cmd` | `python -B -m takefive.doctor` |

`requirements.txt` is **not** the runtime manifest (it pins only `numpy` and `Pillow`). The real pinned set is `runtime\inference-packages.txt`, including `torch 2.11.0+cu130`. **ran**

## Health check before blaming the pipeline

`Check-Studio.cmd` (`takefive.doctor`, 117 lines) verifies: `ffmpeg`, `ffprobe`, `blender`, `llama-completion`, `piper` on `PATH`; the prop-library catalog digest; `runtime\comfyui` version against `generation\machine.json`'s `tested_comfy_version`; the H3 weight receipts (`runtime\h3-models\installed.json` vs `setup_h3.WEIGHTS`); the FL2VA receipt; the FLUX 2 klein checkpoint, text encoder and VAE under `runtime\generation-models`; plus the local planner GGUF, Piper voices, MediaPipe face review, free disk and GPU memory. `--deep` also hashes the large H3 checkpoints, `--json` prints a machine-readable report. **ran: exit 0 in 4 s, every check `ready`, one `optional` (Kokoro, which needs `TAKEFIVE_AUDIOCPP` and `TAKEFIVE_KOKORO`).** Cheap enough to run before every render.

Its blind spot is the external runtime: doctor checks the vendored `runtime\comfyui` (reported `0.38.0`) and never touches Ume at `E:\ume` or port 8188, so a green doctor still does not mean the FLUX 3 route can run. **ran**

## Running the tests

`pytest` is not installed and not used; the suite is stdlib `unittest` and needs two things at once, neither of which is documented anywhere.

~~~powershell
cd F:\film-pipeline\TakeFive
$env:PYTHONPATH = "$PWD"
.\runtime\inference-env\Scripts\python.exe -B -m unittest discover -s tests -t tests
~~~

**ran, verbatim in PowerShell: 351 tests in 40–59 s depending on warm cache, `FAILED (failures=2, errors=25)`.** The command above is exactly what was executed.

- `-t tests` is required. `-t .` fails with `Start directory is not importable` because `tests\` has no `__init__.py`.
- `PYTHONPATH` is required. Without it, `import takefive` fails: script mode puts `tests\` on `sys.path`, not the repo root.
- **False-green trap:** 31 of 36 `test_*.py` files have no `unittest.main()` guard. Running one directly (`python tests\test_allowance.py`) exits 0 having run zero tests and printed nothing. **ran**
- `tests\test_flux3.py` (12 tests, added after that run) covers the direction requests, spending caps, orientation check and Ume resume. It passes on macOS under a scratch Python 3.11 and has not yet been run on the production PC.
- `tests\apartment.txt`, `bakery-camera.txt`, `tray.txt` are fixtures; `tests\check_prop_stage.py` is a helper, not a test.

### Why 27 tests are red at HEAD

- 25 errors are missing fixtures, not broken code. `f012152` moved 209 example and film files into `overflow\before-the-crossing\TakeFive\` and touched **zero** test files. Missing paths the tests still expect: `examples\spare-key\{01.txt,01-front-desk.txt,01-directed.txt}`, `examples\continuity\booking-hall.txt`, `examples\pump-four\store.layout.json`, `examples\second-slice\01.txt`, `films\office\scene.json`, `films\signal-in-the-snow\scene.json`. `examples\` now holds only `floodline\the-crossing.txt`.
- 2 failures are unrelated to the move and need separate triage: `test_episode_blocking.test_changed_blender_pixels_select_only_the_edited_and_moving_cuts`, `test_performance.test_native_retry_replaces_only_the_frozen_mouth_and_preserves_both_receipts`.

## Two ComfyUI runtimes, not one

| Route | Engine | Port | Started by | Configured in |
|---|---|---|---|---|
| H3 video/audio, `realistic.py` LTX-2.3 | `runtime\comfyui\main.py` child, `generation\local_engine.py:private_engine`, `--offline` | ephemeral, from a bound socket | the pipeline | `generation\machine.json` (`tested_comfy_version` `0.38.0`, commit `65787d668397d230bf5839d69a0a7239e2dad378`) |
| FLUX 3 "Last Gear" endpoints (`generation\flux3.py`) | external Ume install | hardcoded `127.0.0.1:8188` (`flux3.py:223`) | you, by hand, before the run | nowhere in-repo; `UME = Path("E:/ume")` at `flux3.py:21` |

Consequences of the second row: the FLUX stage fails with a raw `URLError` if Ume is not running; inputs are copied into `E:\ume\input\TakeFive\<film folder>\`; the stage demands exclusive access and aborts mid-run with `Ume is busy. Resume this run when idle.` (`flux3.py:304`), then resumes per endpoint from its own receipts. A job submitted by an interrupted run is collected by the id saved in its receipt, and is resubmitted only if Ume no longer has it or it failed. The idle check and the submit are separate calls, so another Ume client can still queue between them.

## Cache and identity contract

Every stage is content-addressed. Keys come from `digest(...)`, outputs carry receipts, and a cache hit is re-verified rather than trusted.

- The run folder is named `film-<key[:16]>`; its receipt is `direct-film.json` (`key`, `source_sha256` of the `.blend`, `sha256` of the film, media probe). A hit re-hashes `film.mp4` and re-runs `verify_film` before returning it (`completed`, `generation\direct_production.py:11`), on the plain and the `--flux3` path alike. A `--flux3` hit re-encodes `film-and-guide.mp4` only when that file is missing.
- `make_film.exclusive(folder)` serializes concurrent runs on the same key.
- The pipeline aborts if the `.blend` changes during export (`direct_production.py:73`).
- A `--photo-library` reference that no longer matches `continuity.json` raises `Changed source photograph`. A reference the library never froze is named in a `ValueError`, checked before the paid sequence direction.
- Paid DeepSeek stages write `<stage>-request.json`/`<stage>-response.json` pairs. Changed messages raise `Changed <stage> inputs. Keep this production and choose a fresh --out.` instead of re-billing, and `provider={"allow_fallbacks": False}` pins the model. A reply that holds no JSON object is saved as `<stage>-rejected-<id>.json` and is never cached, so the next run asks again (`flux3.ask`).
- FLUX endpoints have their own key (`digest(graph, [image checksums…])`) plus a per-endpoint `<name>.json` receipt, so an aborted run resumes without regenerating finished endpoints.

**The one gap to know.** The top-level film key is
`digest("direct-blender-film-v6-preview-grid", blend, story, preview, sample, plan, seed, style)` (`direct_production.py:33`), extended by `guided_quality`, or by the Blender driver, FLUX skill, recipe, `continuity.json`, and the motion/review prompt files when `--flux3` is used. It does **not** hash `direct_guide_video.py`, `story_pictures.py`, `h3.py`, `episodes.py` or `takefive\*`. Editing those silently returns the previously cached film unless the `v6` string is bumped. Self-hashing keys already exist as precedent at `generation\episodes.py:412` and `takefive\alignment.py:22`.

Fourteen cache keys carry a hand-maintained version string; enumerate them with `rg -o "digest\(\"[a-z0-9._-]*v[0-9]" generation steering takefive`.

## CLI is assembled from three parsers

`generation\make_film.py` owns `--seed --episode-files --style --out --flux3 --reviewed-prompts --photo-library --direct-photos --direct-sequence --direction-only --blender --run-generated`. `generation\episodes.py:30-63` adds `--guided-quality {standard,detail} --preview --through {plan,guides,frames,film} --blend --sample --gpu-minutes`. `generation\direct_guide.py:176` adds `--env-file` (alias `--director-key-file`). Reading only `make_film.py` makes half the flags look invented.

Money and GPU spend is opt-in: without `--direct-photos` or `--direct-sequence`, a cache miss on direction raises `Review photo-request.json. Use --direct-photos for a paid request.` `--reviewed-prompts` reuses a reviewed `prompts.json`/`motion-prompts.json` folder with no paid call.

`--budget-usd` and `--max-output-tokens` also cap the sequence direction. The budget covers all three requests: each one is sized from what remains after the costs recorded in the run folder, rejected replies included.

`--submit` returns Blender Python that runs with the user's access. Past `--through plan`, `make_film.py` refuses before the paid request unless `--run-generated` is given. The Studio passes it under its own authorization checkbox. The reviewed route is `--through plan`, then `Build-Blender-Guide.cmd`, then `--blend`.

## Run folder contents

~~~text
film-<key>/
  script.txt  input.txt          story text as given
  guide-export.json              EEVEE stills + per-shot camera manifest
  camera-measurements.json  measurements.log   --direction-only path
  prompts.json  motion-prompts.json             approved DeepSeek direction
  draft-photos.json  draft-motion.json  continuity-review.json   drafts + review
  opening-frames.json  opening-takes.json
  looks/<name>.png               FLUX endpoint stills and cast looks
  <endpoint>.json                per-endpoint FLUX receipt and graph key
  scene.json  render.json  motion.json           shot beats, timing, motion direction
  h3-generation.json  run.json                   H3 render record
  film.mp4  film-and-guide.mp4   finished cut and stacked guide comparison
  direct-film.json               receipt: key, source/film sha256, media probe
~~~

## Import topology

No install step, no `pyproject.toml`/`setup.py`/`conftest.py`/CI, no `pytest`. Three roots: `generation\` (flat scripts importing each other bare: `import h3`, `from make_film import exclusive`), `steering\` (Blender-side + OpenRouter clients), `takefive\` (the only real package, a 41-byte `__init__.py`). 27 files mutate `sys.path`. The package layer is not upstream: `takefive\doctor.py`, `screenplay.py`, `prop_direction.py`, `scene_director.py`, `floorplan.py` and others import `steering`. Duplicate basename to watch: `steering\furniture.py` vs `assets\source\furniture.py` — whichever root is earlier on `sys.path` wins.

## Archive gotcha

`overflow\before-the-crossing\` holds all pre-Crossing projects, launchers, films and docs, with `MOVED.csv` recording original paths. Archived documentation keeps pre-move paths, so links inside it point at the wrong tree: `generation\README.md` still advertises `..\Generate-Realistic.cmd`, which now lives at `overflow\before-the-crossing\TakeFive\Generate-Realistic.cmd`. `generation\realistic.py` itself is still in place and describes a separate LTX-2.3 / FLUX.2 klein route, not the FLUX 3 route in the root README.

## Scale, as of `f012152`

1499 tracked files; 171 Python files and ~35k lines outside `overflow\` and `runtime\`. Largest modules: `generation\physical_photos.py` 1069, `generation\story_pictures.py` 879, `generation\episodes.py` 662, `steering\blender_film.py` 660, `takefive\screenplay.py` 539. Largest tracked file: `assets\Blender\TakeFive.blend` (12 MB), then `assets\Blender\index.html` (2.4 MB) and the frozen actor portraits under `output\actors\`.
