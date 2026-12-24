# Directing library props from a screenplay

[Write an episode](../TakeFive/WRITING.md#give-a-prop-a-continuing-role) · [Browse the library](../TakeFive/assets/Blender/index.html) · [Rebuild or verify the models](../TakeFive/assets/README.md)

## No Vacancy

| Episode | Duration | Master frames | Lines | Verified reference images | Minimum audio match | Motion clips reused on final run |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 1 · A Late Arrival | 26.875 s | 645 | 5 | 16 | 0.9548 | 5 of 8 |
| 2 · The Wrong Ring | 25.750 s | 618 | 5 | 22 | 0.9636 | 7 of 8 |

[Episode 1](../TakeFive/Watch/no-vacancy/01-preview.mp4) · [Blender rehearsal](../TakeFive/Watch/no-vacancy/01-blender.mp4) · [Shot review](../TakeFive/Watch/no-vacancy/01-preview.html) · [Text](../TakeFive/examples/no-vacancy/01.txt)

[Episode 2](../TakeFive/Watch/no-vacancy/02-preview.mp4) · [Blender rehearsal](../TakeFive/Watch/no-vacancy/02-blender.mp4) · [Shot review](../TakeFive/Watch/no-vacancy/02-preview.html) · [Text](../TakeFive/examples/no-vacancy/02.txt)

The two new episodes use the same cast, wardrobe, voice presets and scarlet hotel key. The library has 85 selectable objects and 15 pieces of furniture across eight catalogs. A room kit chooses the furniture. Check the [key across both edits](../TakeFive/Watch/no-vacancy/key.jpg) and the [ring box reveal](../TakeFive/Watch/no-vacancy/ring.jpg). The pictures on these sheets come from decoded movie frames. The reference checks separately verify which images were supplied to generation. The review pages and movies live on the production machine. Git stores the scripts, generator and tests.

## Reproduce the two cuts

From `F:\film-pipeline\TakeFive` in PowerShell with the local runtime installed, run the first movie before rehearsing its sequel. A verified episode supplies the next episode's starting state. Use the same folder name, episode numbers and options to benefit from the saved takes.

~~~powershell
.\Check-Studio.cmd
.\Make-Episode.cmd examples/no-vacancy/01.txt --studio --lip-sync native --through guides
.\Make-Episode.cmd examples/no-vacancy/01.txt --studio --lip-sync native --preview
.\Make-Episode.cmd examples/no-vacancy/02.txt --studio --lip-sync native --through guides
.\Make-Episode.cmd examples/no-vacancy/02.txt --studio --lip-sync native --preview
~~~

For unattended production of both cuts, supply both numbered files to the preview command together. The launcher supplies seeds 4101 and 4102, a score, local speech timing and HTML review pages. To inspect a photographic pass in isolation, run `.\Make-Film.cmd examples/no-vacancy/01.txt --series no-vacancy --episode 1 --seed 4101 --studio --lip-sync native --preview --through frames`. The launcher reuses matching work.

The sequel picks up the cast and key automatically. To cast these exact performers in a different series on this machine, put the following lines at the top of its script. You can change the role names.

~~~text
Actor Rae: no-vacancy-rae@723fb2e8e7fbbdec
Actor Dean: no-vacancy-dean@145dd35453cc1930
~~~

## What happens to a prop

1. The screenwriter gives the object an ID such as `@room_key`. A model name is optional. A returning object starts in its last saved state. A written `Asset`, `Place`, `Holder` or `State` overrides the automatic choice for that beat.
2. [Prop direction](../TakeFive/takefive/prop-direction.md) has a separate, constrained decision for each object and beat. It sends batches of at most six decisions with up to four candidates each. A local Qwen2.5-3B-Instruct pass or the configured remote director can choose from these options. A malformed reply gets one correction. Rules handle an unavailable answer. The remote option shares the scene director's budget. An unmatched description falls back to a simple guide with a visible warning. A misspelled explicit asset or impossible written placement stops with a script error.
3. [Placement](../TakeFive/takefive/placement.py) uses measured extents, named surfaces, shelf heights and docking points. It checks occupied slots and the swept area of a slide. [Continuity](../TakeFive/takefive/prop_tracks.py) records the start and end of each beat. A mug in a tray travels with that tray. An actor's hand is reserved once for the whole assembly.
4. [Blender](../TakeFive/steering/prop_rig.py) appends the required meshes and animates the local copies. The same room and objects survive camera changes. A directed transfer can use a full-body wrist or a separate hand for a detail insert. Ring cases and laptops rotate a lid on the fixed base. Other supported state pairs switch meshes.
5. CPU product views are shared by model revision and physical scale. FLUX photographs use the story ID and appearance as well. Product shots use the staged opening and, for a physical change, the final pose. For a pickup or set-down, the opening also supplies the background for the ending. An insert can use an overhead view with the hand approaching from the side nearest the object. The guide and photographs steer H3. They cannot guarantee exact geometry in the generated pixels.
6. The review page shows the object, model, source, position or holder, action, framing and reference images. A continuity sheet shows both ends of an insert when two photographs drove the action. The checks follow those references through an extended cut. The next episode inherits the verified references. A cut with unchanged inputs can reuse its cached video even when an adjacent line or action changes.

## Checks

The local run passed 209 tests, all 29 deep studio checks and a Blender 5.2.2 library inspection of 100 models, 131 anchors, 32 support surfaces, two docks and six state pairs. The five geometry tests checked 20 furnishings, 216 placement samples, ten grips, three hinges and twelve insert cameras. All 15 structured examples compiled with rule-based staging in story order without a prop warning. Fresh rehearsals from the committed scripts reproduced all 16 shots' directing, blocking, still-image and motion instructions. The four HTML review links resolved, including their linked media.

~~~powershell
.\Check-Studio.cmd --deep
.\runtime\inference-env\Scripts\python.exe -B -m unittest discover -s tests
.\runtime\inference-env\Scripts\python.exe -B tests/check_prop_stage.py
.\Make-Film.cmd examples/sealed-prose.txt --series sealed-prose --episode 1 --seed 4111 --studio --preview --through guides
.\Make-Film.cmd tests/apartment.txt --series prop-contact-test --episode 1 --preview --through guides
.\runtime\inference-env\Scripts\python.exe -B -m takefive.review --costs --compare --prop room_key --sheet Watch/no-vacancy/key.jpg Watch/no-vacancy/01-preview.mp4 Watch/no-vacancy/02-preview.mp4
.\runtime\inference-env\Scripts\python.exe -B -m takefive.review --prop promise --sheet Watch/no-vacancy/ring.jpg Watch/no-vacancy/02-preview.mp4
~~~

The [plain-language example](../TakeFive/examples/sealed-prose.txt) produces an [8.79-second voiced rehearsal](../TakeFive/output/series/sealed-prose/e01/429899b8c1c0edd8/blocking/preview.mp4). Qwen planned the two speaking turns, Mina picking up the sealed envelope next to the phone, and the handoff to Owen. His close-up retains it. A single silent pickup or handoff in an ordinary five-second prose slot now takes three seconds. An explicit hold, an edited duration or a slow action takes priority.

The [apartment regression](../TakeFive/tests/apartment.txt) repeats the earlier [Gemini audit scene](gemini-implementation-diff.md#a-scene-that-exposes-two-missing-behaviors). Ada and Ben now sit opposite each other. The mug and duffel have separate positions on the 75 cm dining table in the [four-second rehearsal](../TakeFive/output/series/prop-contact-test/e01/6c0e3f2c8146c91d/blocking/preview.mp4). Blender checks their bases and the hip-to-seat contacts within 2 mm. Camera rays to the faces and to the two insert subjects catch a wall, ceiling or other obstruction even when projected coordinates look valid. The earlier audit documents the old behavior. Where a bag has already claimed a chair, sofa cushion or end of a bench, a newly seated actor takes another free spot.

## What the two cuts demonstrate

- In the lobby, the wide shot establishes the desk and the reverse angles show the bell. At 10.75 s Rae slides the key toward Dean. He picks it up at 17.25 s and has it in his next shot. The script assigns three objects to the guest ledge and a phone to the lower worktop. The blocking file keeps each in its own space through every camera change.
- In the suite, the first shot begins with Dean holding the same key. It lands to the left of a green velvet case. At 9.71 s the case gets a close-up. At 12.21 s the lid opens, exposing the ring. At 22.79 s the cut returns to Dean. He hears three knocks before he answers.
- The reference photo of the key has the same SHA-256 in both episodes, `cbc17c38b09275cd738ed7ac512950987af132fc6f9bf0e6fc2a4849f1f90ec8`. Both the room change and the ring case changing state are intentional.
- The sequel reuses Rae and Dean. The local voices are `af_bella` and `am_fenrir`. H3 takes the dry recorded lines. The editor places practical sounds and the score separately. No external mouth replacement or burnt-in captions are used.
- All eleven prop choices in the two projects came through the local director with no fallback warning. These include constrained decisions where a script or the preceding episode already fixed a value. Cloud response validation, rejection, budget handling and fallback were tested with simulated replies. No OpenRouter requests were made for this work.

## Changes prompted by viewing the renders

The first lobby render cut away during the pickup, added a face to the back of Dean's head in the wide shot and gave too little visible speech on a short question. The rear-view shot now uses the actor's staged opening and motion without another frontal portrait. The pickup ending uses the opening to match the background. Giving Dean a full question made the performance easier to read. Five of eight motion clips were reused. The earlier renders remain in their local revisions.

The first overhead photograph showed an extra hand touching the case. The image prompt now describes each object relative to its own image and starts from the Blender composition. The nearer hand approaches from the left. The key lies flat for an overhead shot. The sound effect follows its landing. A tighter scripted close-up removed an extra background figure from the final reaction. Comparing the input records before and after that last change identified only shot 8 for new imagery. H3 still added a suit sleeve reaching for the case. Keeping the individual products in the photo pass, then supplying H3 with the combined opening, ending, motion guide and one-hand direction removed it. Only the opening insert changed. The encoded clips for shots 2–8 matched the preceding cut byte for byte. All changes came through the text and production code.

## Picture, speech and continuity

I reviewed the scored soundtracks and sampled frames throughout both final phone exports, including the hands, moving faces and pauses. Both decoded at 720 × 1280, 24 fps with 48 kHz AAC audio. They use the preview setting, which generates at 352 × 640 and delivers a 360 × 640 master before the phone upscale. Frame timestamps, audio matches and the checks for black frames, freezes and unexpected cuts passed.

Seven speaking shots use native FL2VA and three use guided REF2VA. All ten have visible speech movement. The audio match measures how well the exported soundtrack preserves the recorded lines. It does not measure lip sync. The mouth detector tests motion and timing, without verifying each phoneme. In shot 7 of each episode, the highest correlation between mouth opening and audio energy came at an eight-frame delay. The difference from zero delay was small. I checked both visually. Dean closes his lips just before "pay" and Rae articulates "No, Dean" and "empty." The first suite line ends as Dean turns away. Local Whisper heard "Every 09" for "Three oh nine" in the first cut. The room number was audible on playback.

The library preserves staging and reference identity. H3 still varies the key teeth and rings, fingers, apparent scale and background details. The small mug and phone can disappear in wide coverage. The camera checker advised reviewing the lobby pickup. The hand fills more of the frame as the fob rises. The background remains continuous, so I retained that take. The key tip stays close to the counter until the next angle.

## Local rendering costs

| Measure | Episode 1 | Episode 2 |
| --- | ---: | ---: |
| Selected still jobs | 219.24 s | 151.36 s |
| Selected H3 jobs | 744.61 s | 651.43 s |
| Last render to master, including preparation | 611.07 s | 178.35 s |
| Final social export | 7.43 s | 7.02 s |
| GPU energy during final measured stages | 11.430 Wh | 3.585 Wh |
| All recorded development stages | 2,115.59 s | 1,257.47 s |
| Final revision | `125498248d87708d` | `533bb3b2a9be0f77` |

The last runs reused earlier work. The time for selected jobs includes their original generation and overlaps with the other rows. Across all 18 entries in the two episodes' `costs.jsonl` files, including rejected takes and development passes, the measured stages used 3,373.06 seconds (56.22 minutes) and approximately 85.54 Wh of GPU board energy. The peak was 15,900 MiB on a 16 GB RTX 4060 Ti. Those measurements exclude standalone CPU rehearsals and whole-machine electricity consumption. API spend was $0.
