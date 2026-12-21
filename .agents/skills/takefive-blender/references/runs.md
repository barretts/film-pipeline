# Rehearsal and production commands

Use PowerShell in `TakeFive`. Replace the example with the user's file. Pick a unique slug for a test and keep it unchanged between passes. These commands are separate stopping points. Run only the requested stages.

~~~powershell
$script = '..\.agents\skills\takefive-script\assets\last-caller\01.txt'
$py = '.\runtime\inference-env\Scripts\python.exe'
$options = @('--series','last-caller-rehearsal','--episode','1','--seed','4101','--scene-director','--lip-sync','native','--speech-handles','all','--preview','--score')
.\Make-Film.cmd $script @options --through plan
.\Make-Film.cmd $script @options --through guides
~~~

The plan synthesizes voices, measures cuts and writes shot requests. Guides add a CPU Blender render. Use the printed revision, never whichever directory has the newest timestamp. To locate the correct version use the launcher's **Editable files** output. Assign that path to `$revision`.

~~~powershell
& $py -B ..\.agents\skills\takefive-blender\scripts\check_camera.py $revision
~~~

The check verifies the raw guide files and compares each file hash with `motion.json`'s guide **source**. The processed hash can differ after timing adjustments. It checks cut lengths, preflight framing and the difference between each actor's last end and next start in the scene. It reports a gap over 2 cm as a review hint, including possible intentional offscreen moves. Travel within a shot is unrestricted. Projected look dx is horizontal screen displacement, useful for spotting same-direction looks. It cannot certify eye contact. Exit 1 means inspect flagged differences, including compatible reused guides. Exit 2 means the inputs could not be checked.

| File under the revision | Inspect |
| --- | --- |
| `input.txt`, `director.json`, `direction.md` when present | Source, beat IDs, decisions, views, props, saved choices and fallback reasons |
| `scene.json`, `dialogue.json`, `render.json`, `mix.wav` | Actual spoken words, cut sample, edit starts, lengths and audio |
| `blocking.json`, `blocking/stage.blend` | Sets, camera focus, movement, cast marks, hands, props and editable cameras |
| `blocking/timeline.json`, `blocking/storyboard.jpg`, `blocking/preview.mp4` | First, middle and last projections, visual composition and full voiced rehearsal |
| `blocking/guides.json`, `blocking/review.json`, `motion.json` | Guide source, steering list, warnings and eventual motion request |
| `opening-frames.json`, `looks`, `opening-takes.json` | Planned reference inputs and actual opening or ending photos after frames |
| `take-selection.json`, `reuse.json`, `run.json`, `review.html` | Actual selections, costs, cached work, delivery and review after a movie |

## Follow the camera throughout a scene

For new scripts use `Follow Blender: yes` once above the first scene. The header works with the drag-and-drop launcher. For older scripts and prose, use `--follow-blender` on the command line. It applies to this episode only. It enables scene direction, uses the physical staging diagram as the layout reference for people, and supplies the motion clip for every newly generated shot. An explicit command-line request overrides old per-shot `Motion guide: Off` lines. Remove conflicting per-shot Off lines when writing the header. External or disabled `--guide` overrides conflict with this mode. A `--keep` take keeps its original inputs.

Read `blocking/timeline.json` → the shot's `projection` samples → `walls`. Each recognized set feature has left, right, bottom and top frame coordinates, clipped to 0–1. These are projected bounds before people or objects obscure them. Verify occlusion, actual eye contact, wall placement and screen direction visually. A locked camera holds the frame even when people cross it. A track follows the Blender path. The renderer still synthesizes the pixels.

For a stationary camera with actors returning to the starting pose, the strict mode can reuse the opening image as an H3 anchor after the spoken line. This resists a model-generated zoom. Check `motion.json` → `photo_frames`. A walk, changing prop, camera move, changed final pose, manual stage or explicit ending needs its own treatment. Use `End frame: free` for a shot that must finish differently without an endpoint photo. It keeps the movement guide.

## Choose the director

- `--scene-director` alone uses local rules for a screenplay. Leave chosen camera lines open for its coverage choices. The script can request Blender motion on both locked and automatic angles.
- `--studio` enables local Qwen direction, speech handles and installed word alignment. Keep the same settings across passes. For a revision `--reuse-unchanged` reuses compatible saved decisions while reconsidering affected neighbors. For a compatible prior plan use `--scene-director --reuse-direction path\to\director.json`.
- Use remote text direction only when authorized for this task and budget. Remove `--studio`, use `--scene-director --director-model deepseek/deepseek-v4-flash-0731 --director-budget <authorized-USD>` or the supported Qwen alternative. Respect the cumulative limit. Keep credentials out of source and messages. Do not send images or audio for this text pass.
- `Make-Episode.cmd` is the numbered-file launcher. Use `--through guides` for a voiced rehearsal, `--preview` for a quick scored movie and `--score` for production. Its default seed is 4100 plus the episode number. The numbered script sets the episode. `Make-Film.cmd` supports `--through plan`, `--through frames`, `--sample` and explicit episode numbers. For a sequel use the same show and the next number after its predecessor finishes.

## Proceed only when footage is requested

Preserve all options above. Verify generated stills before paying for motion. Use a fresh sheet path. Check the opening, corresponding reverse, movement endpoints and every other beat in groups.

~~~powershell
.\Make-Film.cmd $script @options --through frames
& $py -B ..\.agents\skills\takefive-review\scripts\compare_shots.py $revision arrival message denial --stills --out .\work\review\angles.png
.\Make-Film.cmd $script @options --sample denial
.\Make-Film.cmd $script @options
~~~

The sample is optional and leaves the series pointer alone. The last line runs the entire episode. Remove `--preview` for production. A resolution change needs new performances. Keep native H3 audio with speech handles for settling, trimmed in the edit. A guided shot uses REF2VA. Photo-led stationary dialogue may use FL2VA when installed. On a guide-following scene keep Blender motion explicit even on short lines. `--score` delivers music without captions. `--social` adds titles and captions when requested.

Use [TakeFive Review](../../takefive-review/SKILL.md) on the actual film. Preserve approved output and the exact command, series, seed and revision. The numbered launcher places viewing copies in `Watch/<series>`. A guide or sample is not a published predecessor.

## Correct the earliest faulty stage

- For a camera error edit the numbered script. For finer control save a copy of `blocking.json` and pass `--blocking path\cuts.json`. Preserve shot order, beat IDs, cast and sets. Edited lengths use 24 fps, 18 to 360 frames, and must fit the voice. For manual camera or actor animation, use a copy of `blocking/stage.blend` and `--blend path\stage.blend` with the same cuts. Rehearse and keep the override on every later command.
- For a good opening and wrong motion use `--retake denial=801`. For a faulty photograph use `--restage denial=802`. Keep a chosen value as `Motion seed: 801` or `Opening seed: 802` in that beat. Preserve the rest of the script, model and timing. `--keep answer` or `--keep answer@<revision>` pins a compatible completed take. Do not pin and change the same beat.
- For new speech use `--recording denial-l1=path\to\take.wav` and check the bridge again. Changing duration, spoken text or pose can affect neighboring shots. Outside whole-episode camera mode, use `--guide beat=blender` for a one-beat guide override. External `--guide beat=path.mp4` replaces the source and must be identified explicitly.
- Retry only after identifying a concrete correction. When a stage consistently cannot satisfy the shot, report the failed beat and reason with the evidence. Keep the usable work and clarify what still needs a new stage, model or creative decision.

See [the production CLI](../../../../TakeFive/README.md#choose-what-to-render) and [speech guide](../../../../TakeFive/generation/SPEECH.md).
