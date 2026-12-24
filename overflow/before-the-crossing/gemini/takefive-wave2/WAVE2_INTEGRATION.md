# TakeFive — Wave 2 Integration Guide (Milestones 4 & 5)

## What's Inside This Bundle
1. `TakeFive/takefive/ir.py` — Pydantic v2 schemas (`StillIntent`, `AssetNode`, `EyelineVector`, `BeatSpec`, `ProviderConfig`) + topological asset DAG resolver (`resolve_asset_dag`).
2. `TakeFive/takefive/image_providers.py` — Swappable still-image backends (`local:flux2-klein`, `local:comfy-workflow`, `api:image:<model>`) decoupled from FLUX-specific prompt indices.
3. `TakeFive/steering/sets_kits.py` — Composable Blender room kits (`bedroom`, `corridor`, `counter_lobby`, `table_room`, `radio_room`, `exterior`, `unfurnished`), parametric prop dimensions, `BLENDER_WORKBENCH` helper, and 3D `compute_eyeline_vector()`.
4. `TakeFive/takefive/dailies.py` — Offline `review.html` dailies cockpit generator (`python -m takefive.dailies <revision_dir>`).
5. `TakeFive/takefive/doctor.py` — 2-second environment & hardware health check (`python -m takefive.doctor`).
6. `scripts/cleanup_repo.ps1` — Dry-run-by-default PowerShell cleanup script archiving 7 legacy `.cmd` launchers and clearing ~296 MB of duplicate MP4s.
7. `TakeFive/tests/test_wave2.py` — Automated `unittest` suite covering all Wave 2 modules.

## Quick Drop-In Steps
1. Unzip into your repo root (`F:\film-pipeline\`) so files land under `TakeFive/` and `scripts/`.
2. Run the new test suite:
   ```powershell
   .\TakeFive\runtime\inference-env\Scripts\python.exe -B -m unittest discover -s TakeFive\tests -p "test_wave2.py"
   ```
3. Run the health check and generate a `review.html` for an existing episode revision:
   ```powershell
   .\TakeFive\runtime\inference-env\Scripts\python.exe -B -m takefive.doctor
   .\TakeFive\runtime\inference-env\Scripts\python.exe -B -m takefive.dailies TakeFive\output\series\spare-key\e04\<revision>
   ```
4. Preview the repo cleanup (dry run first, then pass `-Apply`):
   ```powershell
   powershell -ExecutionPolicy Bypass -File .\scripts\cleanup_repo.ps1
   ```
