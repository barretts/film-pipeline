### Visibility & Missing Files Check

Both `docs/production.md`, `docs/implementation-plan.md`, `docs/progress.md`, and `docs/script-to-video.md` came through intact in your package, so your render timings, board Wh measurements, and A/B pilot numbers are clear. However, `takefive-all-code.txt` truncated midway through `TakeFive/steering/guide_bundle.py`, leaving out several `takefive/` modules and root operational folders. Here is what is missing and what specific detail from each would change my recommendations:

* **`TakeFive/takefive/scene_director.py` and `scene-direction.md`:** I can see its integration points in `episodes.py` and `story_pictures.py` plus its design in `docs/deepseek-director-plan.md`, including `--reuse-unchanged`. Seeing its exact beat-dependency graph and local deterministic coverage fallback would clarify whether `scene_director.py` should become your canonical IR compiler or whether its invalidation logic belongs inside `takefive/reuse.py`.
* **`TakeFive/takefive/story_audio.py` and `audio.py`:** Seeing how `[cut]` (`cut_before`) sample boundaries, inter-turn pauses, Rhubarb mouth cues, and `--recording` loudness matching are implemented would determine whether forced phoneme/word alignment can drop straight into `write_performances()` or requires reworking timeline frame quantization.
* **`TakeFive/takefive/casting.py` and `extension.py`:** Seeing the exact on-disk manifest for `output/actors/<actor>/current.json` and `prepend()` edit splicing would clarify whether adding multi-view turnarounds and voice reference WAVs fits the current actor schema or requires a v2 manifest migration.
* **`TakeFive/steering/sets.py`:** Seeing how `build_set()`, `build_prop()`, and `insert_support()` generate meshes would show how much set geometry is genuinely parametric versus hardcoded room templates (`office`, `radio_room`, `interior`, `street`).
* **`.omp/hooks/post`, `tools/`, `overflow/`, and `TakeFive/tests/`:** Seeing your git/agent post-hooks and test suite would show which regression gates already run automatically on commit versus manually via PowerShell.



---

## 1. Architecture & Bottlenecks

You have strong provenance habits—immutable content-addressed staging folders, SHA-256 receipts, NVML board energy metering, and frame-accurate audio/PTS verification are rare and worth keeping. Your biggest problems are **four overlapping pipelines living in one codebase**, **regex-driven coupling between stages**, and **unnecessary ComfyUI weight thrashing on a card with almost no VRAM headroom**.

### Where the Technical Debt Lives

1. **Four Divergent Pipelines Masquerading as One Engine:**
* **Legacy Office LTX (`film.py`, `generation/realistic.py`, `prepare.py`, `comfy.py`, `workflows.py`):** Hardcoded to a 5-shot office demo (`arrival`, `employee`, `manager`, `departure`, `street`), yet your flagship `h3.py` still imports `accept`/`saved` from `realistic.py` and `voice_stem` from `prepare.py`.
* **Codex-Driven `film.json` (`directed_film.py`, `directed_blender.py`, `directed_video.py`, `scene_planner.py`, `endpoint_stills.py`):** Shells out to `codex.cmd` (`gpt-6.1-terra`), builds orange-egg Blender primitives, and runs 20-step unaccelerated H3 REF2VA without `LCH3AudioSync`, Turbo LoRA, VSA sparsity, or SemanticBridge—which is why a 6-second crossing took ~54 minutes versus ~3.5 minutes per guided shot in `episodes.py`.
* **Landscape Prose (`make_film.py::make`) vs. Vertical/Screenplay (`episodes.py::run`):** Duplicate roughly two-thirds of orchestration (`compile_story` vs. `compile_script`, `recipes` vs. `episode_recipes`, `write_audio` vs. `write_performances`).
* **Standalone Steering (`steering/blocking.py`, `steering/film.py`, `steering/shot.py`):** Maintains a second LLM blocking compiler (`blocking.direct()`) parallel to `steering/episode.py`.




2. **ComfyUI `--cache-none` and Checkpoint Thrashing on a 16,384 MiB Ceiling:**
`local_engine.py` launches ComfyUI with `--lowvram --reserve-vram 1.0 --cache-none`. Passing `--cache-none` forces ComfyUI to drop cached node outputs—including `UNETLoader`, `CLIPLoader` (`qwen3vl_32b_minimax_h3_nvfp4_awq.safetensors`), `VAELoader`, and `Ref2VAVSAGatePatch`—and re-execute model loading on every single shot inside your `for name in missing:` loop. Worse, `episodes.py` interleaves `fl2va` (speaking singles) and `ref2va` (guided/silent/insert shots) in timeline order, forcing repeated 20GB+ checkpoint swaps across PCIe, and `choose_takes()` tears down and cold-boots a brand-new ComfyUI process whenever a shot triggers an automatic second take. Your Episode 3 run hit **16,283 MiB** on a 16GB RTX 4060 Ti; repeated loader churn fragments WDDM memory and pushes Windows into shared system-RAM spillover.


3. **Stringly-Typed, Set-Specific Regex Coupling ("Hotel Desk Leakage"):**
Stages do not communicate through a clean spatial Intermediate Representation (IR); instead, downstream modules re-parse English text with brittle regexes. The worst offender is *The Spare Key*'s hotel set leaking into core rendering logic:


* `steering/episode.py` and `story_pictures.py::match_blocking()` both gate critical layout logic on `re.search(r"\b(?:reception|front) desk\b", ...)` and `"behind the desk" in clause.lower()`.
* `story_pictures.py` hardcodes `"Entire frame is flat walnut wood."` whenever `shot.get("slide")` triggers. Slide a prop across a steel diner counter or glass table and FLUX is instructed to render walnut wood.
* `story_pictures.py` checks string prefixes like `view.lower().startswith("wall only.")` and `view.casefold().startswith("reverse angle")` to decide whether FLUX receives the establishing set plate as an image reference.




4. **Disconnected Pre-Vis and Slow CPU Raytracing:**
`steering/film.py` forces `CUDA_VISIBLE_DEVICES=-1` and renders **every** shot of an episode in CPU Cycles (using a 1-sample flat emission shader that doesn't even benefit from raytracing), then reads every frame's PNG object-ID mask back into Python via `PIL`/`numpy` in `audit()`. Despite paying that CPU cost for every frame, `match_blocking()` throws away those Blender camera diagrams for any non-reception-desk scene unless `notes` (`--director-model` or `--bookends`) is active—meaning FLUX generates opening stills blind to Blender's actual camera framing and actor positions.


5. **Over-Broad Cache Invalidation (`inputs_signature`):**
`make_film.py` and `episodes.py` hash the raw byte contents of ~20 Python source files into the top-level project key. Fixing a typo, adding a log line, or cleaning up comments in `episodes.py` invalidates the top-level episode hash and spawns a new revision directory even when every underlying graph and prompt is unchanged.



### What to Cut or Simplify Immediately

* **Cut `codex.cmd` subprocess calls** in `scene_planner.py`, `endpoint_stills.py`, and `directed_video.py`. A local-first pipeline should not shell out to an external coding agent CLI mid-render.


* **Quarantine the hardcoded 5-shot office LTX-2.3/2.5 stack** (`film.py`, `realistic.py`, `prepare.py`, `comfy.py`, `steering/shot.py`) and **sunset MuseTalk (`sync_mouth.py`)** out of the active execution path now that native H3 `LCH3AudioSync` outperforms it across all 38 speaking shots. Keep `runtime/sync` strictly as a lightweight CPU QA environment (MediaPipe + OpenCV + face embeddings).


* **Cut CPU Cycles** in `blender_stage.py` / `blender_film.py` in favor of Blender Workbench or EEVEE Next, which renders flat clay, Z-depth, and object IDs an order of magnitude faster without raytracing BVH overhead.

---

## 2. Continuity & Directing Reliability

### Fixing Incremental Re-Renders: Kill Positional Shot IDs

Right now, `screenplay.py` assigns `shot["id"] = f"shot{idx+1:03}"`, and `story_pictures.py` computes deterministic seeds via `seed_for(seed, stage, shot["id"])`.
If you insert a single 2-second reaction shot after Shot 1 in a 20-shot screenplay:

* Shots `2..20` renumber to `shot003..shot021`.


* Every downstream FLUX still seed and H3 motion seed mutates because `"shot005"` became `"shot006"`, causing cache misses on completely untouched shots.


* Every CLI override (`--retake shot012=...`, `--guide shot008=...`, `--recording shot005-l1=...`) silently targets the wrong beat, and `saved_direction()` aborts because positional layouts no longer match.



**How to fix it:** Separate **edit position** (`index: 1..N`) from **beat identity** (`beat_id`). Allow optional explicit anchors in scripts (e.g., `[beat:eli_tie]`) and auto-generate stable content-slug IDs (`tag(place + "_" + speaker + "_" + snippet)` with a collision counter) for unmarked beats. Derive `seed_for()`, `shot-cache` keys, `director.json` mappings, and `--retake` flags from `beat_id`. Inserting Beat 2 will then leave Beats 3–20 with identical seeds, identical graph hashes, and zero GPU work.

### Hardening Eyelines and Set Geography

Look at how `story_pictures.py` currently computes eyelines for single-actor shots:
`side = list(people).index(shot["visible"][0]) % 2`.
If three characters are declared in `Cast` (indices `0`, `1`, `2`) and Character `0` talks to Character `2`, both have even indices—so **both look to the same side of the frame**, breaking the 180-degree axis. Even in two-handers, vertical pitch isn't projected from 3D height differences (which caused Leon looking well above Nora's eyeline in *Night Desk*).

**How to fix it:** You already run `world_to_camera_view` in `blender_film.py::measure_composition()`. Compute the conversation partner's 3D eye coordinates in the active Blender camera's view space for *every* shot, convert that into explicit horizontal/vertical gaze offsets (`looking 15 degrees left and slightly down toward desk level`), and feed the Blender clay/depth frame into FLUX for **all** shots—not just `"reception desk"` scenes.

### Hardening Cast Likeness Across Turns and Wardrobe Changes

Currently, appearance passes through a 3-step generative telephone game:
`Neutral Front Portrait` $\rightarrow$ `FLUX Wardrobe Still` $\rightarrow$ `FLUX Shot Opening Still` $\rightarrow$ `H3 FL2VA (opening frame only, zero cast reference images)`.
On profile turns, over-the-shoulder angles, or downward gazes (Eli reading times in Ep 4 Shot 18), facial structure drifts because `h3.py` feeds `MiniMaxH3ImageToVideo` only `layout-{name}.png` without identity references.

**How to fix it within 16GB VRAM:**

* At `save_actor` / initial casting time, generate and freeze a **3-angle neutral identity sheet** (frontal, 3/4, profile) once.
* When generating `look_<actor>_<wardrobe>`, pass both frontal and 3/4 neutral views as FLUX `ReferenceLatent` inputs, and select the matching angle when staging angled/profile shots.
* Benchmark **H3 RefMod** (pre-encoded reference conditioning saved to disk, which your own notes in `docs/script-to-video.md` flagged as lifting face similarity from `0.443` to `0.536` with minimal time overhead) so FL2VA dialogue shots retain true identity anchors without re-encoding 5 raw PNGs in VRAM on every shot.



### Hardening `@prop` Scale and Handoffs

`@key` and `@envelope` shift proportions across cuts because `prop_<tag>` is rendered at `512×512` on a blank background with no physical scale cue, and `match_blocking` skips Blender layout guides on standard inserts.

* Add explicit physical scale classes or centimeter dimensions (`Prop @envelope [22x11cm]: ...`) to `screenplay.py` so Blender sizes the 3D prop mesh accurately in `sets.py`.
* Always pass the Blender insert render (hands + accurately scaled prop proxy) as `ReferenceLatent` layout guide into FLUX for inserts and handoffs.
* Replace implicit regex prop-transfer inference (`held_objects()` scanning prose for `takes|holds|slides`) with an explicit state table per beat (`owner`, `hand`, `placement`, `visual_state`), validating unbroken handoff chains before ComfyUI launches.



---

## 3. Model & Pipeline Upgrades (16GB VRAM Local-First)

1. **Swap/Augment Piper with Expressive Local Voice Cloning + Whisper Alignment (Highest Quality Jump per Render Minute):**
You spend ~75 minutes of GPU compute rendering 35mm-grade visuals driven by two flat ONNX Piper voices (`Kristin` and `Ryan`). Because `LCH3AudioSync` drives jaw amplitude, micro-pauses, and brow energy directly from the audio waveform, flat prosody produces stiff facial acting.


* **Why it fits 16GB easily:** Dialogue synthesis (`write_performances`) finishes *before* `with exclusive(queue):` launches ComfyUI. You have the full 16GB GPU free during the audio stage.


* **Concrete stack:** Keep **Kokoro-82M** (ONNX/CPU, Apache-2.0) as your instant zero-VRAM rehearsal voice (far more natural cadence than Piper), and add a short-lived GPU subprocess worker (modeled on `runtime/sync`) running a compact zero-shot voice-cloning TTS model (such as **Chatterbox**, **F5-TTS**, or **CosyVoice2-0.5B**, typically ~2–4GB VRAM) that clones a 6-second `voice.wav` stored inside each `output/actors/<name>/` bundle, writes the 48 kHz WAVs, and **exits to free all VRAM** prior to `opening_frames.render()`.
* **Forced Alignment:** Reuse the local Whisper weights already sitting in `runtime/sync/models/whisper` (or `faster-whisper` / `whisper-timestamped`) to verify transcript accuracy (catching TTS word drops before a 4-minute H3 render), auto-trim dead leading/trailing silence (fixing *Night Desk*'s awkward pauses), and compute exact sample offsets for `[cut]` bridges automatically.




2. **GPU-Offload the Local Planner Before Video Generation (`director.py` / `scene_director.py`):**
`director.py` runs `planner.gguf` (Qwen 2.5 3B) on CPU (`-ngl 0 -t 6`). Since planning runs strictly *before* FLUX and H3 load, running `-ngl 0` leaves your RTX 4060 Ti idle while crippling planning intelligence. Swap `planner.gguf` to a quantized 8B–14B reasoning/instruct model (e.g., **Qwen3-8B** or **Qwen3-14B Q4_K_M**, ~5.5–9GB VRAM) invoked with `-ngl 99` in the short-lived `llama-completion` subprocess. The OS reclaims every byte of VRAM the instant `llama-completion` exits, token generation speeds up ~5–8x, and you can run `scene_director.py` (J/L cuts, reaction beats, axis-aware coverage) locally without paying OpenRouter.


3. **H3 Graph & Endpoint Discipline:**
* **Default to `free` endings + optional speech handles on dialogue:** Your hotel pilot proved that forcing FLUX `end_<shot>.png` keyframes caused unnatural mid-shot morphs, while shoulder framing + `free` release jumped lip-sync zero-lag correlation from `0.155` to `0.645`. Reserve `end_frame` (`MiniMaxH3AddGuide` at `frames-1`) strictly for physical object landings (e.g., key sliding to a stop).


* **Migrate `--guide-take` (`directed_video.py`) onto `h3.py`'s 4-step Turbo + VSA + SemanticBridge + AudioSync graph:** Unifying onto your fast INT8 ConvRot + 4-step Turbo/VSA pipeline cuts guided landscape shots from ~54 minutes down to ~3–4 minutes.




4. **Automated QA Upgrades & Static HTML Review UX:**
* **Multi-Face Lip-Bleed Gate:** `review_sync.py` hardcodes `FaceMesh(max_num_faces=1)`. In two-shots or over-the-shoulder cuts, change this to `max_num_faces=2`, map detected face centers against Blender's projected speaker/listener coordinates from `timeline.json`, and flag takes where the *listener's* mouth aperture moves during speech.


* **CPU ArcFace Likeness Gate:** Run an ONNX ArcFace embedding (`insightface` on CPU, <50 ms/frame) in `choose_takes()` comparing sampled video frames against the actor's frozen `portrait.png`, triggering your existing second-take retry automatically on severe face drift.


* **Self-Contained `review.html` per Episode:** Generalize `directed_video.py`'s lightweight HTML page to full episodes: render one static `review.html` showing each beat's script, Blender guide clip, opening still, accepted H3 clip (and rejected take 1 if retried), sync/scale/likeness badges, and copy-paste `--retake` / `--restage` commands.





---

## 4. Repo Structure & Developer Experience

Right now, `TakeFive/` splits code across `takefive/`, `generation/`, and `steering/` using `sys.path.insert(0, ...)` hacks, exposes seven overlapping entry scripts, and scatters operational context across chronological agent handoff logs (`docs/handoff/sol.md`, `progress.md`, `director-results.md`, `production.md`) and external workspace folders (`overflow/`, `tools/`, `.omp/hooks/post`).

### Recommended Layout Refactor

1. **Single `pyproject.toml` Package (`takefive`) Managed by `uv`:**
You already require `uv` in `setup_engine.py`. Turn `TakeFive` into one clean package with zero `sys.path` mutations:


* `takefive/ir/` — Pydantic v2 schemas (`ScriptIR`, `ContinuityState`, `StagePlan`, `ShotRecipe`, `RunReceipt`) acting as both runtime validators and `llama.cpp` `-jf` JSON Schema generators.
* `takefive/planning/` — `screenplay.py`, prose compiler, and local/cloud `scene_director.py`.
* `takefive/staging/` — Blender set/prop builders, camera/eyeline projection solver, Workbench/EEVEE runner.
* `takefive/audio/` — Pluggable TTS interface (`piper`, `kokoro`, `cloner`), Whisper forced aligner, stem mixer.
* `takefive/backends/` — `comfy_engine.py`, `flux.py`, `minimax_h3.py`, and shared `cache_store.py` (moving `accept`/`saved`/`voice_stem` out of legacy LTX modules).
* `takefive/qa/` — `inspect_take.py`, multi-face `review_sync.py`, `review_camera.py`, ArcFace identity check, and `html_dailies.py`.
* `takefive/cli.py` — Unified CLI (`takefive build`, `takefive doctor`, `takefive review`, `takefive cast`), with `Make-Episode.cmd` and `Make-Film.cmd` kept as thin 3-line Windows drop-target wrappers.


2. **Clean Up Root Sprawl (`overflow/`, `archive/`, `.omp/`):**
* Move deprecated experiments (`film.py`, `realistic.py`, `prepare.py`, `comfy.py`, `sync_mouth.py`, `steering/shot.py`, `directed_film.py` post-merge) into `archive/` so contributors immediately see what is active.
* Eliminate `..\overflow\...` relative path assumptions (like those in `SPEECH.md`); add a `takefive doctor` command that verifies `runtime/` weights, Python wheels, Blender, FFmpeg, NVML, and free disk/VRAM in 2 seconds.


* Document or relocate `.omp/hooks/post` and `tools/` scripts into `scripts/hooks/` with a short `CONTRIBUTING.md` explaining how post-run checks and replay tests execute.


3. **Split `docs/` into Reference Specs vs. Research Journal:**
Keep **four canonical reference docs** at `docs/` (`ARCHITECTURE.md` with JSON IR contracts, `WRITING.md` for screenplay DSL syntax, `OPERATIONS.md` for setup/retakes/16GB tuning, and `BENCHMARKS.md` for current render/energy tables), and move chronological session logs (`handoff/sol.md`, `film-direction-working-notes.md`, `director-results.md`, legacy MuseTalk tables) into `docs/journal/`.



---

## 5. Prioritized Roadmap (Next 30 Days)

Effort estimates (S = 1–3 days, M = 4–6 days, L = 6–8 days) assume a single developer working locally on your 16GB RTX 4060 Ti workstation; actual wall-clock render savings will vary slightly by shot mix and clip duration.

| Rank & Tier | Milestone | Problem Solved | Effort | How You'll Know It Worked |
| --- | --- | --- | --- | --- |
| **1. Quick Win** | **ComfyUI Weight Caching & Checkpoint Batching** (`local_engine.py`, `h3.py`) | `--cache-none` and mixed `fl2va`/`ref2va` shot order reload 20GB+ weights every shot and spike VRAM to 16,283 MiB. | **S** | `engine-*.log` shows $\le 2$ checkpoint loads across a 17-shot run (down from 17+), wall time drops ~15–25%, and `peak_mib` stays $< 15,400$ MiB. |
| **2. Quick Win** | **Stable Content-Slug Beat IDs & Schema Versioning** (`screenplay.py`, `story_pictures.py`, `reuse.py`) | Positional `shot001` IDs shift on script edits, mutating downstream seeds and wiping out H3 caches; `.py` file hashing invalidates runs on code edits. | **S** | Insert a new reaction beat after Beat 1 in `03.txt`: `reuse.json` reuses all 16 unchanged downstream takes with 0 GPU seconds spent; comment edits in `episodes.py` hit cache. |
| **3. Quick Win** | **Episode `review.html` Cockpit + 2-Face & Likeness QA** (`review.py`, `review_sync.py`, `inspect_take.py`) | Reviewing 20-shot cuts across raw JSONs is slow; `max_num_faces=1` misses listener lip-bleed and face identity drift. | **S** | Every run emits a clickable offline `review.html` with video comparisons and copyable `--retake` commands; synthetic listener-bleed and wrong-face test clips auto-trigger `choose_takes` retries. |
| **4. High-Impact Refactor** | **3D-Projected Eyelines, Workbench Pre-Vis & De-Regexing** (`blender_film.py`, `steering/episode.py`, `story_pictures.py`) | `"reception desk"` / `"walnut wood"` regex hacks break on new sets; `index % 2` eyelines fail in 3-person scenes; non-desk FLUX openings ignore Blender framing. | **M** | Blender pre-vis switched to Workbench/EEVEE runs $>60\%$ faster; a 3-actor non-desk scene passes projected eyeline checks and holds `@prop` bounding-box scale within $\pm 15\%$ across a handoff cut. |
| **5. High-Impact Refactor** | **Pipeline & Package Unification (`takefive/ir/`)** | Four divergent pipelines (`episodes`, `make_film`, `directed_film`, legacy `realistic`) duplicate logic, shell out to `codex.cmd`, and tangle `sys.path`. | **M** | Zero `sys.path.insert` hacks; `codex.cmd` removed; landscape `--guide-take` wardrobe swaps run via the unified CLI on the 4-step Turbo/VSA H3 graph in ~3.5 min instead of 54 min. |
| **6. Ambitious Bet** | **Local Zero-Shot Voice Cloning + Whisper Forced Alignment** (`story_audio.py`, `casting.py`) | Flat Piper voices limit acting and reuse two voices everywhere; dead TTS air causes awkward pauses and manual `[cut]` tuning. | **M/L** | Four characters in one episode speak with distinct cloned voices from `output/actors/`; TTS worker exits with 0 MiB residual VRAM before ComfyUI starts; `[cut]` bridges align within $\pm 2$ frames automatically. |
| **7. Ambitious Bet** | **3-View Actor Turnarounds / H3 RefMod + `-ngl 99` Qwen3 Director** (`casting.py`, `h3.py`, `scene_director.py`) | Single-portrait FL2VA drifts on profile/downward turns; CPU-bound Qwen 2.5 3B is too weak for local autonomous scene direction. | **L** | Offline prose/screenplay run using a GPU-offloaded 8B–14B GGUF planner produces J/L reaction cuts at $0 API cost, and ArcFace similarity across profile turns improves $>15\%$ over single-still FL2VA. |

If you paste or upload `TakeFive/takefive/scene_director.py` and `TakeFive/takefive/story_audio.py` next, we can design the exact Pydantic `ScriptIR` schema and beat-ID hashing rules for Milestone 2 before touching any rendering code.

Seeing those six files closes every major blind spot from the first pass. Several concrete failure modes are hiding in `scene_director.py`, `story_audio.py`, `casting.py`, `extension.py`, and `sets.py`—including a few that are likely to break the next *Spare Key* continuation (`05.txt` in the hotel suite) as soon as you add a third character or move away from the front desk.

---

## 1. Five Concrete Bugs & Traps Exposed in These Files

### A. Series Cast Accumulation Breaks `scene_director.py` on Character #3

In `screenplay.py`, `state = deepcopy(prior)` carries every character ever declared in earlier episodes forward in `plan["state"]["people"]`. Now look at `scene_director.py`:

```python
cast = list(plan["state"]["people"])
...
pair = len(cast)==2

```

And later during shot mutation:

```python
if len(scene["cast"])==2:
    s["partner"] = next(n for n in scene["cast"] if n!=focus)

```

As soon as a series introduces a third role anywhere—even a one-line bellhop in Episode 1 or the son in Episode 5—`len(plan["state"]["people"])` becomes `3` for the rest of the series, even in scenes where only June and Eli are in the room. That silently disables `shoulder` and `pair` coverage for every future scene and leaves `s["partner"]` unset.

* **Fix:** Derive `scene_cast` per scene (contiguous beats sharing `shot["place"]`) from the union of visible and speaking roles in that scene, rather than global `plan["state"]["people"]`.
* **Strip the pilot heuristics in `scene_director.py`:** Remove the hardcoded `re.search(r"bow tie|collar", ...)` $\rightarrow$ `"release"` override, remove the mandatory OTS quota (`Include an over-the-shoulder angle for one exchange`), and replace the hard cap of one dialogue bridge per episode (`sum(r["pacing"]=="bridge" ...) > 1`) with a local rule preventing consecutive bridges.

### B. The Two-Actor Speaking Trap Across `screenplay.py` and `story_audio.py`

Look at how onscreen speech is gated across three files:

* `screenplay.py::_beat()` forces `if speakers: visible = [speakers[0]]`, silently deleting co-present actors from `visible` even if the writer explicitly asked for `Camera: wide` with two characters in the action line.


* `story_audio.py::write_performances()` gates H3's dry audio stem on `if event["mode"]=="onscreen" and shot["visible"]==[event["speaker"]]:` (and `story_pictures.py` uses the exact same single-element list equality check).



If two actors are ever visible in a shot (`shot["visible"] == ["June", "Eli"]`) while one speaks onscreen, `shot["visible"] == [event["speaker"]]` evaluates to `False`. `shotXXX-camera.wav` is written as pure silence, `story_pictures.py` injects `"Silent reaction, mouth closed, nobody speaks"`, and MiniMax H3 clamps the speaker's mouth shut while their line plays on `mix.wav`.

* **Fix:** Change the `camera.wav` routing condition to `event["speaker"] in shot["visible"]` whenever the shot uses single-face framing (`shoulder`, where the listener is turned away) or when H3 prompt speaker-binding (`S1` vs. `S2`) is active, and stop `screenplay.py` from erasing co-present actors when `Camera: wide` or `medium` is explicitly locked.



### C. Four Audio & Lip-Sync Hazards in `story_audio.py`

Keeping lip-sync native to MiniMax H3 (`LCH3AudioSync`) means H3's mouth quality is bounded by the timing and cleanliness of `voices/*.wav` and `*-camera.wav`. `story_audio.py` currently has four issues:

1. **`word_boundary()` aligns `[cut]` using scratch Piper renders:** Even when a user supplies `--recording shot001-l1=human.wav` (or you upgrade to a cloned voice), `word_boundary()` calls `performance(part, cache, None)`—synthesizing two scratch **Piper** phrases (`prefix` and `suffix`) and running spectral DTW against `signal`. Aligning synthetic Piper timbre against a different human or cloned voice is brittle, and synthesizing half-sentences alters TTS prosody right at the cut point.
2. **Untrimmed TTS dead air stacks with fixed timeline padding:** `performance()` normalizes active samples (`abs(samples) > .012`) without trimming leading or trailing silence. `write_performances()` then adds `.32s` (`early`) or `.78s` (`after_beat`) lead-in plus `.38s` release padding on top of whatever dead air Piper or an MP3 encoder already left in the clip—explaining the sluggish pauses on short exchanges in *Night Desk*.


3. **Aliased linear resampling (`np.interp`):** Line 64 resamples non-48 kHz audio with `np.interp(...)`. Linear interpolation without an anti-aliasing low-pass filter folds high-frequency artifacts into the waveform fed to `minimax_h3_audio_vae_fp32` and `mix.wav`. Use `scipy.signal.resample_poly` (already imported in `sync_mouth.py`) or `ffmpeg -ar 48000`.


4. **Wasted Rhubarb CPU runs:** `performance()` calls `_, samples, _ = speech(...)`, which executes `rhubarb` viseme extraction on every new line only to discard the third tuple element. Drop Rhubarb from the H3 path completely.



### D. `sets.py` Builds an Office Inside Every Non-Lobby Location

Inspecting `sets.py` explains why moving beyond *The Spare Key*'s lobby is risky right now:

* `sets.py::build()` only knows three indoor layouts: `reception` (triggered by `"front|reception desk"`, which builds the exact teal 55-key hook wall, marble columns, and walnut counter from *The Spare Key*), `radio_room` (transceiver + mic), and a single generic `interior` (which places an office desk, blotter, document stack, grey filing cabinet, and notice board in every room).
* If you run `spare-key/05.txt` in the hotel suite or corridor, Blender builds an office desk, filing cabinet, and notice board.


* Similarly, `build_prop()` only models `key`, `pendant`, `wristband`, and a fallback `15.9 × 0.9 × 9.7 cm` flat box (`envelope`). Any new `@prop` (`@mug`, `@gun`, `@phone`, `@lantern`) renders in Blender guides and insert layouts as a flat envelope slab.

### E. `extension.py` Splices Independently Normalized Audio Mixes Without Crossfades

In `story_audio.py`, `mix.wav` is peak-normalized per run (`mix / max(1., np.max(abs(mix)) / .96)`). When `extension.py::prepend()` joins an existing edit with newly extended shots, it concatenates the raw WAV frames of `cut/mix.wav` and `project/mix.wav` byte-for-byte. If Part 1 had a loud knock cue or raised voice and Part 2 is quiet dialogue, the background room-tone noise floor jumps audibly at the cut and risks a zero-crossing click. Store unnormalized float stems (or record the normalization gain scalar in `render.json`) and apply a 15–20 ms equal-power crossfade across the room-tone bed at extension joins.

---

## 2. Fixing `--reuse-unchanged` and Leveraging Your Unsloth Studio Setup

Seeing `scene_director.py` alongside `.omp/hooks/post/unsloth-log.ts` connects two major pieces of your stack:

1. **Why `--reuse-unchanged` Currently Degrades Edited Scenes:**
In `scene_director.py::beat_dependencies()`, `keys` is indexed by positional `beat["id"]` (`shot001`, `shot002`), and `adjacent` hashes neighboring beat dicts that *also* embed positional shot and line IDs (`shot002-l1`). Inserting one beat invalidates every downstream key. Worse, when a beat *does* change, `revise_saved()` does:
```python
answer = {k:saved["decisions"][k] if k in kept else local[k] for k in keys}

```


Instead of re-directing only the dirty beat(s) with an LLM, it silently falls back to `local[k]`—the static `i % 2` heuristic with `response="still"`.
* **Fix:** Key `beat_dependencies()` on content/anchor `beat_id`s (stripping positional indices from `adjacent` hashes), and add a partial-window LLM call that sends `(dirty_beat + frozen_prev_decision + frozen_next_decision)` to your local GGUF planner so local edits get real direction rather than `still` fallbacks.


2. **Wire `scene_director.py` Into Local `llama-completion -ngl 99` + Unsloth LoRA:**
`specification(plan)` already builds the exact flat JSON Schema (`record(**fields)`) that `director.py::ask()` passes to `llama-completion -jf`. Right now `scene_director.py` only calls `CloudPlanner(OpenRouter)` or `local` heuristics. Adding a `--director-model local` branch calling `director.ask(..., ngl=99)` takes ~15 lines of code and uses 0 MiB of VRAM during ComfyUI execution because planning finishes before ComfyUI starts.
Furthermore, since `.omp/hooks/post/unsloth-log.ts` shows you already run **Unsloth Studio via MCP** on `F:/film-pipeline`, you have an ideal local fine-tuning loop: export approved `(scene_json_input -> director_decisions)` pairs from episodes that pass `review.py` + `review_sync.py` and fine-tune a Qwen3-4B or Qwen3-8B GGUF planner in Unsloth Studio so local offline scene direction matches DeepSeek Flash quality. *(Quick DX fix in `unsloth-log.ts`: replace the hardcoded `"F:/film-pipeline"` fallback strings on lines 13–15 with `path.resolve(import.meta.dirname, "../../..")` so the hook works on any checkout path.)*



---

## 3. Upgrading `casting.py` and `sets.py` Without Blowing Up Complexity

### Decoupling `casting.py` From the 2-Voice (`Kristin`/`Ryan`) Bottleneck

Right now `casting.py::load_actor()` and `cast()` enforce `info["voice"] not in VOICES`, locking every series to two Piper voices (`Kristin` and `Ryan`). Any scene with two men or two women has identical voices talking to each other.

* Keep `"Kristin"` and `"Ryan"` valid so existing `actor@version` SHA-256 digests (`june`, `eli`) verify untouched.


* Extend `actor.json` (`format: 2`) to allow a `voice` spec pointing either to an expanded local fast-TTS preset table (e.g., 8–10 distinct Kokoro-82M ONNX voices on CPU) or a 6-second `voice.wav` stored right beside `portrait.png` in `output/actors/<actor>/<version>/` for a pre-ComfyUI zero-shot voice-cloning worker. All generated line WAVs still flow through `write_performances()` into MiniMax H3's `LCH3AudioSync` unchanged.



### Modular Room & Prop Kits in `sets.py`

You don't need complex 3D assets in `sets.py`—H3 and FLUX only need clean coarse silhouettes, plausible scale, and non-contradictory furniture. Replace the hardcoded `if reception:` / `elif radio_room:` branches with:

* **6–8 composable furniture primitives** (`counter`, `desk_chair`, `bed`, `sofa_table`, `corridor_doors`, `shelving`, `empty_room`) selected once per location by schema enum when a place is declared (`Location Hotel Suite: ...` $\rightarrow$ `kit="bedroom"`).
* **6 parametric prop primitives + bounding box dimensions** (`flat_card`, `small_hardware`, `cylinder_cup`, `handset`, `bag_box`, `wearable` + `[length_m, width_m, height_m]`) so `@envelope`, `@mug`, or `@revolver` automatically get accurate 3D grip scale in insert and handoff shots without hand-coding new Python geometry per prop.

---

## 4. Updated Priority Order for Your First 2 Weeks

With the full codebase visible, here is how I would adjust your immediate execution order before rendering *The Spare Key* Episode 5:

1. **Fix the Multi-Character & Audio Traps First (1–2 days):**
* Scope `scene_director.py`'s `cast` and `partner` lookup to the **active scene's participants** (fixing the 3rd-character series bug) and remove the `bow tie` heuristic and 1-bridge episode cap.
* Trim leading/trailing TTS silence in `story_audio.py::performance()`, swap `np.interp` for `resample_poly`, stop calling `rhubarb`, and replace `word_boundary()`'s scratch-Piper DTW with local Whisper word timestamps so `[cut]` works reliably across any voice or `--recording`.
* Fix `extension.py::prepend()` audio normalization/crossfade and disable Blender's clay mouth shape-key on H3 steering renders (`guides/*.mp4`) while keeping it in `preview.mp4`.




2. **ComfyUI Weight Retention & `FL2VA`/`REF2VA` Batching (1–2 days):**
* Remove `--cache-none` in `local_engine.py`, group `missing` shots in `h3.py::render_takes()` by checkpoint (`fl2va` batch, then `ref2va` batch), and keep the ComfyUI session open across `choose_takes()` retries to avoid cold-reloading 20GB+ weights and flirting with the 16,283 MiB VRAM ceiling.




3. **Stable Beat IDs + Per-Shot Guide Reuse (2–3 days):**
* Move `screenplay.py`, `scene_director.py::beat_dependencies()`, `story_pictures.py::seed_for()`, and `reuse.py` off positional `shot001` IDs onto content/anchor `beat_id`s, and scope `reuse.py::stable_guides()` to per-shot cast/set/prop subsets.




4. **Composable `sets.py` Kits + Local `-ngl 99` Scene Director (3–4 days):**
* Add `bedroom` / `corridor` / `table_two_hander` kits and parametric prop bounding boxes to `sets.py` so `spare-key/05.txt` doesn't stage June and Eli around an office filing cabinet, and hook `scene_director.py` up to `llama-completion -ngl 99`.





Would you like concrete drop-in replacement code for `story_audio.py` (silence trimming, polyphase resampling, and Whisper `[cut]` alignment) or the `scene_director.py` active-cast and local `-ngl 99` patch first?

Pasting that last 20% paid off. Seeing `audio.py`, `setup_runtime.py`, `engine-requirements.txt`, `finishing.py`, `score.py`, `01-directed.txt`, `04.txt`, `crossing-first/film.json`, and the full `tests/` suite together exposed several hidden root causes—and one looming landmine for *The Spare Key* Episode 5—that were invisible from the first bundle alone.

---

## 1. Six High-Signal Findings From the Remaining Files

### 1. A Hidden Landmine Waiting in `04.txt` / `05.txt` (`sets.py` $\times$ `match_blocking`)

In `examples/spare-key/04.txt`, the story moves through `INT. Corridor`, `INT. Memory` (hospital ward), and `INT. Suite` (carved walnut bed, velvet drapes, oak nightstand). As noted earlier, `sets.py::build()` constructs an **office desk, desk chair, blotter, document stack, grey filing cabinet, and notice board** inside every non-lobby indoor location.

Why didn't `04.txt` render office furniture inside the hotel bedroom? Only by accident: `04.txt` ran without `--scene-director` or `--bookends`, so `notes` was empty in `episodes.py`, causing `story_pictures.py::match_blocking()` to hit `if not notes and not re.search(r"\b(?:reception|front) desk\b", ...): continue` and throw the Blender renders away. The moment you turn on `--scene-director` or `--bookends` for `05.txt` in `INT. Suite`, `notes` becomes truthy and `match_blocking()` feeds Blender's office desk and filing cabinet diagrams straight into FLUX as `Image N is a staging diagram`. Fixing `sets.py` (or adding an explicit `"kit": "unfurnished"` / `"bedroom"` / `"corridor"` mode) is mandatory before using `scene_director` outside a reception lobby.

### 2. The Real Cause of Sluggish Dialogue Pacing (and `(tight)` Spam)

`audio.py::speech()` *does* trim Piper's raw output (`35 ms` lead, `70 ms` tail)—while external `--recording` files in `story_audio.py::performance()` skip that trim—and `audio.py::saved_speech()` upsamples every 22.05 kHz Piper WAV to 48 kHz using aliased linear interpolation (`np.interp`) while running `rhubarb` viseme extraction on every uncached line even though native H3 discards the visemes.

More importantly, `01-directed.txt` and `WRITING.md` expose why short exchanges drag unless you manually tag `(tight)` on almost every line:

* In **screenplay mode**, `story_audio.py::write_performances()` enforces a **4.2-second minimum shot floor** (`101` frames) on every speaking beat unless `Hold:` is set or the first line has `(tight)` (which drops the floor to `0.75s`). A crisp two-word reply (`"Now?"` or `"I know."`) gets padded out to 4.2 seconds of dead air unless the writer remembers `(tight)`.
* In **prose mode** (*Night Desk*), `director.py::draft()` constrains shot `seconds` to `enum: [5, 8, 10]`, locking every short line to at least **5.0 seconds** (`120` frames).



**Fix:** Drop the arbitrary `4.2s` / `5.0s` speaking floors. Derive default shot length directly from `speech_samples + lead + release` (clamped to a `1.4s` minimum cut length for readability unless `Hold:` requests longer), so natural dialogue paces briskly without spamming `(tight)`.

### 3. FLUX Slot-Index Prompt Leakage in the Screenplay DSL (`01-directed.txt`)

Look at Shot 1's `End frame:` line in `examples/spare-key/01-directed.txt`:

> `End frame: Reposition the entire man to match the smaller figure in image 2... Preserve image 1 exactly everywhere else...`

That forces the screenwriter to know `story_pictures.py`'s internal FLUX `ReferenceLatent` array indices (`image 1` = opening frame, `image 2` = `blocking_end_shot001`). If your code ever prepends a cast or room reference, `image 1` and `image 2` shift and the script silently breaks. Keep `End frame:` strictly in world/story terms (`Eli stands centered at the counter facing June`) and let `match_blocking()` wrap the `"Preserve image 1, match pose in image 2"` boilerplate automatically.

### 4. `runtime/inference-env` Already Has the Libraries You Need—While `setup_runtime.py` Strips CUDA From `llama.cpp`

Two big operational surprises in `engine-requirements.txt` and `setup_runtime.py`:

* **Zero new dependencies needed for clean schemas & audio:** `runtime/inference-env` already ships with **`pydantic==2.14.3`**, **`scipy==1.18.1`**, **`av==19.0.0`**, **`filelock==4.2.12`**, **`blake3==1.0.11`**, **`typer==0.29.1`**, and **`rich==15.0.0`** alongside `torch==2.11.0+cu130`. You can immediately replace `np.interp` with `scipy.signal.resample_poly`, replace custom `check_shape()` / `record()` dicts with Pydantic v2 models (`model_json_schema()`), and replace raw `msvcrt.locking` with `filelock` without adding a single wheel.
* **Why `-ngl 99` requires a `setup_runtime.py` tweak:** Line 14 of `setup_runtime.py` copies only `ggml-cpu*.dll` into `runtime/llama/`, leaving out `ggml-cuda*.dll` and `cublas*.dll`. When upgrading `director.py` to GPU-offload a stronger 8B–14B GGUF planner (`-ngl 99`) prior to ComfyUI launch, update `setup_runtime.py` to copy the CUDA backend DLLs from the Windows `llama.cpp` CUDA build.



### 5. Surgical Zero-GPU Rescue Tools in `finishing.py` Are Isolated From `episodes.py`

`finishing.py::normalize()` already contains two high-value post-processing tools built for the earlier `office` cut:

* **`reaction_lead`:** Replaces an early camera jump during a listening pause with steady silent frames from later in the *same* H3 take, crossfading seamlessly before the first spoken syllable without shifting audio sync.
* **`moving_region`:** Applies a feathered polygon matte so a drifting background wall/door stays locked to frame 0 while the actor's face and torso move naturally inside the matte.

Right now `episodes.py` passes `finish(..., takes, ...)` with `framing=None`. Passing an optional `project/"framing.json"` (keyed to `for_take` SHA-256 just like `h3-office.framing.json`) into `episodes.py` lets you fix minor background drift (like Episode 3 Shot 11's sliding window) in 2 seconds on CPU instead of re-rolling H3 seeds on the GPU. Also check `score.py::mix()`: lines 76–78 apply a fixed 4-tap indoor slapback echo (`22–92 ms`) to *every* vocal line—including `EXT.` street/platform scenes and `(radio)` lines. Bypassing that room echo on `EXT.` locations and `radio` lines will noticeably sharpen dialogue clarity.

### 6. unnecessarily Redundant Binaries & Blender I/O Overhead

* **~300 MB of duplicate/obsolete MP4s in `TakeFive/films/spare-key/`:** `films/spare-key/h3-dialogue/01..04.mp4` (`125 MB`) are exact byte-for-byte duplicates of `films/spare-key/01..04.mp4`, and `films/spare-key/native-h3/01..04.mp4` (`171 MB`) is the older comparison folder that `docs/production.md` explicitly warns to ignore. Deleting those two redundant subfolders immediately trims ~296 MB from the tree.


* **Thousands of unnecessary PNG reads in `steering/film.py::audit()`:** For a 1,953-frame episode (`04.txt`), `audit()` writes and re-opens 1,953 separate 16-bit PNGs from `ids/frame-XXXX.png` in Python just to check character pixel visibility, even though `blender_film.py` already runs on Blender 5.2.2 (`BLENDER_WORKBENCH` is already proven fast in `takefive/blender_scene.py`) and projects exact 3D bone coordinates via `world_to_camera_view`. Computing actor visibility bounds directly via `world_to_camera_view` inside Blender eliminates the entire `ids/` compositor pass and thousands of disk reads per run.



---

## 2. Bridging Your Two Best Ideas: `crossing-first/film.json` + `episodes.py`

Seeing `TakeFive/films/signal-in-the-snow/crossing-first/film.json` clarifies what *Three Taps* does better than *The Spare Key*, and vice versa:

* **`crossing-first/film.json` has a superior Spatial & Asset Composition DAG:** Being able to declare sub-assets (`receiver` $\rightarrow$ `mic`; `walkie` $\rightarrow$ `charger`; `[mic, charger, desk_lamp, chair]` $\rightarrow$ `workstation` $\rightarrow$ `cabin_sealed`) and swap `asset_variants: {"james": "james_green"}` via `TopologicalSorter` in `film_assets.py` solves set/prop coherence far better than flat one-line `Location` strings.


* **`episodes.py` + `h3.py` has a vastly superior Execution & Audio Engine:** Sample-locked master `mix.wav` + per-shot `*-camera.wav`, `LCH3AudioSync` native lip-sync, 8-step `FL2VA` / 4-step Turbo+VSA `REF2VA` (~3.5 min/shot vs. 54 min/shot in `directed_video.py`), and automated `choose_takes()` face/mouth retries.



**How to merge them cleanly:** Keep `episodes.py`'s screenplay/prose flow and H3 renderer as the single production engine, and adopt `film_assets.py`'s optional parent/reference asset DAG inside `continuity.json` / screenplay headers (e.g., allowing `Prop @charger (uses @walkie): ...` and `Location Workstation (uses @charger, @mic): ...`). Then port `--guide-take` into `episodes.py` so landscape and vertical cuts share one 4-step/8-step native-audio H3 backend, retiring `directed_film.py` and `codex.cmd`.

---

## 3. Tightening Launchers & Test Coverage

* **Collapse 9 Root Launchers Down to 2:** At `TakeFive/` root you currently have `Make-Episode.cmd`, `Make-Film.cmd`, `Directed-Film.cmd`, `Generate-H3.cmd`, `Generate-Realistic.cmd`, `Generate-Snow.cmd`, `Make-OpenRouter-Shot.cmd`, `Make-Steering-Video.cmd`, and `Render.cmd`. Keep **`Make-Episode.cmd`** (interactive/drop-target wrapper) and **`Make-Film.cmd`** (full CLI entry point), and move the 7 historical/experiment `.cmd` scripts into `archive/launchers/`.
* **Decouple QA Tests From Legacy `runtime/sync`:** Your 14 `unittest` files are fast and well-isolated, except `test_performance.py` skips the `review_sync` and `review_camera` tests unless the legacy MuseTalk Python 3.10 environment (`runtime/sync/python.exe`) exists. Install `opencv-python-headless` and `mediapipe` (or ONNX face/landmark weights) into `runtime/inference-env` so face/mouth/camera QA runs natively in Python 3.13 on every test run.
* **Add Two Missing Golden Integration Tests:**
1. **3-Character Multi-Set Scene Director Test:** Run a 3-person screenplay across two non-desk sets (`INT. Suite`, `EXT. Platform`) through `screenplay()` $\rightarrow$ `scene_director.direct()` $\rightarrow$ `episode.stage_plan()` $\rightarrow$ `match_blocking()` to verify `shoulder`/`pair` coverage works when `len(state["people"]) > 2` and no office desk geometry leaks into non-office rooms.


2. **Beat Insertion Cache-Preservation Test:** Insert a new 2-second reaction beat after Beat 1 in `01-directed.txt` and assert that downstream `beat_id`s, FLUX seeds, H3 graph keys, and `scene_director` dependency hashes for Beats 3–8 remain byte-identical.



---

## 4. Finalized 30-Day Backlog (Grounded in Full Repo)

Effort estimates (S = 1–3 days, M = 4–6 days, L = 6–8 days) assume one developer on your Windows RTX 4060 Ti 16GB machine; measured speedup percentages will vary with shot mix and clip lengths.

| Rank & Tier | Milestone | Exact Files Touched | Effort | Verification Gate |
| --- | --- | --- | --- | --- |
| **1. Quick Win** | **Audio Pacing, Resampling & Lip-Sync Cleanup** (Drop `4.2s`/`5s` speaking floors; replace `np.interp` with `scipy.signal.resample_poly`; drop `rhubarb`; trim `--recording` dead air; bypass `score.py` slapback on `EXT.`/`radio`; disable clay mouth flap in H3 `guides/*.mp4`) | `audio.py`, `story_audio.py`, `score.py`, `blender_film.py`, `director.py` | **S** | Short untagged replies pace naturally (~1.5–2.2s instead of 4.2–5.0s); zero `rhubarb` calls; guided `REF2VA` shots show cleaner M/B/P lip closures in `review_sync.py`. |
| **2. Quick Win** | **ComfyUI Weight Retention & Checkpoint Batching** (Remove `--cache-none`; batch `fl2va` shots then `ref2va` shots; keep one `LocalEngine` alive across `choose_takes` retries; tune voiced `REF2VA` steps/sparsity) | `local_engine.py`, `h3.py`, `make_film.py` | **S** | `engine-*.log` records $\le 2$ UNET/CLIP loads across a 17-shot episode; wall-clock H3 stage time drops ~15–25%; `peak_mib` stays $< 15,400$ MiB. |
| **3. Quick Win** | **Scene-Scoped Cast Bugfix, Stable Beat IDs & Per-Shot Guide Reuse** (Scope `scene_director.py` `cast` per scene; content-slug/anchor `beat_id`s; per-shot `reuse.stable_guides()`; lift `finishing.py` `framing.json` into `episodes.py`) | `scene_director.py`, `screenplay.py`, `story_pictures.py`, `reuse.py`, `episodes.py` | **S/M** | Adding a 3rd character to a series keeps `shoulder`/`pair` working in 2-person scenes; inserting Beat 2 in `03.txt` reuses all downstream shots with 0 GPU seconds. |
| **4. High-Impact Refactor** | **Set Kits, 3D Eyeline Projection & Workbench/Frustum Pre-Vis** (Replace `sets.py` universal office furniture with `bedroom`/`corridor`/`counter`/`unfurnished` kits + scaled prop boxes; drop `ids/` PNG loop for `world_to_camera_view` bounds & eyelines; wrap `End frame:` slot indices internally) | `sets.py`, `blender_film.py`, `blender_stage.py`, `steering/film.py`, `story_pictures.py` | **M** | Running `04.txt` / `05.txt` (`INT. Suite`) with `--scene-director` injects bedroom/corridor staging instead of an office desk; Blender pre-vis time drops $>60\%$. |
| **5. High-Impact Refactor** | **Tree Cleanup, Unified Pydantic IR & Episode `review.html`** (Delete ~296 MB duplicate MP4s in `films/spare-key/`; archive 7 legacy launchers & LTX/MuseTalk code; port `--guide-take` & topological asset DAG into `episodes.py`; emit episode `review.html` + 2-face/ArcFace QA in Python 3.13) | `takefive/` package, `films/spare-key/`, `review.py`, `review_sync.py` | **M** | Repo shrinks by ~300 MB; `codex.cmd` and `runtime/sync` are no longer required; every episode outputs a self-contained `review.html` dailies cockpit. |
| **6. Ambitious Bet** | **`-ngl 99` Local Qwen3 Scene Director + Unsloth LoRA Loop** (Bundle `ggml-cuda*.dll` in `setup_runtime.py`; wire `scene_director.py` to local `llama-completion -ngl 99` for full scenes & `--reuse-unchanged` dirty beats; fix `unsloth-log.ts` relative paths; export approved plans as Unsloth SFT data) | `setup_runtime.py`, `director.py`, `scene_director.py`, `.omp/hooks/post/unsloth-log.ts` | **M** | Full `--scene-director` runs 100% offline on an 8B–14B GGUF in $<10$ seconds before freeing all VRAM for ComfyUI, matching DeepSeek Flash coverage quality. |
| **7. Ambitious Bet** | **Multi-Voice Local Cloning + Whisper Word Alignment + H3 RefMod** (Pre-ComfyUI voice-cloning/Kokoro TTS subprocess writing `voices/*.wav`; Whisper word timestamps replacing Piper DTW for `[cut]` and `social.py` captions; 3-view actor turnarounds / H3 RefMod benchmark) | `casting.py`, `story_audio.py`, `social.py`, `h3.py` | **L** | Four+ distinct expressive character voices per episode driving native `LCH3AudioSync`; exact word-aligned `[cut]` bridges and captions; reduced profile-turn face drift.

 |

Everything is on the table now. Which milestone do you want to tackle first—Milestone 1 (`audio.py` / `story_audio.py` pacing & resampling cleanup), Milestone 2 (`local_engine.py` / `h3.py` weight caching & checkpoint batching), or Milestone 3/4 (fixing `scene_director.py` + `sets.py` so you can direct *The Spare Key* `05.txt` in the suite)?