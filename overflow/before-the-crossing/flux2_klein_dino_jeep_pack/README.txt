FLUX.2 Klein 4B (FP8) — Dino & Jeep Multi-Reference ComfyUI Pack
================================================================

CONTENTS
--------
1. input_images/
   - blocking_shot001.png      : Blender shaded blocking shot (recommended layout ref)
   - reference_grid.png        : Pre-stitched 5-asset reference sheet (1280x992, uncropped)
   - shot001-flat.png          : Original flat-color ID pass (optional alternative)
   - prop_jeep.jpg             : Orange Jeep reference
   - prop_allosaurus.jpg       : Allosaurus reference
   - look_lena_c2f5d03f33.jpg  : Lena character reference
   - look_finn_e80d2bf57f.jpg  : Finn character reference
   - set_jungle-road.jpg       : Jungle road environment reference

2. workflows/
   - flux2_klein_4b_grid_workflow.json  (RECOMMENDED — 2 refs: blocking_shot001 + reference_grid)
   - flux2_klein_4b_6ref_workflow.json  (ALTERNATIVE — all 6 individual refs chained)

   Both workflows use 100% built-in ComfyUI core nodes (no custom nodes needed).

REQUIRED MODELS
---------------
Place these in your standard ComfyUI model folders:
- ComfyUI/models/diffusion_models/flux-2-klein-4b-fp8.safetensors
- ComfyUI/models/text_encoders/qwen_3_4b.safetensors
- ComfyUI/models/vae/flux2-vae.safetensors

QUICK START
-----------
1. Copy ALL files from `input_images/` into your `ComfyUI/input/` folder.
2. Drag and drop `workflows/flux2_klein_4b_grid_workflow.json` onto the ComfyUI canvas.
3. Verify the 3 model loader dropdowns match your exact filenames.
4. Click Queue Prompt (defaults: 1280x704 matching your 640x352 Blender framing, 4 steps, CFG 1.0, Euler).

TIPS
----
- Increase `Flux2Scheduler` steps from 4 to 6-8 if you want crisper foliage/skin detail.
- If you swap to the non-distilled Base 4B model, raise `Flux2Scheduler` steps to 20 and `CFGGuider` to 3.5-5.0.
- To test the flat color pass instead, simply change `Ref Image 1` from `blocking_shot001.png` to `shot001-flat.png` and describe the color mapping (neon green = Allosaurus, orange = Jeep, pink = Lena, cyan = Finn) in the Positive Prompt.
