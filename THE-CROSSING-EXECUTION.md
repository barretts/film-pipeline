# How I made The Crossing

**I used three separate launches.** I sent a screenplay plus an extra directing brief to DeepSeek, ran its Python through TakeFive’s Blender builder, then handed the saved scene and the screenplay to Make-Film. I also changed one production code path before rendering. The final launch automated the remaining work through the finished edit.

The distinction matters for someone trying to repeat this. The screenplay alone does not contain all my instructions. The film also depends on a library from *Last Gear*. I did not create new actors or reference photographs during this run.

## The result

~~~text
F:\film-pipeline\TakeFive\work\direct-guide\the-crossing\film-89d805222379dd22\film.mp4
F:\film-pipeline\TakeFive\work\direct-guide\the-crossing\film-89d805222379dd22\film-and-guide.mp4
F:\film-pipeline\TakeFive\work\direct-guide\build-dnjoeak5\guide.blend
~~~

The film runs six seconds. In the comparison, the finished picture is above the synchronized Blender guide. [The separate visual review](THE-CROSSING-REVIEW.md) covers the result and its shortcomings.

## 1. I saved the previous work and chose the scope

I checked Git status, the existing launcher, the Blender exporter, the FLUX recipe and the project skills for writing, directing, Blender and FLUX. I committed the prior implementation and revised Last Gear Blender assets as `056114e`. I left unrelated local backups and portable exports outside that commit. The new screenplay and preview change came **after** that checkpoint.

I chose a short landscape action scene to exercise a new DeepSeek-directed animation with known subjects. I chose a shallow ford because the splash could briefly hide the pursuer and give its reappearance a clear story beat. I assigned Lena to the wheel and Finn to the passenger seat. I specified two moving camera angles, continuous travel and no dialogue. This run did not exercise speech, lip sync, new casting or a portrait episode.

I checked that the local Ume queue at `http://127.0.0.1:8188/queue` was empty. I used the installed Blender 5.2, the TakeFive inference environment and the configured OpenRouter key file. I did not reinstall any models or upload the Blender file, guide images, actor photographs or footage. The cloud calls carried text, source instructions and numeric scene measurements.

## 2. I wrote the screenplay and chose the references

I saved [the-crossing.txt](TakeFive/examples/floodline/the-crossing.txt) with the existing actor bindings, wardrobe, location and prop IDs. Here is the screenplay portion of the actual request.

~~~text
Title: The Crossing
Cast Finn (Ryan): A lean man of thirty with close-cropped black hair, brown skin and a short beard.
Wardrobe Finn: Khaki cap, dark sunglasses and a faded green shirt.
Cast Lena (Kristin): A woman of thirty with olive skin and a windblown dark ponytail.
Wardrobe Lena: Red silk scarf and a tan canvas field jacket.
Location Jungle road: A tropical logging road, dense palms, tangled vines, wet tire ruts and amber dust in shafts of afternoon sunlight.
Prop Jeep: A weathered burnt-orange open-top Jeep with black roll cage, round headlights and a rear spare tire.
Prop Allosaurus: A living adult Allosaurus, enormous bipedal predator with olive-brown striped scales, rust-colored brow ridges and a long muscular tail. Wildlife photography.

EXT. Jungle road
Lena drives the @Jeep hard into a shallow river ford. Finn braces against the roll bar. A single @Allosaurus barrels after them on the same road. Two fans of white water climb past the spinning wheels and briefly hide the animal. A wall of sound swallows its footfalls.

The @Jeep climbs the far bank without slowing. Finn twists to look back through the falling mist. The @Allosaurus bursts through the spray, closer than before, its raised tail balancing each stride. Lena leans into the wheel and the engine climbs over a sudden bellow. Cut at speed.
~~~

I selected the following inputs. Paths below are relative to `F:\film-pipeline\TakeFive` unless stated otherwise.

| Input | Purpose |
|---|---|
| `examples/floodline/last-gear-flux3.json` | Local ComfyUI graph, caption example, reference order, mesh prefixes and box descriptions |
| `work/direct-guide/last-gear-noise010-tdpcajpc/continuity.json` | Checksums for the existing reference library |
| `work/direct-guide/last-gear-noise010-tdpcajpc/looks/` | Existing portraits, wardrobe, vehicle, animal and road photographs |
| `output/actors/` | Local actor library for the screenplay bindings |
| `$HOME/Desktop/second/openrouter.txt` | Existing key file used by the director client. The secret is omitted from this document. |

The old library folder name contains `noise010`. It identifies the source photographs. The current FLUX graph feeds the clean Blender image directly into the reference node.

## 3. I sent a custom Blender request to DeepSeek

**This was the main manual intervention.** I wrote an inline Python invocation of `direct_guide.from_text`. It read the saved screenplay and appended instructions in memory. I specified the duration, cut frame, camera constraints, seat assignments, tail behavior through the screenplay, object naming and marker conventions. DeepSeek chose the detailed geometry, movements, camera paths and implementation.

The request used `deepseek/deepseek-v4.1-flash-1214` via OpenRouter. The original invocation used `--uncapped` and left reasoning at the model default. Running it again incurs a new charge and can produce different source. **To inspect the original run, open the saved files instead of running these commands.**

### Exact PowerShell invocation from the repository root

~~~powershell
Set-Location TakeFive
@'
import sys
from pathlib import Path
sys.path.insert(0,'generation')
import direct_guide as dg, argparse
parser=argparse.ArgumentParser()
dg.options(parser)
a=parser.parse_args(['--submit','--uncapped','--env-file',str(Path.home()/'Desktop/second/openrouter.txt')])
brief=Path('examples/floodline/the-crossing.txt').read_text()+"""
Direct a new photoreal film's lightweight Blender 5.2 EEVEE color motion guide. 16:9, 24 fps, frames 1-144, exactly two camera markers on frames 1 and 73, one camera per paragraph. Choose compelling moving oblique angles, no overhead or dead-on. Show both subjects and both riders at first and last frame of each shot. Spray briefly veils the animal mid-action only. Keep travel continuous. Lena drives vehicle left, Finn passenger right. No dialogue or titles. Make silhouettes distinct, use animated articulated running legs, rich jungle parallax, warm sunlight and fill. Use efficient geometry, no simulation. For projected boxes name all mesh objects by prefix JEEP_, DINO_, GIRL_ for Lena and GUY_ for Finn, in collections JEEP, DINO, CHARACTERS. All scenery in ENV, spray FX, markers GUIDE. Parent empties M_JEEP_FRONT and M_JEEP_REAR centered on grille and rear, M_GIRL_HEAD, M_GUY_HEAD, M_DINO_HEAD, M_DINO_SNOUT, M_DINO_TAIL, M_DINO_HIPS to moving parts. Use only bpy, mathutils, bmesh, math, random. No external files. Use Blender 5.2 APIs, no legacy action.fcurves or material.blend_method."""
dg.from_text(brief,a,parser)
'@ | ./runtime/inference-env/Scripts/python.exe -B -
~~~

The client also supplied the following system message, assembled from its built-in Blender instructions and the direct-animation skill. This is the text in the saved request.

~~~text
Return self-contained Blender Python source for an editable animated scene. Use the writer's brief to direct the scene, movement and cameras. Set the frame range, playback rate and active camera. If you cut between cameras, bind them to Blender timeline markers. Return only Python source. The local runner will save the Blender file. Do not save or render anything in the source you return.
Direct the entire animation in one consistent world. Choose geometry, performances, lens, camera paths and cuts freely. Preserve the writer's identities, travel direction and ongoing movement across edits. Use distinct material colors for overlapping subjects and terrain. Track moving subjects with the camera while retaining background parallax. Keep the action going through the last frame unless the story calls for a stop.

Give important subjects stable names. For photographic alignment, parent named empty markers to relevant landmarks, for example M_VEHICLE_FRONT, M_VEHICLE_REAR or M_LENA_HEAD. These communicate orientation and projection without prescribing how to build the scene. Name camera markers descriptively.

For subjects with a meaningful facing direction, attach M_<ID>_FRONT and M_<ID>_REAR on the longitudinal center line. For subjects that bank or roll add M_<ID>_TOP directly above the midpoint in local space. Keep these landmarks stable through motion so the camera sees consistent sides.
~~~

TakeFive created `work/direct-guide/run-34y__zvt/`. I monitored the single submission until it returned. I checked the receipt, imported modules, file operations and final camera setup before running the code. This was a source inspection, not a full security audit.

| Saved file | What it establishes |
|---|---|
| `request.json` | Exact system and user messages, model and request options |
| `response-body.bin` | Original response from OpenRouter |
| `receipt.json` | Completion status, model usage and billed cost |
| `generated.py` | Blender Python extracted from the reply |

## 4. I changed preview sizing while the director was working

The EEVEE exporter was producing a full-size guide even in preview mode. The film stage was taking its dimensions directly from that export, which would also have made H3 generate full-size video. I changed `generation/direct_production.py` to keep the guide stills at full resolution for FLUX and use a smaller, 32-pixel-aligned H3 preview grid. I changed the cache key so an earlier output would not be mistaken for this version.

For The Crossing, the guide canvas was 1280 × 704 and the H3 preview was 640 × 352. This adjustment applies to preview runs with a 1280-pixel longest side. It did not change the Blender animation or repair a generated image. The exact diff from the preceding checkpoint is in the appendix.

## 5. I built the editable scene locally

From here on, the commands start in the TakeFive directory. The producer and Blender builder were separate calls. I passed the returned source to the builder without rewriting it.

~~~powershell
Set-Location F:\film-pipeline\TakeFive
./runtime/inference-env/Scripts/python.exe -B generation/build_direct_guide.py work/direct-guide/run-34y__zvt/generated.py --blender 'F:/ue/Blender 5.2/blender.exe' --expect-seconds 6
~~~

The builder copied the source into `work/direct-guide/build-dnjoeak5/`, ran Blender, saved `guide.blend` and reopened it. It verified 144 frames over six seconds. I later compared the two copies of `generated.py` byte for byte. They match. The build folder also contains `build.log`, `reopen.log` and `guide.json`.

| Shot | Blender frames | Camera | Measured view relative to Jeep |
|---|---|---|---|
| 001 | 1–72 | `CAM_SHOT1_AHEAD_LEFT` | Front-left at both ends |
| 002 | 73–144 | `CAM_SHOT2_AHEAD_RIGHT` | Front-right at both ends |

## 6. I launched the complete local production using the saved scene

I passed the original script file, the new Blender file, the Last Gear FLUX recipe, the frozen photo library and the output directory to the launcher. I enabled fresh DeepSeek sequence direction. I did not pass the earlier Last Gear prompts as approved prompts.

~~~powershell
Set-Location F:\film-pipeline\TakeFive
./Make-Film.cmd examples/floodline/the-crossing.txt --blend work/direct-guide/build-dnjoeak5/guide.blend --blender 'F:/ue/Blender 5.2/blender.exe' --preview --flux3 examples/floodline/last-gear-flux3.json --photo-library work/direct-guide/last-gear-noise010-tdpcajpc --direct-sequence --env-file "$HOME/Desktop/second/openrouter.txt" --out work/direct-guide/the-crossing
~~~

This is the **historical command**. It may reuse cached material or incur fresh direction and rendering costs if inputs or code have changed. The `--blend` argument reuses the animation. The `--direct-sequence` argument still allows three further paid direction calls. A completely fresh build will have different run and build folder names.

The resulting production folder was `work/direct-guide/the-crossing/film-89d805222379dd22/`. The files in steps 7–10 are relative to that folder.

## 7. TakeFive exported the scene and DeepSeek checked the direction

1. TakeFive compiled the screenplay, resolved the cast and matched the two beats to the Blender cuts. It rendered the animation in EEVEE at eight preview samples, split the timeline at frame 73 and saved a guide clip and two endpoint PNGs per shot.
2. The exporter projected named objects and markers through the active cameras. It recorded subject bounds, orientation, lens, depth and movement in `guide-export.json`. The original EEVEE files are `shot001-guide.mp4`, `shot002-guide.mp4` and their corresponding `-start.png` and `-end.png` files.
3. The photo direction call produced four FLUX captions from the script, measured endpoint data, reference assignments and approved style example. The motion call produced two H3 prompts using the captions, durations and per-shot picture bindings.
4. The continuity call identified two issues in shot 001. The initial wording hid only the animal’s lower legs and weakened the sound cue that masks its footfalls. DeepSeek supplied one replacement motion paragraph covering both issues. TakeFive applied it automatically. No photo paragraphs changed.
5. TakeFive checked shot IDs, reference tags and vehicle orientation before sending work to FLUX. I monitored the progress and costs. I did not manually revise the prompts.

For the exact text, compare `draft-photos.json` with `prompts.json`, and `draft-motion.json` with `motion-prompts.json`. The findings are in `continuity-review.json`. The original payloads and replies are the `photo-*`, `motion-*` and `review-*` request and response JSON files.

## 8. Local FLUX 3 generated four endpoint photographs

TakeFive verified the source photos, copied them to the local production and Ume inputs, and queued four jobs in order. The graph used **FLUX 3 Image Klein INT8 ConvRot** at 1280 × 704, 16 steps, CFG 1, Euler, simple scheduler, denoise 1.0 and seed `139572023321553` for all four frames.

| Reference slot | Content |
|---|---|
| 0 | Current clean Blender frame for spatial guidance |
| 1 | Orange Jeep |
| 2 | Allosaurus |
| 3 | Lena in her tan jacket and red scarf |
| 4 | Finn in his cap and green shirt |
| 5 | Jungle road |

Each graph included five editable layout boxes in background, Jeep, Lena, Finn and Allosaurus order. TakeFive calculated the coordinates from Blender geometry and formatted them as top, left, bottom, right on a 0–1000 grid. **The box descriptions came from the shared recipe.** DeepSeek wrote frame-specific captions. The separate Last Gear experiment that asked DeepSeek for individual box descriptions was not part of this run.

The generated stills are `looks/shot001.png`, `looks/end_shot001.png`, `looks/shot002.png` and `looks/end_shot002.png`. Each has a same-stem JSON receipt in the production folder. The graph and job records are also in `opening-takes.json`. TakeFive released the idle Ume models before H3 ran.

## 9. Local MiniMax H3 generated motion and sound

TakeFive prepared both shots for REF2VA with the cast and prop photographs, their FLUX opening and closing images, and their Blender steering clips. The local preview used four steps, 0.75 sparsity and native H3 audio. Both shots used a closing image. The later start-only experiment from Last Gear was not applied here.

| Shot | Motion seed | Guide frames | Closing anchor, zero-based | Frames kept | Logged H3 time |
|---|---:|---:|---:|---:|---:|
| 001 | 3522078641 | 73 | 71 | 72 | 146.90 s |
| 002 | 2197644231 | 73 | 71 | 72 | 98.59 s |

The model grid required one extra held frame per shot. The edit retained the first 72 frames of each take. The inputs and graphs are recorded in `motion.json`, `guides/` and `h3-generation.json`. The accepted local takes are under `F:\film-pipeline\TakeFive\work\story-motion\8360888711ac9a51\accepted\picture`.

## 10. TakeFive edited the film and I verified delivery

TakeFive normalized the clips, trimmed the H3 sound to 144,000 samples per shot at 48 kHz, concatenated the sound into `mix.wav`, and assembled the cuts with FFmpeg. It produced the standalone film and a stacked comparison with the same audio. I ran the following metadata check.

~~~powershell
Set-Location F:\film-pipeline\TakeFive
Get-ChildItem work/direct-guide/the-crossing/film-89d805222379dd22/film*.mp4 | ForEach-Object {
    $_.Name
    ffprobe -v error -show_entries stream=codec_name,width,height,duration,nb_frames -of csv $_.FullName
}
~~~

| File | Video | Audio |
|---|---|---|
| `film.mp4` | H.264, 640 × 352, 144 frames at 24 fps | AAC, 6.000 s |
| `film-and-guide.mp4` | H.264, 640 × 704, 144 frames at 24 fps | AAC, 6.000 s |

The original standalone film SHA-256 in `run.json` is `5095827e29eb7356f300e1cfe84e9f8b6f5ba5789e1be1de7adb6843f6dddbbf`.

My first delivery check covered files, streams and duration. After you requested a visual review, I decoded temporary comparison sheets, inspected the four FLUX stills and the frames leading into each cut, and listened to the soundtrack. I did not regenerate or repair the film. The [review](THE-CROSSING-REVIEW.md) describes the rider, camera and continuity issues.

## Costs and work a future operator would still need to do

| DeepSeek pass | Recorded USD |
|---|---:|
| Blender source | 0.01210670 |
| FLUX captions | 0.00219374 |
| H3 motion and sound prompts | 0.00050308 |
| Continuity review | 0.00335434 |
| **Total** | **0.01815786** |

Local H3 generation took 245.49 seconds across both shots. That is not the total elapsed time. The director wait, Blender, FLUX, loading, editing and review added time. The API total excludes electricity, hardware and prior work to create the reference library.

For a different film, the operator still needs to select or prepare compatible cast and prop references, supply the extra Blender brief or its equivalent, select the model recipe and pass the generated scene into the film launcher. The existing toolchain handled the rest for this particular script. A plain screenplay submission has not been demonstrated to reproduce this entire run by itself.

## Appendix | Preview change used for this production

The following is the recorded change to `TakeFive/generation/direct_production.py` after commit `056114e`. It is already in the working tree at the time of writing. Do not apply it a second time.

~~~diff
diff --git a/TakeFive/generation/direct_production.py b/TakeFive/generation/direct_production.py
index e12c2d4..9bda28a 100644
--- a/TakeFive/generation/direct_production.py
+++ b/TakeFive/generation/direct_production.py
@@ -18,7 +18,7 @@ def finish_guide(blend, story, args):
             and re.search(r"(?im)^\s*(Cast|Actor|Location|Prop)\s+[^:\n]+:", story)):
         from episodes import compile_script
         plan, sources = compile_script(story, args, None, authored=True)
-    key = digest("direct-blender-film-v5-eevee-layout", source_hash, story, args.preview, args.sample,
+    key = digest("direct-blender-film-v6-preview-grid", source_hash, story, args.preview, args.sample,
                  plan, args.seed, args.style)
     if getattr(args, "guided_quality", "standard") != "standard":
         key = digest(key, args.guided_quality)
@@ -83,6 +83,10 @@ def finish_guide(blend, story, args):
                     compare(folder, manifest)
                     print(f"Last completed movie {published}", flush=True)
                     return published
+        # Keep the full EEVEE stills for FLUX. Conform only the H3 preview to its smaller grid.
+        if args.preview and max(manifest["width"], manifest["height"]) == 1280:
+            manifest = dict(manifest, **{dim: max(32, round(manifest[dim] / 64) * 32)
+                                         for dim in ("width", "height")})
         movie = Path(render(folder, manifest, story, plan, sources, args))
         frames = sum(shot["frames"] for shot in manifest["shots"])
         media = verify_film(movie, frames, manifest["width"], manifest["height"])
~~~
