# Last Gear | Google Nano Banana 3 + MiniMax H3 video

An eight-second daytime jungle chase follows Lena and Finn in an open Jeep as an Allosaurus closes in. This is the original four-step cut.

## Watch

- [Standalone film](Last-Gear-03-Nano-Film.mp4) — 640 × 352.
- [Film and Blender guide](Last-Gear-03-Nano-Film-and-Guide.mp4) — 640 × 704. The film is on top and the synchronized Blender animation is below. Both versions carry the film soundtrack.

Both MP4s use H.264 video at 24 fps and 48 kHz AAC audio. Each contains 192 frames. The files play independently of TakeFive. Keep this README beside them for the relative links to work.

## How the shots were made

Blender EEVEE rendered the revised Jeep, riders and dinosaur at 1280 × 704. TakeFive scaled the motion guide to 640 × 352 for the video pass.

OpenRouter generated six stills with `google/gemini-nano-banana-3` at the 1K tier. Each request included an EEVEE frame for composition, five photographic references for appearance, and a caption with projected box coordinates and descriptions. The coordinates were supplied as prompt text.

The photographs represent the Jeep, Allosaurus, Lena, Finn and jungle road. The model named in the title created the opening and closing stills. Local MiniMax H3 REF2VA generated the moving picture and sound using the animated guide, stills and character and prop references. The sampler used four steps and 0.75 sparsity.

| Shot | Time in cut | Frames | Motion seed | What to compare |
|---|---|---:|---:|---|
| 001 | 0.00–2.50 s | 60 | 3321515762 | Aerial tracking. Watch the Jeep and pursuer follow the road. |
| 002 | 2.50–5.25 s | 66 | 3922712375 | Rear chase. Compare the spare tire, riders and distance to the animal. |
| 003 | 5.25–8.00 s | 66 | 2965811765 | Front tracking. Watch the closing gap and whether the Jeep keeps moving through the lunge. |

All three shots use both opening and ending images, including shot 003. TakeFive padded each motion guide to 73 frames by holding its last frame, then trimmed picture and audio to the lengths above. The later start-only ending and high-resolution trials are separate cuts.

## Comparing the three originals

MiniMax H3 Image and Nano Banana 3 share the same revised Blender animation, motion prompts and video seeds. They provide the closest comparison of the image generators. The local FLUX version used an earlier model of the scene, Workbench shading and different motion seeds. Differences involving FLUX may also reflect those changes.

## Production record

The six stills cost USD 0.3566 including the previously generated shot 003 ending. Local H3 generation took 343.06 seconds summed across the three logged takes. This excludes Blender, still generation, editing, electricity and hardware costs.

Source run within TakeFive: `work/direct-guide/last-gear-dual/nano-banana-3`. Both videos were copied without re-encoding and verified against their source files.
