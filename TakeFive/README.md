# TakeFive

[Open the local Studio](Open-Studio.cmd) to paste a script, add a sketch, direct an editable film or change a saved cut. [Studio walkthrough](STUDIO.md) · [Write an episode](WRITING.md)

## Produce a vertical series

**From Explorer** — Drop numbered scripts onto [Make-Episode.cmd](Make-Episode.cmd). Choose **1** for a quick movie, **2** for the voiced Blender cut or **3** for full production. To use local AI direction choose **4**, **5** or **6** for the same three stages. Press **W** to watch, **R** to review individual shots or **E** to open the project. The [writing guide](WRITING.md) includes a copyable prompt and revision controls.

**From PowerShell** — The same launcher takes scripts in any order. It uses the folder name as the show name, saves actors under names such as `spare-key-june` and writes phone copies to `Watch\spare-key`.

~~~powershell
.\Make-Episode.cmd .\examples\spare-key\01.txt .\examples\spare-key\02.txt --preview
.\Make-Episode.cmd .\examples\spare-key\03.txt .\examples\spare-key\04.txt --score
~~~

### Stage a recurring object

Start with the [No Vacancy scripts](examples/no-vacancy/). They use the
[Blender library](assets/README.md) for a reception desk, a guest's key
and a hinged ring box. Read [how to place an object](WRITING.md#give-a-prop-a-continuing-role)
to control a shot from the text. Run these from the TakeFive folder.

~~~powershell
.\Make-Episode.cmd examples/no-vacancy/01.txt --studio --lip-sync native --through guides
.\Make-Episode.cmd examples/no-vacancy/01.txt examples/no-vacancy/02.txt --studio --lip-sync native --preview
~~~

In `Watch/no-vacancy`, open the matching HTML page to compare the
Blender layout, product photos, actual takes and continuity. The
[production report](../docs/prop-results.md) links both movies, the
[key](Watch/no-vacancy/key.jpg) and [ring case](Watch/no-vacancy/ring.jpg)
comparisons, checks and measured costs.

### Local studio

Watch [Saturday at Four](Watch/second-slice/01.mp4) and [The Other Order](Watch/second-slice/02.mp4).
The [studio results](../docs/studio-results.md) include the two short
hotel sequels, the prose test, shot players, exact commands and costs.

Run `Check-Studio.cmd` to check the installation. Add `--deep` to verify
the large H3 checkpoints. The [upgrade log](../docs/gemini-evaluation.md)
records the trials and their limitations. Run the following in PowerShell
from TakeFive. The first command rehearses. The second generates the movie.

~~~powershell
.\Make-Episode.cmd examples/second-slice/01.txt --series studio-test --studio --through guides
.\Make-Episode.cmd examples/second-slice/01.txt --series studio-test --studio --preview
~~~

The two [Second Slice scripts](examples/second-slice/) request
`Portraits: all` so Explorer and PowerShell use the same portrait options.
The [prose example](examples/bakery-prose.txt) demonstrates using the saved
performers in another script. See [casting](WRITING.md#reuse-a-face-in-another-story)
for selecting an actor by name or version.

`--studio` selects local scene direction, internal speech handles for all
speaking shots and optional installed Whisper timing. It also accepts a
saved direction file and works with `--score` for production. The supplied
Kokoro scripts require audio.cpp and the Kokoro model. See
[voice setup](WRITING.md#longer-scenes-and-precise-directions). For Piper
alone try `examples/01-last-train.txt`. Use `--scene-director` without a
model for fast deterministic blocking.

The bundled planner runs on CPU. To offload planning, set
`TAKEFIVE_LLAMA_COMPLETION` to a local CUDA llama-completion executable,
`TAKEFIVE_MODEL` to a compatible Qwen GGUF and add `--gpu-layers 99`.
Planning releases the GPU before picture generation. Use the same values for
rehearsal and production. Keep the selected model file in place for replay.
No paid account is needed for the local mode.

### Direct a conversation

Use a blank line for each dramatic beat. Declare the cast and location, then describe who is present and what changes. Leave camera choices open wherever the director should decide. An explicit Camera line locks the shot type. Write `End frame: free` to let the action finish naturally. For a cut at a particular word write `Eli: You held [cut] my hand.` as the last line before a listener or insert. Keep a space on each side of the marker. TakeFive estimates the word boundary by comparing two short local scratch readings with the intact performance. Only the uninterrupted recording goes into the film. Check the rehearsal, especially for replacement voices or unusual pronunciation. A Hold sets a minimum duration and may introduce a pause before the marked line. Mark the final line `(bridge)` to finish it over a silent listener. The production mix continues while the listener's lip-sync track stays silent.

Run from TakeFive in PowerShell. The hotel example replays saved DeepSeek choices without an API key. The second example uses local rules. Remove `--through guides` for a finished episode, or use `--through frames` to check the photographic staging first.

~~~powershell
.\Make-Film.cmd examples/spare-key/01-directed.txt --series spare-key-directed --episode 1 --seed 4101 --lip-sync native --scene-director --reuse-direction examples/spare-key/01-direction.json --through guides
.\Make-Film.cmd examples/01-last-train.txt --series last-train --episode 1 --seed 1812 --lip-sync native --scene-director --preview
~~~

For fresh paid direction replace `--reuse-direction` and its filename with `--director-model deepseek/deepseek-v4-flash-0731 --director-key-file "$HOME\Desktop\second\openrouter.txt" --director-budget 1`. This sends scene text, dialogue, wardrobe, set descriptions and allowed choices. Images, recordings and video stay local. The USD limit includes prior directing receipts under work/camera-notes. A request with uncertain billing keeps its reservation. Check provider usage before reconciling it. The planner allows one correction per run. There is no automatic provider switch.

Read `direction.md` in the output folder for the reason behind each cut. To tweak a decision, save a separate copy of director.json, edit scene_direction.decisions and pass that copy to `--reuse-direction`. For example, try angled instead of shoulder on one dialogue shot. After editing a script, add `--reuse-unchanged` to the same `--scene-director` command. This reads the current completed revision unless you specify `--reuse-direction` as well. This checks adjacent dialogue, actor positions, wardrobe and prop state. Review the list in direction.md. A stable `[beat:name]` survives insertions. A new encounter can invalidate adjacent decisions. For older plans without dependency hashes, replay the original screenplay once and use its new director.json. Or omit all model and reuse options for local rules. Keep the same command options across preview and production to reuse decisions. Use `--speech-handles shot004` for one performance or `--speech-handles all` for every speaking shot. It aims for at least 10 frames of lead and 8 frames of release inside H3 and keeps the original cut length.

To try one local H3 LoRA on a sample, append `--sample shot004 --sample-lora "$HOME\Downloads\MMH3-RealismSlider-V1.safetensors"`. TakeFive stages a hash-named copy in the local model library at strength 0.6. This sample cannot publish over your finished episode. Keep the script, adapter file, direction, voices, seed and resolution fixed when repeating the comparison. Remove both flags for the production cut.

The optional RefMod comparison uses a verified local ComfyUI-MiniMaxH3Mod
0.2.6 installation. Copy the headless node files into the private runtime
with `runtime\inference-env\Scripts\python.exe generation\setup_h3.py --refmod "path\to\ComfyUI-MiniMaxH3Mod"`.
Add `--refmod confession --guide confession=blender` to a single-actor
shot. This uses REF2VA, an in-memory compressed portrait and the same dry
audio. It never trains or saves a mod. Compare first using Make-Film.cmd
with `--sample confession`. No optional node is loaded for ordinary renders.

### Keep one room across cuts

Use `Follow Blender: yes` in the [screenplay header](WRITING.md#make-each-camera-follow-blender) for the whole episode or pass `--follow-blender` on the command line. It uses the measured Blender camera for actor layout and guides every newly rendered shot, including dialogue. The actor's movement and the camera's movement are independent.

Write one location and describe two different walls. Give each actor a fixed side of the counter. Put everyone visible in the wide shot in one paragraph. Start a new paragraph for each reverse. See [the front desk script](examples/spare-key/01-front-desk.txt).

~~~text
View June: Wall only. Brass key rack between amber lamps on the teal wall.
View Eli: Wall only. Blue glass entrance doors across the marble floor.
Camera: wide, tracking two-shot
Eli walks to the front desk. June stands behind the desk and smiles.
End frame: Eli stops with his hands resting on the counter. June smiles across it.
~~~

An optional `End frame:` in any shot enables Blender start and end references for the episode. Other shots use their scripted action. Describe what should be visible at the cut in plain language. TakeFive combines the opening photograph with the last Blender pose. For a sliding prop, the final layout comes first so the prop can leave the original grip. Check the two images under `looks` before spending time on video. Use `--bookends` to enable the same workflow without adding script lines.

~~~powershell
$film = '.\examples\spare-key\01-front-desk.txt'
.\Make-Film.cmd $film --series spare-key-desk --seed 4101 --bookends --through frames
.\Make-Film.cmd $film --series spare-key-desk --seed 4101 --bookends
~~~

For optional paid direction, replace `--bookends` with `--director-model deepseek/deepseek-v4-flash-0731` or `--director-model qwen/qwen3.8-flash`. Set an explicit cumulative `--director-budget` in USD. Set `OPENROUTER_API_KEY` or pass `--director-key-file` with a local key file. Only scene descriptions, names, actions, camera and view notes go to OpenRouter. The model chooses lenses and final poses. Scripted endings take priority. TakeFive caches identical requests in `work/camera-notes`. Reuse the same options when moving from frames to film.

If a shot snaps to a different pose mid-action, try `End frame: free` on that shot. H3 keeps the opening image and any motion guide. The next shot gets its own opening because there is no ending photograph to carry over.

For a revision with the same shot order, framing types, places and visible cast, replace the OpenRouter options with `--reuse-direction path/to/director.json` from the earlier output. This keeps lens choices and pose suggestions offline. Update `End frame:` for any changed action, since the old pose suggestion still applies otherwise.

To adjust one cut, change its action or ending. Use `--restage shot006=1234` for a different opening or `--retake shot006=1234` for different motion. You can still pass a revised scene with `--blend`. Review fine details such as fingers and window reflections in the finished clip.

### Controlling individual episodes

Run from `F:\film-pipeline\TakeFive` in PowerShell. The launcher starts and stops a private ComfyUI process. It uses the installed models. Keep `runtime` and `work` with the project.

~~~powershell
.\Make-Film.cmd .\examples\spare-key\01.txt --series spare-key --episode 1 --preview --seed 4101 --save-actor June=june --save-actor Eli=eli --lip-sync native --score
.\Make-Film.cmd .\examples\spare-key\02.txt --series spare-key --episode 2 --preview --seed 4102 --lip-sync native --score
.\Make-Film.cmd .\examples\spare-key\03.txt --series spare-key --episode 3 --seed 4103 --lip-sync native --score
.\Make-Film.cmd .\examples\spare-key\04.txt --series spare-key --episode 4 --seed 4104 --lip-sync native --score
~~~

[The Guest](films/spare-key/01-the-guest.mp4) and [Something Borrowed](films/spare-key/02-something-borrowed.mp4) use different views of the lobby for June and Eli. [The Last Page](films/spare-key/03-the-last-page.mp4) and [Six Minutes](films/spare-key/04-six-minutes.mp4) continue the story in full-size episodes. All four main files use native H3 dialogue. [Compare the key across all four cuts](films/spare-key/key-continuity.jpg). The [production notes](../docs/production.md) identify the release revisions, render costs and verification steps. Previous editions with a separate mouth pass are in [earlier-musetalk](films/spare-key/earlier-musetalk/). Changing a script creates a new revision under `output`. The release copies under `films` stay intact.

Run the commands in order. The first casts two actors from text and saves them to the library. Each following episode reads the previous episode's last completed revision. It inherits portraits, voices, clothes, locations, camera views, props and story history. The writer supplies the next events. The two short pilots use preview resolution. The last two scripts use the same production workflow at full size.

After writing `05.txt` alongside the other scripts, preview its timing and shots with

~~~powershell
.\Make-Film.cmd .\examples\spare-key\05.txt --series spare-key --episode 5 --seed 4105 --through plan
~~~

Listen to `mix.wav` and check the actor, outfit and props in each shot of `scene.json`. Replace `--through plan` with `--score` for the finished episode.

### Write the script

For prose, start with [Night Desk](examples/night-desk/01.txt). The local Qwen 2.5 3B planner interprets the scene, directs the camera and keeps quoted dialogue. To mark a persistent object, declare it with `Prop ticket: Orange train ticket with one black star.` and write `@ticket` in every action that shows it. In tagged prose, use a blank line between shots and at most one quote per shot. The [second Night Desk script](examples/night-desk/02.txt) shows a transfer.

When two people speak in separate close or medium shots, TakeFive keeps a distinct view of the room for each speaker. For prose, the local director designs a second background and remembers it even if the next episode opens on that speaker. In a screenplay, you can name the background yourself. [The Guest](examples/spare-key/01.txt) uses `View Eli: Reverse angle. Dark teal fluted wall and the curved brass banister of the hotel staircase in soft focus. A warm amber globe sconce.` The next script inherits this direction.

For a screenplay, use UTF-8 text. A blank line ends a shot. A different onscreen speaker automatically starts a new single. Use [01.txt](examples/spare-key/01.txt) and [02.txt](examples/spare-key/02.txt) as templates. This format keeps the exact words and needs no language model.

~~~text
Title: Return Ticket
Cast Nora (Kristin): Silver curls and high cheekbones.
Wardrobe Nora: Plum station uniform.
Cast Owen (Ryan): Black hair and a thin mustache.
Location Hall: Pine ticket counter, green tiles and a brass clock.
Prop ticket: Orange train ticket with one black star.
Holder ticket: Nora
INT. Hall
Camera: close, locked camera
Nora looks at the passenger.
Nora (bridge): This train will take you back ten years.

Owen listens silently.

Camera: insert
The @ticket slides across the counter.
Holder ticket: Owen
~~~

| Script choice | Result |
| --- | --- |
| `INT. Hall` or `EXT. Platform` | Start or revisit a set. `View Nora: ...` describes her background there. Begin the description with `Reverse angle` to show another wall. |
| `Camera: close, slow push in` | Choose `close`, `medium`, `wide` or `insert` and optionally describe the move. Name visible actors and important props in the action. An insert keeps faces out. |
| `Wardrobe Owen: Gray coat` | Change clothing from this point onward. The portrait stays separate. |
| `Holder ticket: Owen` | Write this before the shot that gives Owen possession. A holder can be a person or location. Include `@ticket` in every action where it must appear. |
| `Nora (bridge): ...` | Let the end of the final line in a shot play over the cut. Use `(off)` over a listener or insert and `(radio)` for filtered dialogue. Only visible speech drives lips. |
| `(tight)` | Start dialogue two frames into the shot with a three-frame minimum gap between lines. Use on the first line for a short tail and automatic cuts. A longer `Hold` still applies. |
| `(beat, slow)` or `(quick)` | Delay a line or adjust Piper's speaking rate. Acting notes guide the picture. Supply a recording for an exact delivery. |
| `Pronounce Eli: Ee-lie` | Change pronunciation while keeping the written name in captions. |
| `Hold: 3.2` and `Cue: click`, `Cue: typing` | Set the minimum length in seconds or add a sound. Other cues include `knock`, `door`, `footsteps`, `rain`, `wind`, `static` and `bell`. |

The measured recordings set the final duration. Split a beat that needs more than 15 seconds. The screenplay can exceed 16 shots. For free-form prose, use `--vertical` or `--series` with the paragraph workflow below.

Native H3 dialogue defaults to a fixed camera. To request a move, write `Camera: close, slow push in` or supply a motion guide. To specify a fixed single, use `Camera: close, locked camera` or `Camera: medium, static shot`. “The camera stays still.” in the action works too. Directions after the comma take precedence. The older reference recipe can repeat the opening composition two thirds of the way through an explicitly locked single. A motion guide takes control after the opening frame. For an insert, `locked tripod` adds the camera wording while keeping the prop free to move.

### Choose what to render

| Add to the same command | Result |
| --- | --- |
| `--through plan` | Review `scene.json`, `dialogue.json`, `mix.wav`, `motion.json` and `changes.json` before spending GPU time. |
| `--through guides` | Build the voiced `blocking\preview.mp4`, `blocking\stage.blend` and per-shot guides on CPU. No stills or H3 jobs. |
| `--blocking my-cuts.json` | Use an edited copy of `blocking.json`. Change `frames`, actor positions or poses. Preserve shot IDs, sets and cast. A cut must fit its dialogue. |
| `--blend my-stage.blend` | Use a saved copy of the stage with adjusted cameras or actors and the same cuts. Changed shots use the edited motion guide. |
| `--guide shot003=blender` | Force the generated Blender guide into one shot, including a stationary shot. |
| `--through frames` | Review the cast, sets and shot openings under `looks`. |
| `--sample shot003` | After the stills, perform just that shot against the production mix. Find it under `samples`. The series pointer stays unchanged. |
| `--lip-sync native` | Default for new episodes. H3 follows the timed recording directly. Only `--lip-sync musetalk` runs a second mouth pass. |
| `--recording shot003-l1=voice.mp3` | Use an MP3 or mono 16-bit PCM WAV for one line. Keep the matching transcript in the script. The edit follows the recorded duration. |
| `--guide shot003=movement.mp4` | Use a portrait Blender guide alongside the cast, opening and dry speech. Match the duration from `render.json` at 24 fps. |
| `--restage shot003=57` | Change one opening image seed. |
| `--keep confession` | Reuse the verified take by beat name. Add `@REVISION` to select an earlier completed cut in the same episode. |
| `--turnaround all` | Generate missing side portraits and choose them by projected actor angle. |
| `--actor-view June.left=left.png` | Import a screen-left portrait without editing the actor library by hand. |
| `--framing edits.json` | Apply an edit bound to the selected take's checksum. See [the crop example](WRITING.md#longer-scenes-and-precise-directions). |
| `--retake shot003=57` | Change one motion seed while keeping the opening image. |
| `--preview` | Generate 352 × 640 footage and master it at 360 × 640. Production uses 576 × 1024. |
| `--score` | Export a stereo phone copy with music and no text. Previews upscale to 720 × 1280 and production upscales to 1080 × 1920. |
| `--social` | Include titles and burned captions on the scored phone copy. |

A full run saves `film.mp4` at 24 fps with 48 kHz sound. Both phone options print the path to `exports\<version>\episode.mp4`. The captioned version also saves `captions.srt`. See the [speech setup and mouth timing guide](generation/SPEECH.md) for `--lip-sync` options.

The normal run makes the Blender preview automatically. A walk, requested camera move or edited guide uses REF2VA with the guide, reference photos and recorded performance. A stationary speaking shot uses FL2VA with the staged first frame and the same audio path on this installation. Check the final motion and lip timing in the movie. To adjust staging, edit a **copy** of the source file and add the appropriate option above to the same command.

### Reproduce Night Desk

The two prose scripts use the June and Eli actors saved by the first Make-Film command above. The first command keeps the original walking performance by selecting a [saved Blender guide](examples/night-desk/nora-walk.mp4). Leave off the final `--guide` option for a fresh walk from the automatic Blender stage. The second script brings the performers back without a casting option. It assigns one recurring envelope to three shots. The final option on episode two selects Nora's alternate take on “I know that seal.” Omit it for the original performance.

~~~powershell
.\Make-Film.cmd .\examples\night-desk\01.txt --series night-desk --preview --seed 7180 --cast Nora=june --cast Leon=eli --score --guide shot001=.\examples\night-desk\nora-walk.mp4
.\Make-Film.cmd .\examples\night-desk\02.txt --series night-desk --episode 2 --preview --seed 7181 --score --retake shot002=718102
~~~

The everyday Make-Episode launcher creates its own library names, such as `spare-key-june` and `spare-key-eli`. A new show can start with plain text and no casting options. To recast someone, use the saved actor ID from `--list-actors`.

### Cast a returning actor or extend a cut

~~~powershell
.\Make-Film.cmd --list-actors
.\Make-Film.cmd --series spare-key --episode 1 --save-actor June=june
.\Make-Steering-Video.cmd .\examples\continuity\counter.json
.\Make-Film.cmd .\examples\continuity\last-train.txt --series last-train --preview --shots 1 --cast Iris=june@33eac10af8297b79 --seed 6601 --lip-sync musetalk --guide shot001=.\output\steering\counter\draft.mp4
~~~

`--cast Iris=june` selects the current actor for a new role. To pin a version, use the exact ID printed by `--list-actors`, such as `--cast Iris=june@33eac10af8297b79`. Only identity and default voice travel to a new film. `--voice Iris=Ryan` overrides the voice independently. The installed English voices are Kristin and Ryan.

Increment `--episode` for the next episode. To **append** a scene to the same edit, point `--extend` at a completed revision and keep the same preview or production size. Save the original path for later edits of the new scene.
The join blends up to 20 ms of quiet room tone. It leaves speech, loud
effects, shot lengths and the original picture clips intact. See
`room_tone_blend_samples` in `extension.json` for the actual overlap.

~~~powershell
.\Make-Film.cmd .\examples\continuity\booking-hall.txt --series return-ticket --preview --seed 5301 --lip-sync musetalk
$folder = '.\output\series\return-ticket\e01'
$original = Join-Path $folder (Get-Content -Raw "$folder\current.json" | ConvertFrom-Json).version
.\Make-Film.cmd .\examples\continuity\platform.txt --series return-ticket --preview --extend $original --seed 5302 --lip-sync musetalk
~~~

### Verify or resume

After an interruption, run the same command with the same seed, input and options. For revisions, edit the source script and run again. `changes.json` predicts affected shots. `reuse.json` records actual selections. `extension.json` lists retained shots. `costs.jsonl` records GPU stage time, board energy and peak memory when available.

~~~powershell
$folder = '.\output\series\spare-key\e02'
$revision = Join-Path $folder (Get-Content -Raw "$folder\current.json" | ConvertFrom-Json).version
.\runtime\inference-env\Scripts\python.exe -B -m takefive.review $revision
.\runtime\sync\python.exe -I -B .\generation\review_sync.py $revision
.\runtime\sync\python.exe -I -B .\generation\review_camera.py $revision
~~~

For a new export from a completed edit, run `.\Make-Film.cmd $revision --score` or `.\Make-Film.cmd $revision --social`. This skips generation and keeps the series pointer unchanged.

Use two Watch movies in story order to verify a sequel. Keep each HTML
link beside its movie. The checker identifies the linked revision and
matches both movie files against its export receipt. You can also use
revision folders or the original exports. For the first two Second Slice
episodes, check the cast, voices and room and see the envelope in both edits.

~~~powershell
.\runtime\inference-env\Scripts\python.exe -B -m takefive.review --compare --prop invitation --sheet .\invitation.jpg Watch/second-slice/01.mp4 Watch/second-slice/02.mp4
~~~

The comparison lists reused and new images supplied to the opening frames.
Watch for drift in the movie even when the inputs match. With two revisions
of one episode, the same command without the prop and sheet options reports
unchanged, renumbered, changed, added and removed shots by beat and encoded
picture checksum.

Pass an exported `episode.mp4` to `takefive.review` to check that file with its receipts. It decodes the picture, checks every presentation timestamp against the 24 fps edit and compares recorded dialogue at the planned sample positions. Review the mouths, acting, backgrounds and hands visually. The camera estimate can include motion by the actor.

For locked shots, `review_camera.py` checks the image scale and both upper corners. It prints `inspect` for a scale change over 10% or sustained corner changes. `peak_frame` is the zero-based frame in that shot with the largest sampled corner change. Check that frame against the opening. A passing hand or a light change can also trigger the check.

Add `--costs` to the review command for a production estimate. `selected_job_seconds` sums the original still, motion and speech jobs behind the selected shots, even after a cache hit. It excludes model startup, discarded takes and shots retained from an earlier edit. Missing job times show up as `null`. The run figures cover the GPU stages of the completed revision, including cache checks and any retries during those stages. Earlier samples and preflight runs have their own entries in `costs.jsonl`. Board energy covers the whole GPU. The export time is separate.

## Make a landscape film from a paragraph

Drag a plain English UTF-8 `.txt` story onto **Make-Film.cmd**, or double-click it and paste a paragraph. Give characters distinct names and put exact spoken lines in double quotation marks. A silent story works too. From PowerShell you can run the snow example like this.

```powershell
.\Make-Film.cmd .\examples\snow.txt
```

The local Qwen planner casts the film and chooses the camera setups. Piper synthesizes the lines. FLUX generates the cast photographs, sets and opening frames from scratch. MiniMax H3 animates each shot with its own dry voice guide. The editor cuts those shots over one continuous soundtrack, including offscreen speech. Each stage runs automatically on this installation. Once the models are installed, the render uses the local machine and loopback ComfyUI.

Find the finished `film.mp4` and contact sheet in the folder printed by the launcher under `output\text-films`. The exact story, shot directions, voices, timings, generated references and take decisions are saved alongside them. A second launch verifies and reuses the completed MP4. An interrupted render can reuse completed images and video takes.

The default is five shots for a short brief. More quoted turns can increase that count. You can set a global seed, shot count and visual style.

```powershell
.\Make-Film.cmd "D:\Stories\Last ferry.txt" --seed 17 --shots 6 --style "Grainy 1970s color film under overcast light"
```

An unstructured brief supports 1–16 shots and up to one new speaking turn per shot. For a longer vertical story use [one paragraph per shot](WRITING.md#longer-scenes-and-precise-directions) or a screenplay. There are two bundled English voices. Most requested takes last five seconds. A long line can extend its shot. An across-cut delivery can continue into the next picture. A fixed local check can order one extra take for a black picture, a freeze or a possible internal cut. Character identity, the meaning of an action and the accuracy of lip movement still need to be judged by watching the result.

## Generate one steered shot with OpenRouter

This opt-in command uses GPT-6 Luna to cast and block the script, renders the complete editable Blender draft on CPU, and sends the selected shot's moving color guide to HeyGen Video. Run it from the TakeFive folder. Set `OPENROUTER_API_KEY` or pass `--env-file` with the path to your existing key file.

```powershell
.\Make-OpenRouter-Shot.cmd .\examples\snow.txt --shots 7 --shot shot05 --temporary-link
```

HeyGen requires an HTTPS video reference. With `cloudflared` installed, `--temporary-link` serves the single guide at a random path for the duration of the render. The process closes the link on exit. For your own storage, run with `--prepare-only`, host the printed guide and rerun with `--reference-url` and its address. The command checks the hosted bytes before submitting a job.

The full draft is in `output\openrouter\snow\draft.mp4`. The selected shot directory contains the provider original in `render.mp4`, the exact 24 fps cut in `edit.mp4`, and a synchronized `comparison.mp4` with Blender on the left. The edit keeps native audio aligned to the first visible frame. The receipt records the prompt, reference checksum, job ID, and reported usage. The same command reuses a finished shot or resumes an accepted job. Changing the script, guide, prompt, seed, resolution or model can create a new paid take. The local film editor handles dialogue across cuts.

Pass an edited plan JSON instead of the script to reuse cast and blocking, or pass the directory of an already rendered Blender take. Choose a different shot with `--shot`, and use `--out` to select the project output directory.

## Directed reference films

The dispatch-office and earlier snow productions used individually prepared shot directions and references. Their launchers replay those productions.

**[Watch the 28-second LTX film](films/dispatch-office.mp4)** · [Five-shot contact sheet](films/dispatch-office-board.jpg) · [Blender staging draft](films/office/film.mp4) · [Source paragraph](examples/dispatch.txt) · [Editable Blender scene](films/office/scene.blend)

**[Watch the 28-second MiniMax H3 film](films/dispatch-office-h3.mp4)** · [H3 contact sheet](films/dispatch-office-h3-board.jpg) · [H3 shot directions](generation/h3-office.json)

[Seven-shot snow screenplay](films/signal-in-the-snow/scene.json) · [Directed snow launcher](Generate-Snow.cmd)

To reproduce either cut, see the local generation instructions for CPU preparation and GPU rendering. [LTX workflow](generation/README.md) · [MiniMax H3 workflow](generation/README.md#generate-the-minimax-h3-version)

## Render the original Blender scene

For the original dispatch-office staging, run this command from PowerShell in the TakeFive folder. The `Render.cmd` text-file shortcut now uses the same filmmaker as `Make-Film.cmd`.

```powershell
python film.py render examples\dispatch.txt --reuse films\office --out output
```

Write one employee arriving, speaking with a seated manager, then leaving. Give each character one quoted speaking turn, employee first. You can change why they meet, their lines, their names, wardrobe and door color. If you omit the lines, the local planner drafts them. The renderer currently provides one set, two character rigs and five camera setups. A different location, third character or new action needs additional staging in Blender.

Completed renders print the path to the MP4 and keep the edit in a versioned output folder. For an independent render from the paragraph, omit `--reuse` and add `--fresh` to redraw all five shots. For an exact replay of a particular performance, use the saved bundle.

## What happens at the cuts

| Time in the sample | Picture | Sound and performance |
| --- | --- | --- |
| 0–5 s | Eli enters through the blue depot door. Mara is behind the desk. | Footsteps and indoor room tone. |
| 5–10 s | Close on Eli. | He asks where to send a waiting driver. |
| 10–18 s | Cut to Mara listening, then replying. | The last 0.95 seconds of Eli's question play over her reaction. After a 0.55-second beat, her mouth follows her reply. |
| 18–23 s | The wide shot returns. Eli turns and leaves. | Mara stays seated as Eli heads through the same door. |
| 23–28 s | Exterior. Eli is already walking away. | His walk cycle continues across the cut as indoor sound gives way to the street. |

The Blender scene contains both sides of the doorway, one instance of each character and five camera markers. The actors have a continuous 24 fps timeline. A camera cut changes the view while the same performance and 48 kHz sound mix continue.

## Direct a revision

Edit a copy of the source paragraph or copy `films\office\scene.json` to `my-scene.json` and change exact values. Then render against the take you want to revise.

```powershell
Copy-Item films\office\scene.json my-scene.json
# Edit my-scene.json in your text editor, then run
python film.py render my-scene.json --reuse films\office --out output
```

| Control | Effect |
| --- | --- |
| `cast.employee` and `cast.manager` | Each entry holds the name, spoken line, voice model and coat color. For an extra Piper voice, put its ONNX and companion JSON in `runtime\voices`. |
| `door` and `coat` | Choose rust, teal, navy, olive, ochre, plum, blue or cream. |
| `shots[].lens` and `shots[].seconds` | Set lens focal length in millimeters and minimum shot duration in seconds. Longer lines extend the speaking shots automatically. |
| `bridge` and `reply_beat` | Set how much of the employee's line carries onto the manager's shot and the pause before her reply, in seconds. Very short questions use a proportionally shorter bridge. |
| `exit_crossing` | Set where the employee crosses the threshold, as a fraction of the departure shot. |
| `--width` | Change the output resolution. The default width of 1280 gives a 1280 × 720 picture. |

The [Bay five revision](films/bay-five/film.mp4) changes a single word in the paragraph. Only the manager's voice and picture take changed. Both versions include the original prose, scene directions, animated Blender file, individual camera clips, first/middle/last frames, voice recordings, mouth cues, timing and mixed audio.

## Replay the edit or replace a take

```powershell
python film.py assemble films\office output\replay.mp4
```

This uses the five saved camera clips and `mix.wav`. On the tested FFmpeg installation the rebuilt MP4 was byte-identical to the original. Use this operation to preserve the exact take, including each speaker's delivery. Regenerating speech or rerendering on different graphics drivers can change the result.

To use a hand-edited or locally generated picture, put one or more MP4s named `arrival`, `employee`, `manager`, `departure` or `street` in a folder. Each must cover at least its shot's duration. For example, with a replacement `takes\manager.mp4` run

```powershell
python film.py finish films\office --takes takes --out output\finished
```

The editor conforms the replacement to the saved framing and frame rate, checks the length, then lays it under the original sound mix. Point `--reuse` at this finished bundle to retain an approved replacement while revising other shots. `employee-camera.wav` and `manager-camera.wav` contain only the on-camera speaker for that shot. The manager's file starts with silence while the employee finishes his question off camera.

## Local requirements

The supplied runtime includes the Qwen2.5-3B-Instruct GGUF planner and CPU llama.cpp runner, Piper with the Ryan and Kristin voices, and Rhubarb with its English recognition data. No account, network access or background model server is needed for the animated film. The runtime is approximately 2.4 GB. Its files travel with the project.

The verified Windows setup used Python 3.13.15, NumPy 2.5.4, Pillow 13.0.0, Blender 5.2.2 and FFmpeg/FFprobe 8.0.1. The command uses the system Blender and FFmpeg. Install the Python packages in `requirements.txt` if using a new Python environment. `TAKEFIVE_BLENDER`, `TAKEFIVE_FFMPEG` and `TAKEFIVE_FFPROBE` can point to specific executables. `TAKEFIVE_WORK` can point to a different writable cache folder. If restoring a copy that lacks the bundled runtime, `python setup_runtime.py --help` lists the local tool directories and model files to supply.

The text planner, voice models and lip analysis come from their respective upstream projects. Their published model cards and license terms apply to their files. [Qwen](https://huggingface.co/Qwen/Qwen2.5-3B-Instruct-GGUF) · [llama.cpp](https://github.com/ggml-org/llama.cpp) · [Piper](https://github.com/rhasspy/piper) · [Ryan voice](https://huggingface.co/rhasspy/piper-voices/tree/main/en/en_US/ryan/medium) · [Kristin voice](https://huggingface.co/rhasspy/piper-voices/tree/main/en/en_US/kristin/medium) · [Rhubarb](https://github.com/DanielSWolf/rhubarb-lip-sync)

## Model-generated footage

The project includes a local FLUX.2 klein and LTX-2.3 FP8 generation workflow for the same five shots. CPU preparation builds the control videos, speech tracks, shot prompts and ComfyUI graphs. An explicit render generates the reference images and motion and puts the result into the existing sound edit. Start with the manager's reply when the GPU is free. [Generation instructions](generation/README.md) · [GPU launcher](Generate-Realistic.cmd)
