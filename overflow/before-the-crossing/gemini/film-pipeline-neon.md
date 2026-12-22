Reading the actual code flipped half my earlier assumptions. Your engineering foundation on the vertical-series spine is much stronger than the directory tree suggested: you already have grammar-constrained CPU planning (`llama-completion -jf`), atomic `staging()` directories with the Windows Python 3.13 ACL workaround, `msvcrt` exclusive GPU locks, ephemeral offline ComfyUI sandboxes (`private_engine`), `5 + 17n` frame-grid snapping, NVML power/VRAM telemetry (`render_cost.py`), and MediaPipe/optical-flow QA gates.

**Truncated-file note:** `takefive-all-code.txt` cut off inside `steering/guide_bundle.py`, so I could not read `takefive/scene_director.py`, `takefive/story_audio.py`, `takefive/casting.py`, `takefive/finishing.py`, `takefive/social.py`, `takefive/extension.py`, `steering/sets.py`, `steering/openrouter_client.py`, or `WRITING.md`. Seeing `story_audio.py` (how Piper and `[cut]` boundaries are timed) and `scene_director.py` (how `--reuse-unchanged` matches beats) would sharpen Sections 2 and 3.

Everything below is grounded directly in the code and measurements you attached.

---

## 1. Architecture & Bottlenecks

Your real architectural debt isn't missing infrastructure—it's **five coexisting pipelines sharing a single repo and leaking into each other's caches and CLIs**:

* **Pipeline A (Legacy Dispatch Office):** `film.py`, `takefive/production.py`, `takefive/comfy.py`, `generation/prepare.py`, `generation/realistic.py`, `generation/workflows.py` (hardcoded 5-shot `SHOTS`, Blender Workbench, LTX-2.3 Union Control).


* **Pipeline B (Landscape Auto-Film):** `generation/make_film.py::make()` + `story_pictures.py::recipes()` (`1280×704`, no Blender, no casting library, no screenplay support).


* **Pipeline C (Directed Crossing / Codex `film.json`):** `generation/directed_film.py`, `directed_blender.py` (OptiX GPU Cycles orange-egg blocking), `scene_planner.py`, `endpoint_stills.py`, `film_assets.py`, and the second half of `directed_video.py` (shells out to `codex exec -m gpt-6.1-terra`, runs 20-step dense Ref2VA without Turbo/VSA/AudioSync—54 minutes for 6 seconds).


* **Pipeline D (Standalone Steering Lab):** `steering/film.py`, `steering/shot.py`, `steering/blender_stage.py`, `steering/compare_takes.py`, `steering/measure_timing.py` (still wired to LTX-2.3 `1 + 8n` depth guides).


* **Pipeline E (The Actual Product — Vertical Series):** `generation/episode_start.py` + `generation/episodes.py` + `takefive/screenplay.py` + `takefive/director.py` + `steering/episode.py` + `steering/blender_film.py` + `story_pictures.py::episode_recipes()` + `h3.py`.



**Specific structural fragilities in the code:**

* **Cross-pipeline contamination in cache signatures:** `make_film.py::inputs_signature()` hashes **17 source files**—including `realistic.py`, `prepare.py`, and `workflows.py` from the dead LTX path—plus `file_stamp()` of `ffmpeg`, `ffprobe`, `piper`, `rhubarb`, and `llama-completion`. `episodes.py` then hashes `signature`, `blocking.version()` (8 more files), `directed_video.py`, and `performance.py` into the episode folder key. Touching a comment in `realistic.py` or a Codex helper in `directed_video.py` changes the episode revision hash, forces a fresh directory, and triggers a full CPU Blender re-render just so `reuse.stable_guides()` can pixel-diff the MP4s back to cache hits.


* **The reception-desk hardcoding trap:** Your vertical drama engine is secretly overfit to *The Spare Key*'s hotel lobby via scattered regexes across three modules:
* `steering/episode.py` checks `re.search(r"\b(?:front|reception) desk\b", setting)`, `"behind the desk" in clause.lower()`, and `slide = bool(reception and ...)`.


* `story_pictures.py::match_blocking()` **literally skips Blender-to-FLUX layout alignment** unless `notes` (`--scene-director`/`--bookends`) is active OR the set matches `reception|front desk`, and hardcodes `"Entire frame is flat walnut wood"` and `"the long horizontal counter across the back wall"`.


* `steering/blender_film.py::make_camera()` has a 100-line `if/elif` tower with bespoke offsets for `from == "far" and to == "work"` ("Look past the approaching guest to the clerk across the desk").


* When a partner writes a fresh episode in a kitchen, alley, or car (your stated next milestone in `docs/progress.md`), `match_blocking()` won't fire and staging will silently collapse to generic center-room singles.




* **Double Blender render on framing fallback:** In `steering/episode.py::render()`, you render the **entire episode** in CPU Cycles (`build(stage, ...)`), then run `verify_framing()` against `timeline.json`, and if a single over-the-shoulder shot fails occlusion, you re-render the **entire episode a second time**. `measure_composition()` in `blender_film.py` only calls `scene.frame_set()` and `world_to_camera_view()`—zero raytracing. Move `verify_framing()` inside `blender_film.py` *before* `bpy.ops.render.render(animation=True)` to cut fallback wall-clock time in half.


* **Three disconnected LLM stacks & hardcoded ChatML:** You have `llama-completion` in `director.py` (with hardcoded `<|im_start|>` ChatML tags tying you to Qwen 2.5), `OpenRouter` / `CloudPlanner` in `episodes.py`, and `codex exec -m gpt-6.1-terra` in `directed_video.py` / `scene_planner.py` / `endpoint_stills.py`.


* **16GB VRAM cliff edge:** Your own telemetry in `docs/production.md` recorded **16,283 MiB** peak allocation on the RTX 4060 Ti during the interrupted Episode 3 run. `local_engine.py` uses `--lowvram --reserve-vram 1.0`, and `episodes.py` launches `private_engine` separately for FLUX (`opening_frames.py`) and H3 (`h3.py`)—good—but keeps all missing H3 shots in one ComfyUI process where switching between `FL2VA` and `REF2VA` checkpoints mid-batch forces heavy unload/reload spikes on a 16GB card. Sorting `missing` shots in `h3.py::render_takes()` by `(model, bool(adapter))` prevents ping-ponging a 21 GB FL2VA checkpoint and a 21 GB Ref2VA checkpoint back and forth across PCIe/RAM during a single episode!



**What to cut immediately:** Archive Pipelines A, C, and D (`film.py`, `realistic.py`, `prepare.py`, `workflows.py`'s LTX graph, `steering/shot.py`, `steering/compare_takes.py`, `directed_film.py`, `directed_blender.py`, `scene_planner.py`, `endpoint_stills.py`, and `sync_mouth.py` / MuseTalk) into a git tag or `legacy/` folder and **remove `realistic.py` and `prepare.py` from `inputs_signature()`**. Keep only `episode_guides` (move it out of `directed_video.py` into `h3.py` or `steering/`) and the `review.html` pattern from `directed_video.py`.

---

## 2. Continuity & Directing Reliability

Your continuity system (`continuity.json`, frozen cast/set/prop references, `prop_cuts()`, `stable_guides()`) already works remarkably well for linear appends and single-word edits—your Return Ticket table in `docs/production.md` proves it. The cracks show up the moment a writer makes a **structural edit** or scales past 2 minutes.

* **Kill positional shot IDs (`shot001`, `shot002`, ...) now:**
* In `screenplay.py`, every shot gets `shot["id"] = f"shot{idx+1:03}"`. Every downstream seed (`seed_for(seed, "motion", key)`), retake flag (`--retake shot002=718102`), guide flag (`--guide shot001=...`), recording override (`--recording shot001-l1=...`), `reuse.py` diff, `stable_guides()` lookup, and `saved_direction()` check is keyed on that positional index.


* **Consequence:** Insert one 2-second reaction beat before `shot002` in Episode 3, and shots 2–17 renumber to 3–18. Every downstream seed changes, every FLUX opening and H3 clip misses cache, every `--retake`/`--guide` CLI flag targets the wrong shot, and `saved_direction()` crashes with a layout mismatch.


* **Fix:** Support optional explicit slugs in screenplay syntax (e.g., `Beat: key_handoff` or `@beat key_handoff`) and auto-generate content-derived stable IDs (e.g., hash of `(place, visible, first_line_or_action_prefix)` with collision suffix) for unmarked beats. Decouple *edit order* from *shot identity*.


* **Fix the FL2VA vs. REF2VA continuity split:**
* Look at `h3.py::graph_for()`. Your speaking singles run on **FL2VA** (`MiniMaxH3ImageToVideo`), which takes `first_frame` (your FLUX.2-klein 4B opening photo) and **zero cast or prop `ref_images`**. Meanwhile, guided/silent shots run on **REF2VA** (`4-step Turbo + VSA sparsity 0.75`).


* That explains two failure modes you documented in `docs/production.md`: (1) when an actor turns or moves in a speaking FL2VA shot, there is no multi-angle identity anchor to stop face/prop drift, and (2) 4-step Ref2VA + 0.75 VSA sparsity loosens reference adherence, producing the `@envelope` and `@key` proportion shifts and Night Desk eyeline drift.


* **Fix:** Keep 4-step Turbo + 0.75 VSA for `--preview` (proxy tier), and test **8-step Turbo (or 16–20 steps with lower VSA sparsity, ~0.5)** on `--score` hero renders for prop-heavy or guided REF2VA shots. For returning characters across episodes, test **H3 RefMods** (or clean neutral turnaround crops—front + 3/4—with blurred backgrounds so background walls don't bleed into reverse shots, which you already noticed in `story_pictures.py`!).




* **Enforce the full 12-file H3 Ref2VA budget, not just `<= 9` images:**
* `screenplay.py::finalize()` checks `len(shot["visible"]) + len(shot["props"]) > 9`, and `story_pictures.py` silently adds a `shoulder` ref or `layout` ref afterward without re-checking. H3 Ref2VA's actual ceiling is **9 images, 3 videos, 3 audio clips, and 12 total mixed media files**. Validate the compiled H3 graph's *actual* `LoadImage` + `LoadVideo` + `LoadAudio` node counts in `h3.prepare()` before touching the GPU.




* **Make `match_blocking()` general instead of reception-desk-only:**
* You already have a clean, deterministic Blender stage (`steering/episode.py` + `steering/blender_film.py`) that renders `216×384` clay guides for *every* shot. Feed the Blender first frame into FLUX (`match_blocking`) as a general capability driven by a shot flag or set archetype (e.g., `Set: counter`, `Set: table`, `Set: corridor`, `Set: exterior`) rather than grepping the location description for `"reception desk"`.




* **Separate per-stage cache invalidation from episode provenance:**
* Stop putting raw `.py` file hashes into the *folder key* and *Blender cache key* for cosmetic edits. Version your stage contracts explicitly (`PLAN_SCHEMA_V = 2`, `BLENDER_STAGE_V = 2`, `FLUX_RECIPE_V = 2`, `H3_GRAPH_V = 2`) and record the exact git commit + file hashes inside `run.json` for provenance without invalidating cached takes every time you refactor a helper.



---

## 3. Model & Pipeline Upgrades (Biggest Quality Jump per GPU Minute on 16GB)

1. **Replace Piper (`Kristin`/`Ryan`) with an Expressive Local TTS — #1 Perceived Quality Upgrade:**
* You are spending 75+ GPU minutes rendering cinematic 35mm H3 drama on a 4060 Ti and driving it with **two flat Raspberry-Pi-grade Piper voices** (`director.py` literally hardcodes `voice=choice(["Kristin","Ryan"])`). Worse, flat Piper energy envelopes give H3's `LCH3AudioSync` weak prosodic cues to animate brows, head nods, and jaw emphasis.


* **Upgrade path (fits easily in 16GB VRAM in its own pre-ComfyUI subprocess, keeping Piper/Kokoro-82M for fast CPU `--through guides` rehearsals):**
* **Qwen3-TTS (0.6B or 1.7B, Apache-2.0):** Runs locally in a few GB VRAM, supports 3-second zero-shot voice cloning (so every saved actor in `output/actors/` can carry a unique, persistent 5–10s voice sample instead of sharing Kristin/Ryan across every series!), AND accepts natural-language delivery instructions—directly consuming the `tone` field you *already parse* in `screenplay.py` (`June (quiet, sharp): ...`)!


* **Chatterbox / Chatterbox-Turbo (MIT):** Strong alternative if you want a numeric `exaggeration` slider for dramatic intensity + 10s voice cloning in ~6 GB VRAM.


* Because you run TTS *before* `private_engine` starts ComfyUI, zero VRAM is shared with H3.


2. **Sort H3 Batch Execution by Model Checkpoint & Tune `--reserve-vram`:**
* In `h3.py::render_takes()`, group `missing` shots by `(shot.get("model", "ref2va"), shot.get("adapter", {}).get("name"))` so all FL2VA shots render back-to-back and all REF2VA shots render back-to-back. On a 16GB RTX 4060 Ti with a 21 GB pruned INT8 DiT + 15.7 GB `Qwen3-VL-32B`, avoiding even 6 unnecessary model swaps per episode saves minutes of disk/RAM thrash and prevents the 16,283 MiB memory-fragmentation crash you hit in Episode 3.


* Bump `--reserve-vram` in `local_engine.py` from `1.0` to `1.5` (you were within 100 MiB of 16,384 MiB on Ep. 3).




3. **Upgrade `dialogue_direction()` to H3's Full 6-Section Prompt Format & Bake In Your Ablation Winner:**
* `story_pictures.py::dialogue_direction()` already uses `<Picture 1>`, `<d>[English] ... </d>`, `integrated_multimodal_description`, and `overall_soundscape`—which is ahead of most H3 pipelines. For multi-reference REF2VA shots (with `<Video 1>` + cast + `@prop`), add explicit `retention_analysis` lines binding each `<Picture N>` and `<Video 1>` role (what to retain vs. replace), matching MiniMax's reference prompt spec.


* Your own ablation in `docs/director-results.md` proved that **over-the-shoulder + physical action cue** jumped zero-lag lip correlation from `0.155` to `0.645`, while `--speech-handles` (10 lead / 8 tail) *reduced* mouth opening range (`0.342` → `0.169`). Make offset/three-quarter/shoulder framing with a motivated physical beat your default dialogue staging, and retire `--speech-handles` unless a specific shot fails sync.




4. **Close the QA Loop in `review_sync.py` + `choose_takes()`:**
* Right now, `review_sync.py` computes `mouth_lag_frames` and `peak` correlation, **but `summary()` never sets `speech_warning` on them**—which is why Night Desk 1 & 2 passed automated selection despite only 2/4 speaking shots peaking within 2 frames. Add a warning threshold (e.g., `abs(mouth_lag_frames) > 3` or `peak < 0.25` on lines ≥ 24 voiced frames) so `choose_takes()` triggers its automatic second seed on visibly out-of-sync takes.


* Run `review_camera.py` *inside* `choose_takes()` on locked shots (right now it's only run manually after the fact in your PowerShell checklist!) so a 2.2× unwanted zoom triggers an automatic retry before assembly.


* **Stop hard-crashing the episode when 1 of 21 shots remains flagged:** `episodes.py` raises `ValueError("Review the two saved takes...")` and aborts before assembling `film.mp4`. Instead, assemble a watermarked/tagged draft cut (`draft-needs-review.mp4`) AND emit a **single episode `review.html`** (borrowing the exact pattern you already built in `directed_video.py`) showing every shot's opening frame, Blender guide, both H3 takes side-by-side, `review_sync` lag/correlation, `review_camera` zoom delta, and the exact copy-paste `--retake` / `--restage` command for flagged shots.




5. **Optional Cloud/Local Tier Note — Local LLM Upgrade:**
* `director.py` runs `Qwen 2.5 3B` on CPU (`-ngl 0`). Since ComfyUI isn't running during planning, running a quantized **7B–14B local model on your 16GB GPU** (via `llama-completion -ngl 99`, then exiting the process so VRAM returns to 0 before Blender/ComfyUI) takes ~3 seconds per episode and drastically outperforms a 3B CPU model at prose blocking, prop tracking, and reverse-angle set design—giving you near-DeepSeek quality completely offline.





---

## 4. Repo Structure & Developer Experience

Right now, `TakeFive/` has **9 `.cmd` files**, **26+ CLI flags** split across `make_film.py` and `episodes.py`, **3 Python environments** (`inference-env`, `runtime/sync`, system Python), **15+ Markdown files (~120 KB)**, and film-specific configs (`h3-office.json`, `office.framing.json`, `snow-walk.json`, `station.json`) mixed into source folders. Even your verification script in `docs/production.md` has to bounce between `.\runtime\inference-env\Scripts\python.exe` and `.\runtime\sync\python.exe`.

**Concrete cleanup:**

1. **Unify onto one `takefive` CLI (`pyproject.toml` + 1 `TakeFive.cmd` shim):**
* Replace the 26-flag tangle in `make_film.py::main()` (where `if args.scene_director or args.bookends or ...` silently routes between two completely different renderers) with explicit subcommands:


* `takefive episode <scripts...>` (supports `--mode guides|preview|production`, `--series`, `--retake`, `--restage`, `--guide`, `--recording`)
* `takefive actors list | save | audition`
* `takefive review <revision>` (runs `takefive.review` + `review_sync` + `review_camera` in one command and writes `review.html`)
* `takefive setup engine | h3 | tts`


* Keep `Make-Episode.cmd` as your Explorer drag-and-drop entry point (it's genuinely great UX in `episode_start.py`), and delete the other 8 `.cmd` files.




2. **Collapse the 3 overlapping code packages (`takefive/`, `steering/`, `generation/`) into one `src/takefive/` package:**
* `takefive/script/` (`screenplay.py`, `director.py`, `scene_director.py`, unified LLM provider interface replacing `OpenRouter` + `llama-completion` + `codex exec`)
* `takefive/audio/` (`story_audio.py`, TTS backends: Piper/Kokoro + Qwen3-TTS/Chatterbox, `score.py`)
* `takefive/stage/` (`episode.py`, `blocking.py`, `blender_film.py`, `blender_stage.py`, `sets.py` — ONE Blender module, no `sys.path.insert` hacks!)
* `takefive/render/` (`local_engine.py`, `opening_frames.py`, `h3.py`, `story_pictures.py`, `render_cost.py`)
* `takefive/qa/` (`review.py`, `inspect_take.py`, `review_sync.py`, `review_camera.py`, `report_html.py`)
* `takefive/post/` (`finishing.py`, `social.py`, `extension.py`, `reuse.py`)


3. **Eliminate the dual-Python split for QA:**
* The only reason `review_sync.py` and `review_camera.py` run under `runtime/sync/python.exe` (Python 3.10) is that they piggybacked on MuseTalk's isolated venv. Once MuseTalk is archived, install `opencv-python-headless` + a Python 3.13-compatible face-landmark/audio-sync checker (or keep one tiny `qa` venv invoked automatically by `takefive review`) so verification is a single command.




4. **Trim docs & quarantine personal tooling:**
* Keep 3 living docs: root `README.md` (5-minute quickstart), `docs/WRITING.md` (screenplay syntax & `@prop` rules), and `docs/ARCHITECTURE.md` (stage contracts, 16GB hardware/model pins, QA gates). Move `docs/handoff/*`, `docs/deepseek-director-plan.md`, `docs/director-results.md`, `docs/script-to-video.md`, and `generation/README.md` (which still documents LTX-2.3 first!) into `docs/archive/`.


* Move `.omp/hooks/post/unsloth-log.ts` and `tools/log_mcp.py` out of the root into `_dev/` or your local machine config so contributors don't mistake harness hooks for pipeline dependencies.





---

## 5. Prioritized Roadmap (Next 30 Days)

| # | Tier | Milestone | Problem Solved | Effort | How You'll Know It Worked |
| --- | --- | --- | --- | --- | --- |
| 1 | **Quick Win** (Days 1–3) | **Archive legacy pipelines & slim `inputs_signature()`** | Stops LTX/MuseTalk/Codex code edits from busting vertical-episode caches and shrinks refactor surface by ~40%.

 | **S** | Zero imports from `realistic.py`, `prepare.py`, `workflows.py` (LTX), `directed_film.py`, or `sync_mouth.py`; editing an unrelated file leaves episode revision hashes unchanged; all 112 tests stay green. |
| 2 | **Quick Win** (Days 4–6) | **Batch-sort H3 renders by checkpoint + raise `--reserve-vram 1.5` + pre-render `verify_framing()` in Blender** | Eliminates the 16,283 MiB VRAM crash cliff, stops FL2VA/REF2VA ping-ponging, and removes double Blender renders on shoulder fallback.

 | **S** | `blender_film.py` resolves shoulder fallbacks in 1 pass; a 20-shot episode renders with only 1 FL2VA load + 1 REF2VA load and peak board memory ≤ 15.2 GB. |
| 3 | **Quick Win** (Days 7–10) | **Unify QA into `takefive review` + emit per-episode `review.html` + add lag/zoom auto-retry gates** | Catches Night Desk-style lip-lag (2/4) and unwanted zooms automatically, and replaces manual multi-venv PowerShell checks with one browser review sheet.

 | **S** | Every episode writes `review.html` (opening frame, Blender guide, takes, sync lag, zoom delta, copy-paste `--retake` flags); `choose_takes()` retries shots with ` |
| 4 | **High-Impact Refactor** (Days 11–16) | **Stable Shot IDs (`Beat:` slugs / content IDs) + decoupled stage-version hashing** | Stops inserting/deleting a beat from renumbering `shot001..N`, busting downstream seeds/caches, and breaking `--retake`/`--guide`/`--reuse-direction`.

 | **M** | Automated test inserts a new 2-second reaction beat before shot 2 of *The Spare Key* Ep. 3: all downstream shots hit 100% FLUX + H3 cache with unchanged seeds and hashes. |
| 5 | **High-Impact Refactor** (Days 17–22) | **Swap Piper for Expressive Local TTS (`Qwen3-TTS` or `Chatterbox-Turbo`) with per-actor voice cloning** | Breaks TakeFive's biggest perceived quality ceiling (flat 2-voice Piper delivery) and feeds richer prosody into H3 `LCH3AudioSync`.

 | **M** | Saved actors carry distinct cloned voice refs; `tone` directions in `screenplay.py` audibly change delivery; Piper/Kokoro remains available for CPU `--through guides` rehearsals; GPU VRAM returns to 0 before ComfyUI starts. |
| 6 | **High-Impact Refactor** (Days 23–26) | **Generalize `match_blocking()` & Blender sets beyond `"reception desk"` + collapse package into `src/takefive/`** | Removes the hidden hotel-lobby overfitting before your partner writes an unaided episode in a new location.

 | **M** | Zero `"reception desk"` / `"walnut wood"` string checks in core code; an unaided partner script set in a kitchen or street runs end-to-end with Blender-aligned FLUX openings and zero hand-edited JSON. |
| 7 | **Ambitious Bet** (Days 27–30) | **GPU-accelerated local 14B planner + Hero REF2VA quality tier (8-step / lower VSA sparsity + RefMod/multi-angle cast packs)** | Closes the gap between local prose direction and DeepSeek Flash, and reduces prop/face drift on complex guided shots without leaving 16GB local hardware.

 | **L** | Local planner runs on GPU (`-ngl 99`) and exits cleanly before Blender/ComfyUI; blind A/B test on *The Spare Key* Ep. 5 shows tighter `@key`/`@envelope` geometry and fewer manual retakes per episode minute than 4-step VSA 0.75. |

If you only do **two things** next week before writing *The Spare Key* Episode 5, do **Milestone 4 (stable shot IDs)** and **Milestone 5 (expressive local TTS)**—one removes the biggest engineering footgun in iterative editing, and the other gives the biggest jump in how much your finished episodes feel like real cinema instead of AI demos.