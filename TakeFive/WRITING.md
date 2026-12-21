# Write an episode

**For an editable production**, double-click [Open-Studio.cmd](Open-Studio.cmd), choose **New story** and paste the scene. [The Studio guide](STUDIO.md) covers an optional hand-drawn plan, cast, voice, Blender and shot controls. The file-drop launcher below remains available for older shows.

Save a plain UTF-8 text file as `01.txt` in a folder named for your show. Drag the file onto [Make-Episode.cmd](Make-Episode.cmd) or double-click the launcher and choose the file. Use a new folder name for a new story. Keep sequels in the same folder, numbered `02.txt`, `03.txt` and so on.

| Choose | What you get under `TakeFive\Watch\your-show` |
| --- | --- |
| **1** or Enter | A quick movie with dialogue and music in `01-preview.mp4` |
| **2** | A voiced Blender rehearsal in `01-blender.mp4`. Check the cuts, pace and camera moves here before spending GPU time. |
| **3** | A production movie in `01.mp4`. This renders larger shots and takes longer. |
| **4** | A quick movie with the local AI director, speech handles and installed word timing. The model can take several minutes on a CPU. |
| **5** | A voiced Blender rehearsal with the same local AI director and timing. |
| **6** | A full-size production movie with the same local AI director and timing. |

Press **W** at the end to watch, **R** to review individual shots, **E** to open the editable project or Enter to close. Finish a quick or production movie before making its sequel. You can select several numbered scripts together for a movie run. The launcher sorts them. To revise a script, save your changes and run it again. TakeFive reuses matching shots and saves replaced movies under `Earlier`. If a story change affects later episodes, run those scripts again in order.

## Make each camera follow Blender

Put `Follow Blender: yes` once in the header of a new screenplay, above the first scene. Drag the script onto `Make-Episode.cmd` as usual. Try the [two-person example](../.agents/skills/takefive-script/assets/last-caller/01.txt). It starts with both people moving, cuts over each shoulder, and lets one sentence finish on the listener.

~~~text
Title: The Deposit
Follow Blender: yes
Cast Mara (Kristin): Dark curls tied back.
Wardrobe Mara: A yellow chef jacket.
Cast Cal (Ryan): Dark hair going silver.
Wardrobe Cal: A navy shirt.
Location Bakery: A marble island between a window wall and shelves of mixing bowls.
Kit Bakery: kitchen

INT. Bakery
[beat:across]
Mara faces Cal across the island. Cal looks at her.

[beat:deposit]
Camera: shoulder over Cal, locked tripod
Mara holds his gaze.
Mara: You paid the deposit?

[beat:answer]
Camera: shoulder over Mara, locked tripod
Cal looks at her.
Cal: Your sister did.
~~~

This turns on scene direction. For new actor shots TakeFive uses the Blender view as the first layout reference and works out who is on which side from the camera projection. It checks which built-in windows, shelves, cupboards, key wall or glass entry fall in that camera's view. It sends the rehearsal motion to H3, including on dialogue retries. People can walk, turn or sit. A tripod keeps the camera fixed while they move. Ask for a tracking shot or a push when you want the camera to move too.

For an existing script, add `--follow-blender` to the command. This overrides earlier `Motion guide: Off` script notes for this run. For the header version remove any conflicting Off notes. Leave out external or disabled `--guide` overrides. Pinned `--keep` takes retain their original performance. Without the new mode the original per-shot choices remain available.

With a stationary camera, TakeFive can reuse the opening photo at the end when Blender shows the actors returning to their starting pose. This helps keep the speaker and the listener's shoulder in the picture. Walking, turning to a different final angle, moving an object and tracking shots remain free to finish elsewhere. A written ending takes priority. Use `End frame: free` if a performance should finish in a different pose without a second photo.

The guide constrains the shot. The model still generates hands, gaze, framing and surfaces. Pick a short rehearsal, then check the generated photos and the actual moving shot. The [shot comparison skill](../.agents/skills/takefive-review/SKILL.md) shows how to compare the correct revision at matching times. Correct the earliest stage where the room or performance diverged, keeping the other good shots.

## First cut to revision

Each viewing copy has a matching HTML page. Open `01-blender.html` to
check the voiced rehearsal, `01-preview.html` for the quick movie or
`01.html` for production. Pressing **R** opens the version you just made.

1. Start with [a short script](examples/spare-key/01-directed.txt) or copy the
   structure of [a one-minute scene](examples/second-slice/01.txt). Use one
   speaker per visible talking shot. For a reaction, show the listener and
   put `(off)` after the speaker's name.
2. Drop the file and choose **5** to hear the locally directed Blender
   rehearsal. Change the script if necessary. Choose **4** to see the
   generated actors, then **6** for production. Keep the same script and
   local model between passes to reuse the director's choices. Larger
   videos need new motion takes and performances can vary.
3. Check the rhythm and screen direction. At the end of a movie press
   **R**. The page shows each shot, its recording and the selected take.
   A timing flag is a reason to play the line. A nod or a face turning
   away can throw off the automatic check.
4. Change the script and run again. Choices **4–6** reuse compatible
   decisions from the last completed local or saved direction for that
   episode. They replan changed beats and affected neighbors. Rehearsals
   alone do not replace the completed movie. In PowerShell add
   `--reuse-unchanged` to `--studio` for this behavior. Use `--studio`
   by itself to plan from the script without the previous cut.
   Give important moments stable names such as `[beat:confession]`. Use
   `--keep confession` for the current take or copy the exact revision
   option from the review. A different line, recording, size or duration
   needs its own performance.
5. If a good photograph moves badly, put `Motion seed: 801` in that
   paragraph. If the opening photograph itself is wrong, use
   `Opening seed: 802` instead. The review page suggests fresh numbers
   for each shot. Edit your original text file and drop it again.
   Changing a shared pose or an ongoing line can affect the next shot.

### Keep a shot choice in the script

Here is the returning key from [So Am I](examples/spare-key/06.txt).
The camera description and action match the previous episode. The
opening seed repeats the photographic setup. The sound can change.

~~~text
[beat:steps]
Motion guide: Blender
Opening seed: 3520274338
Motion seed: 1144810681
Camera: insert, tight on the brass lock, still
The brass @key hangs from the lock in the walnut door. The scarlet diamond fob sways.
Cue: footsteps
Hold: 2.1
End frame: same
~~~

These production notes are optional. `Motion guide: Blender` sends
the rehearsal movement to H3 for that shot. `Motion guide: Off` keeps
the Blender framing and lets H3 animate directly from the photograph and
dry recording. Try this if a short reply seems early or stiff. Leave the
line out to let TakeFive choose.

For a stationary object insert, `End frame: same` guides the final frame
with the opening photograph. With a locked camera and more than three
seconds to fill, TakeFive also shows H3 the same photo about once a second.
This helps keep a sealed letter closed. H3 still generates the action.
Watch the whole shot for unexpected movement. A large change from the
photograph triggers one more attempt. Use `End frame: free` for a handoff
or a turn of the key that should end in a different position.

To repeat an insert in another episode, keep the same prop ID, action,
camera wording and opening seed. The [first](examples/second-slice/01.txt)
and [second](examples/second-slice/02.txt) bakery scripts do this with
`@invitation` while Mara says different words offscreen.

A seed is a repeatable choice with the same inputs. Changing the
camera, script, subject or model can change the result. The object ID
supplies the reference across appearances.

To audition a different choice once, use `--retake steps=801` for motion
or `--restage steps=802` for the opening. A command-line value overrides
its matching script line. A pinned take keeps its own production choices.
For an external guide, pass `--guide steps=path-to-a-portrait-video.mp4`
at the command line. External video paths stay outside the script.

## A brief for a writer

Copy these instructions and add your story idea and the ending of the previous episode. See [Night Desk](examples/night-desk/01.txt) and [the envelope handoff](examples/night-desk/02.txt) for complete examples.

~~~text
Write an English vertical soap opera episode. Return plain text only.
Start with a revelation. Finish with a question or a decision that changes
what the audience thinks happened. Give each speaker a different motive.

Give each important recurring object a short stable ID. Put a line at the
top for each new object, for example
Prop room_key: A brass hotel key on a diamond-shaped red leather fob.
Use @room_key in every action where it must be seen. Never speak the ID.
Keep existing IDs and character and place names exactly as written.

Write one short opening paragraph naming the setting, cast and clothes.
Separate the following shots with blank lines. Give each shot one visible
action and at most one spoken turn in double quotes. Name the speaker.
For a handoff, show the first character holding the object, cut, then name
the new holder and the same @ID. Keep speaking faces in view.

Use four or five shots for a short test. Ask for one tracking shot if
someone walks. Use a locked camera on intimate dialogue. Leave out shot
numbers, headings, time codes, commentary and Markdown.
~~~

An example of two cuts in prose

~~~text
Prop room_key: A brass hotel key on a diamond-shaped red leather fob.

Inside the hotel lobby at dawn, Mara wears a blue suit. Theo wears a gray coat.

In a medium shot Mara holds the @room_key below her chin. Mara says, "She came back for this."

In close-up Theo takes the @room_key. Theo asks, "Then why is her room still locked from the inside?"
~~~

The local Qwen planner interprets the scene. It can infer ordinary objects. **Tag every appearance of a story-critical object** to control exactly which shots get its reference. Reuse the ID in later episodes. Omit the declaration after the first episode. A misspelled ID stops before image generation. A matching reference helps keep the color and silhouette, but fingers, fine details and exact placement can vary. Check the handoff in the movie.

The [bakery prose example](examples/bakery-prose.txt) uses two saved
actors from Second Slice. Make the first episode or remove both Actor
lines to try new faces. Write “An insert shows only the sealed blue @invitation lying
flat on the marble” in its own paragraph to keep faces out of the shot.
A quoted line on an explicit insert plays offscreen. Use “in close-up” to
keep the local director from widening an important reaction.

For a silent insert of one object at rest, the scene director can turn
the prose planner's shortest slot into a two-second close-up. It keeps
the camera still and uses the opening picture again at the end. Describe the
object's posture separately from the lens. A note can lie flat with the
camera looking diagonally across the desk. A written camera move takes priority.
In a screenplay, use `Hold: 5` to keep the picture up for at least five
seconds. A line that runs across a cut gets enough time to finish.

## Longer scenes and precise directions

Short lines now get a natural pause based on the recorded speech. Use
`Hold: 3.5` for a deliberate minimum or `(beat)` for hesitation. Imported
recordings lose extended silence at their edges. To give H3 more time for
the mouth to settle, add `--speech-handles confession`. Those extra frames
are removed from the edit. Use `--classic-timing` for earlier Piper cuts.

Kristin and Ryan remain the default local Piper voices. With audio.cpp
and Kokoro installed, write `Cast Maya (af_heart): Dark curls.` or pass
`--voice Maya=af_heart`. Other English choices include am_michael, am_echo,
bf_emma and bm_george. The voice stays with the role and saved actor.
Slow and quick control pace. Softly and urgently make smaller changes
to Kokoro speed. This is a bank of preset voices.

The launcher looks for Unsloth's local audio.cpp and the Kokoro 82M Q8_0
GGUF under HF_HOME. Override these with TAKEFIVE_AUDIOCPP (server executable)
and TAKEFIVE_KOKORO (model file). The server uses CPU and closes after
synthesis. No recordings or screenplay text leave the workstation for speech.

Optional `--align-words` uses a separate CPU Whisper process to align the
written words to the recording for [cut] and caption timing. The recording
stays continuous. If a word cannot be aligned, TakeFive compares scratch
readings of the two phrases. Check cut_method in dialogue.json.
On this workstation the dependencies are installed in runtime/whisper.
To recreate them, run from TakeFive

~~~powershell
uv pip install --python runtime/inference-env/Scripts/python.exe --target runtime/whisper --no-deps openai-whisper==20250625 numba==0.61.2 llvmlite==0.44.0 more-itertools==10.7.0 tiktoken==0.11.0 numpy==2.2.6
~~~

Place the official Whisper base.en.pt in runtime/whisper. Its SHA-256 is
checked before loading. Optional `--quiet-guide` turns off proxy speech
animation while keeping the dry recording. `--guided-quality detail` tests
six sampler steps for guided dialogue. `--engine batch` groups jobs by
model while keeping the edit in screenplay order. Use `--engine safe` for
the original low memory configuration.

Optional beat names keep selected shots easy to find after an insertion. Put
`[beat:confession]` on its own line immediately before the action or dialogue.
Use a different name for each beat. Untagged beats use the location, visible
cast, action and words, so name repeated or frequently rewritten beats.
You can still use shot numbers. For example, add `--retake confession=5002`
or `--recording confession-l1=take.wav` to your episode command.

For a dialogue angle you want to keep, name the person nearest the camera.
Try this after declaring Mara and Cal and entering the bakery.

~~~text
[beat:promise]
Camera: shoulder over Cal, locked tripod
Mara holds his gaze. Her smile fades.
Mara: You promised me a wedding.
~~~

Cal faces away in the foreground. Only Mara receives a mouth animation
and a dry speech track. For a view of both faces, write a separate silent
action naming both people. Put a prop close-up in its own insert. Check
the Blender cut for clearance. If the shoulder would block the speaker,
TakeFive can switch to an angled single and show the reason in the review.

Write an ending in ordinary language, such as `End frame: Cal lowers his eyes.`
TakeFive uses the opening photograph for identity and the last Blender frame
for position. Leave out image numbers. Older scripts that explicitly name
image 1 or image 2 supply their own complete prompt. Use `End frame: free`
to let motion play out from the opening alone.

Use `Camera: insert, locked tripod, angled down from one side` for a fixed
view of a prop. Show its height and which edge faces the actor. In dialogue,
move the camera off the actor's eyeline and give it a slight upward or
downward tilt. Keep the horizon level.
The word `tripod` requests the stronger camera hold on inserts and wide
shots. Motion can still vary. Review the actual clip before accepting it.

For a crop without changing a performance, pass `--framing edits.json`.
Use the selected video_sha256 from reuse.json as for_take. The crop values
are left, top, width and height as fractions of the original picture.

~~~json
{"confession":{"for_take":"replace with the 64-character hash","crop":[0.05,0.05,0.9,0.9]}}
~~~

To revise the current directed episode, add `--reuse-unchanged` to the
same `--scene-director` or `--studio` command. For a different saved plan use
`--scene-director --reuse-direction path/to/director.json --reuse-unchanged`.
Adjacent shots can be redirected if the interaction changes. Existing
version 1 direction files retain their original seed order for exact replay.

For a longer episode, keep the same paragraph format. Give each speaking shot one quoted turn. Tagged prose can also include silent actions in their own paragraphs. Over 16 shots the local planner works in batches of ten, with one cast and one continuous edit. An unstructured paragraph is limited to 16 shots. Check the timing in the Blender rehearsal. Use a numbered screenplay when exact wording, camera cuts and timing matter.

Use the [screenplay format](README.md#write-the-script) for multiple lines per shot, precise holds or dialogue over a cut. You can give that format and the [minute-long example](examples/spare-key/03.txt) to a writing model. In a screenplay, put `Holder room_key: Theo` on a separate line **before** the first shot where Theo has it. Keep the same ID in the action. The launcher handles both formats.

If a run stops, read the named shot and reason in the window. Fix a typo or simplify that shot in the text, then rerun the same file. The last good movie stays available. [Advanced controls](README.md#choose-what-to-render) let you keep a particular performance, replace one recording or change a single camera.

## Reuse a face in another story

Make a preview or production movie to save its actors. Open the matching
review page in Watch and expand **Cast someone in a new show**. Copy one
line for each performer into the header of a new script. Change the role
name and give the role a new costume. Wardrobe and rooms stay with the show.
Regular sequels inherit the cast automatically.

After Saturday at Four, this screenplay casts Mara as a new character.

~~~text
Actor Eva: second-slice-mara
Wardrobe Eva: A dove gray suit and a silver lapel pin.
Location Office: A quiet law office at dawn.

INT. Office
Eva studies the door.
Eva: If he asks, you never saw me.
~~~

Use `Actor Eva` in place of a `Cast Eva` description. This loads the face,
voice and saved camera angles. The review includes an `@version` suffix
to keep the same face and voice. The shorter ID above selects the
latest saved version. In prose, put the Actor lines above the opening
paragraph and describe the new costumes in that paragraph. Use
`Make-Film.cmd --list-actors` to see current IDs. The command-line option
`--cast Eva=second-slice-mara` overrides the script selection.

For new faces put `Portraits: all` at the top of a script to generate two
extra views wherever they are missing. For selected people use
`Portraits: Mara, Cal`. The equivalent options are `--turnaround all` or
`--turnaround Mara --turnaround Cal`. These photos add work on the first run.
Blender's projected head angle selects a view. Review the three faces on
the shot page. If you have a preferred photograph, use
`--actor-view Mara.left=portrait.png`. Left means her nose points toward
the left edge of the picture. The image must be a single PNG. Keep the
same options on revisions of this episode. The next episode inherits the
saved images automatically.

## Review an episode

Open the matching HTML file beside a finished MP4 in `Watch`.
For example, `05-preview.html` links to the review of `05-preview.mp4`.
Play any shot with its soundtrack. Click the speaker's name for the
isolated voice. Compare the rehearsal, opening photograph and individual
takes before choosing which beat to change. An amber mark calls for a
closer look. Watch the whole cut with sound even if there are no flags.
Keep the project folder in place for the local links. The MP4 works alone.

If a bright patch flashes inside a speaker's mouth, the studio can try
the opening photo and voice alone on its second take. This applies to
a stationary solo speaker with an automatic Blender guide. Your own
guide, blocking edits, prop work and camera moves take priority. The
shot review identifies the chosen take and shows how to repeat it.

If a new render fails verification, the next episode still starts from
the last successful revision. Rerun the same command to use cached work.

## Give a prop a continuing role

For the easiest start, give a story object a short ID, describe it once,
and mention the ID when the camera should see it. Here is a complete
scene you can try.

~~~text
Cast Mina (af_bella): A woman with short black hair.
Location Lobby: A hotel reception desk at dusk.
Prop token: A brass hotel key with a red leather fob.
Prop coffee: A turquoise ceramic mug.
Place coffee: reception.ledge left

INT. Lobby
Camera: insert, locked tripod, angled down from one side
Mina slides @token across the counter.

Camera: insert
Mina picks up @token.

Camera: medium
Mina looks down at @token.
Mina: He left this for you.
~~~

Both items start on the same counter. The insert follows the key. The slide leaves it on the desk. The pickup moves it into Mina's hand.
The next numbered episode can use `@token` directly. Give distinct items
different IDs, even two identical mugs. For a single action, use the
character's name and one verb. Give the next action its own beat.

For prose, see [the sealed envelope handoff](examples/sealed-prose.txt).
Put the prop instructions above the story. Give each shot its own paragraph,
with any dialogue in quotes. A simple silent pickup or handoff takes three
seconds in the prose planner's shortest slot. Write "slowly" for a longer
action or use the screenplay format and `Hold: 4` for an exact duration.

Use `--studio` to let local Qwen choose models. The default workflow
matches models by rules. With studio direction the model gets up to four
suitable choices per prop and the available surfaces. TakeFive checks the choice and does the
geometry locally. An unmatched prop uses a simple rehearsal shape and gets
a warning. Find a closer model in the [illustrated catalog](assets/Blender/index.html).
A script can settle a choice without editing the generated files.

| Optional instruction before a beat | Effect |
| --- | --- |
| `Asset token: hotel_key` | Pick this catalog ID from here on. The story ID stays `token`. |
| `Place token: reception.ledge center` | Reserve an exact spot. On a set-down it specifies the landing point. |
| `Holder token: Mina` | Start with the key already in Mina's hand. A location name puts it in that room. |
| `Size token: 5 x 12 x 1 cm` | Set width, depth and height together. Leave this out to use the measured model. |
| `State promise: open_ring_box` | Show the matching open state from this beat. Write `Mina opens @promise.` for the movement. |

Put setup instructions with the declarations or before the action they
affect. Declare a prop before directing it. Use one of `Holder` and `Place`
at a time. Choose `left`, `right`, `front`, `back` or `center` in the furniture's
own orientation. Left stays left on the furniture when the camera reverses.
An impossible written placement stops before the video render. Move it
or remove the instruction to let TakeFive find space.

| Room kit | Useful surfaces |
| --- | --- |
| reception | `reception.ledge`, `reception.staff`, `console.top` |
| bedroom | `nightstand.top`, `bed.duvet` |
| office | `desk.top`, `bookcase.shelf_1` through `bookcase.shelf_5` |
| kitchen | `island.top`, `dining_table.top` |
| living | `coffee_table.top`, `coffee_table.shelf`, `sofa.seat_1` |
| cafe | `cafe_table.top` |
| counter, corridor, street, neutral | `island.top`, `console.top`, `bench.seat`, `desk.top`, respectively |

To stack items, use the supporting **story ID** in the second placement.

~~~text
Prop service: A room service tray.
Prop tea: A blue mug.
Place service: desk.top left
Place tea: service.inside
~~~

To stage two chairs, write `Ada sits at the table. Ben sits opposite Ada.`
in a kitchen or cafe. Subsequent reverses keep their seats. Write
`Ada stands up.` to release hers. A bag left on a seat reserves that spot.
The [apartment example](tests/apartment.txt)
shows how to cut from both seated actors to two objects on the same table.

A telephone receiver fits a `phone_base` object's `dock`. A radio fits a
`radio_dock`. State pairs include ring cases, invitations, journals,
laptops, phones and whole or cut cakes. The rehearsal rotates lids on
the case and laptop. Other pairs switch models at the change. Write
`Mina flips @mobile.` twice to leave the phone facing its original way.

For a pickup, set-down, handoff, slide or opening, use `Camera: insert`
to see the contact. TakeFive prepares the starting and ending photographs
from the Blender guide. `End frame: same` is useful for a static cutaway.
`End frame: free` lets the video model choose the ending. Only override
the end when you want to change the automatic choice.

Use `Cue: click` on its own line before an action. The sound follows the
start of a pickup or opening, or the landing of a slide or set-down. For
a knock followed by a reply, use `Cue: knock` and write the first line
as `Mina (beat): Who's there?` to let all three knocks finish.

Use the [No Vacancy scripts](examples/no-vacancy/) for a two-episode example.
Check the matching review page in `Watch` for the selected model, placement,
decision source and photographs. Look at the actual movie too. Fingers,
small background items and the exact silhouette can change between shots.

To check a recurring object, run this in the TakeFive folder after both
movies finish. The sheet shows frames from the movies at the beginning
and end of a transfer. The report checks the images used as references.

~~~powershell
.\runtime\inference-env\Scripts\python.exe -B -m takefive.review --compare --prop room_key --sheet Watch/no-vacancy/key.jpg Watch/no-vacancy/01-preview.mp4 Watch/no-vacancy/02-preview.mp4
~~~

## Return to the same room

Give each room one name. Reuse it on the scene heading and in sequels.
TakeFive picks a Blender layout from the location. For more control, specify
one of `bedroom`, `corridor`, `reception`, `kitchen`, `office`, `counter`,
`living`, `cafe`, `street` or `neutral`. An optional size sets the prop's physical width,
depth and height in the Blender rehearsal. The final video can vary.

~~~text
Location Loft: A bakery kitchen with green cupboards and a marble island.
Kit Loft: kitchen
Prop note: A cream envelope with a red seal.
Size @note: 16 x 10 x 1 cm
Holder note: Loft

INT. Loft
Camera: insert, locked tripod, angled down from one side
The @note lies under the pendant light.
~~~

Use `--speech-handles all` to give H3 extra frames to start and finish
speaking. The editor removes those frames, keeping the scheduled pauses.
Preview jobs now group takes by model. Use `--engine safe` to release
weights between prompts on a machine short of memory.
