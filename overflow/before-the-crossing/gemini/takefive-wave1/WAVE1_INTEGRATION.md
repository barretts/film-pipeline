# TakeFive — Wave 1 Integration Guide (Milestones 1, 2 & 3)

## What's Inside This Bundle
1. `TakeFive/takefive/voice_providers.py` — Pluggable `VoiceProvider` (`local:piper`, `local:command` for local GPU voice cloners / Kokoro, `api:tts` for OpenAI-compatible HTTP TTS), anti-aliased `resample_48k()` (`scipy.signal.resample_poly`), `trim_silence()`, `natural_shot_frames()`, and `should_apply_room_echo()`.
2. `TakeFive/takefive/motion_providers.py` — `comfy_engine_flags()` (drops `--cache-none`), `batch_h3_shots()` (groups `fl2va` then `ref2va` + adapter so 20GB+ checkpoints load at most once per run), `h3_profile_for_shot()` (6-step / 0.45-sparsity voiced REF2VA profile), and `resolve_motion_provider()`.
3. `TakeFive/takefive/beat_ids.py` — `assign_beat_ids()` (stable content-slug + `[beat:name]` anchors), `stable_seed()`, `scene_active_cast()` (fixes `scene_director.py`'s 3rd-character series bug), and `per_shot_guide_compatible()` (fixes `reuse.stable_guides()`'s whole-episode invalidation).
4. `TakeFive/takefive/framing_rescue.py` — Loads optional `project/framing.json` (`moving_region`, `reaction_lead`, `crop`) keyed by `for_take` SHA-256 into `episodes.py`.
5. `TakeFive/tests/test_wave1.py` — Full `unittest` suite verifying all Wave 1 upgrades.

## Exact Wiring Hooks
1. **Unzip** into `F:\film-pipeline\` and run tests:
   ```powershell
   .\TakeFive\runtime\inference-env\Scripts\python.exe -B -m unittest discover -s TakeFive\tests -p "test_wave1.py" -v
   ```
2. **`TakeFive/generation/local_engine.py`**: Replace the hardcoded `flags = ["--lowvram","--reserve-vram","1.0"]` and remove `"--cache-none"` using `takefive.motion_providers.comfy_engine_flags(cpu=cpu, extensions=extensions)`.
3. **`TakeFive/generation/h3.py`**: Before `for name in missing:`, sort with `missing = batch_h3_shots(missing, plan["direction"]["shots"])` and apply `h3_profile_for_shot()` in `graph_for()`.
4. **`TakeFive/takefive/story_audio.py` & `audio.py`**: Replace `np.interp(...)` with `resample_48k(...)`, trim `--recording` imports with `trim_silence(...)`, and compute default shot lengths with `natural_shot_frames(...)`.
5. **`TakeFive/takefive/scene_director.py`**: Replace `cast = list(plan["state"]["people"])` with `scene_active_cast(shots, i)` per beat.
6. **`TakeFive/generation/episodes.py`**: Pass `framing=active_framing_for_takes(load_framing_overrides(project), shot_hashes)` into `finish(...)`.
