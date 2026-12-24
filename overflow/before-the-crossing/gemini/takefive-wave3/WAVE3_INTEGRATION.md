# TakeFive — Wave 3 Integration Guide (Milestones 6 & 7)

## What's Inside This Bundle
1. `TakeFive/takefive/budget.py` — Unified `BudgetLedger` (`work/budget.json`) with atomic pre-flight reservations and actual-cost settlement across all paid text, voice, image, and video API providers.
2. `TakeFive/takefive/local_director.py` — `llama_command()` / `ask_local_gguf()` with `-ngl 99` GPU offload (exiting cleanly before ComfyUI claims 16 GB VRAM), `CUDA_LLAMA_DLL_PATTERNS` for `setup_runtime.py`, and `replan_dirty_beats()` so `--reuse-unchanged` re-directs only dirty beats against frozen neighbors.
3. `TakeFive/takefive/alignment.py` — `WordSpan`, `find_cut_sample()`, `align_with_whisper_subprocess()`, and `phrase_timings_from_words()` replacing scratch-Piper DTW for `[cut]` dialogue bridges and `social.py` captions.
4. `TakeFive/takefive/turnarounds.py` — Backward-compatible `actor.json` v2 manifest (`front`, `three_quarter`, `profile`, `voice_ref.wav`, optional `refmod`), `resolve_actor_view()` from Blender camera yaw, and `attach_refmod_node()` for H3 `FL2VA`.
5. `tools/export_unsloth_sft.py` — Exports verified `(script + continuity -> director.json)` runs into Unsloth Studio ChatML JSONL (`work/unsloth-director-sft.jsonl`).
6. `TakeFive/tests/test_wave3.py` — Automated `unittest` suite verifying all Wave 3 modules.

## Quick Drop-In Steps
1. Unzip into `F:\film-pipeline\` and run tests:
   ```powershell
   .\TakeFive\runtime\inference-env\Scripts\python.exe -B -m unittest discover -s TakeFive\tests -p "test_wave3.py" -v
   ```
2. Update `TakeFive/setup_runtime.py` to use `CUDA_LLAMA_DLL_PATTERNS` from `takefive.local_director` when copying a CUDA-enabled Windows `llama.cpp` build into `runtime/llama/`.
3. Export your approved directing runs for Unsloth Studio fine-tuning:
   ```powershell
   .\TakeFive\runtime\inference-env\Scripts\python.exe -B tools\export_unsloth_sft.py TakeFive\output\series
   ```
4. In `.omp/hooks/post/unsloth-log.ts`, replace the hardcoded `"F:/film-pipeline"` defaults on lines 13-15 with `path.resolve(import.meta.dirname, "../../..")` so the hook works on any checkout path.
