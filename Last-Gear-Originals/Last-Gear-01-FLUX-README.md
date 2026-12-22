# Last Gear | FLUX 3 Image Klein + MiniMax H3 video

An eight-second daytime jungle chase follows Lena and Finn in an open Jeep as an Allosaurus closes in. This is the original four-step cut.

## Watch

- [Standalone film](Last-Gear-01-FLUX-Film.mp4) — 640 × 352.
- [Film and Blender guide](Last-Gear-01-FLUX-Film-and-Guide.mp4) — 640 × 704. The film is on top and the synchronized Blender animation is below. Both versions carry the film soundtrack.

Both MP4s use H.264 video at 24 fps and 48 kHz AAC audio. Each contains 192 frames. The files play independently of TakeFive. Keep this README beside them for the relative links to work.

## How the shots were made

The original jungle chase scene used Blender Workbench at 640 × 352 with flat material colors and studio lighting.

Local ComfyUI generated six stills with FLUX 3 Image Klein INT8 ConvRot. The workflow used 16 steps, CFG 1, Euler sampling and the simple scheduler. It fed the Blender frame directly into the reference inputs alongside five photographs. The layout node used projected boxes stored in its editor state. This is the original film before the later box JSON experiments.

The photographs represent the Jeep, Allosaurus, Lena, Finn and jungle road. The model named in the title created the opening and closing stills. Local MiniMax H3 REF2VA generated the moving picture and sound using the animated guide, stills and character and prop references. The sampler used four steps and 0.75 sparsity.

| Shot | Time in cut | Frames | Motion seed | What to compare |
|---|---|---:|---:|---|
| 001 | 0.00–2.50 s | 60 | 3280030091 | Aerial tracking. Watch the Jeep and pursuer follow the road. |
| 002 | 2.50–5.25 s | 66 | 3521152801 | Rear chase. Compare the spare tire, riders and distance to the animal. |
| 003 | 5.25–8.00 s | 66 | 2313031249 | Front tracking. Watch the closing gap and whether the Jeep keeps moving through the lunge. |

All three shots use both opening and ending images, including shot 003. TakeFive padded each motion guide to 73 frames by holding its last frame, then trimmed picture and audio to the lengths above. The later start-only ending and high-resolution trials are separate cuts.

## Comparing the three originals

MiniMax H3 Image and Nano Banana 3 share the same revised Blender animation, motion prompts and video seeds. They provide the closest comparison of the image generators. The local FLUX version used an earlier model of the scene, Workbench shading and different motion seeds. Differences involving FLUX may also reflect those changes.

## Production record

Local still generation incurred no image API fee. Local H3 generation took 441.15 seconds summed across the three logged takes. This excludes Blender, still generation, editing, electricity and hardware costs.

Source run within TakeFive: `work/direct-guide/film-338d65f63033c924`. Both videos were copied without re-encoding and verified against their source files.
