# TakeFive studio cuts

Start with **Saturday at Four**, then **The Other Order**. A baker
recognizes the handwriting on a wedding order. Two numbered text files
start this series. The two hotel shorts pick up where *Six Minutes*
left off.

| Episode | Film | Shot review | Voiced Blender cut | Screenplay |
| --- | --- | --- | --- | --- |
| Second Slice 1 · Saturday at Four | [63.75 s](../TakeFive/Watch/second-slice/01.mp4) | [18 shots](../TakeFive/Watch/second-slice/01.html) | [Rehearsal](../TakeFive/Watch/second-slice/01-blender.html) | [01.txt](../TakeFive/examples/second-slice/01.txt) |
| Second Slice 2 · The Other Order | [66.54 s](../TakeFive/Watch/second-slice/02.mp4) | [18 shots](../TakeFive/Watch/second-slice/02.html) | [Rehearsal](../TakeFive/Watch/second-slice/02-blender.html) | [02.txt](../TakeFive/examples/second-slice/02.txt) |
| The Spare Key 5 · The Night Clerk | [26.00 s](../TakeFive/Watch/spare-key/05-preview.mp4) | [10 shots](../TakeFive/Watch/spare-key/05-preview.html) | [Rehearsal](../TakeFive/Watch/spare-key/05-blender.html) | [05.txt](../TakeFive/examples/spare-key/05.txt) |
| The Spare Key 6 · So Am I | [26.67 s](../TakeFive/Watch/spare-key/06-preview.mp4) | [10 shots](../TakeFive/Watch/spare-key/06-preview.html) | [Rehearsal](../TakeFive/Watch/spare-key/06-blender.html) | [06.txt](../TakeFive/examples/spare-key/06.txt) |

The film links open MP4s. The rehearsal links open the Blender shot players.
The shot reviews link to the edited film, individual clips, Blender
rehearsal, voice recordings and script.
Keep the project and work folders for these links. Git stores the source and plans.
Models, actor photos and movies stay on this workstation.

TakeFive generated 576 × 1024 footage for the bakery and 352 × 640
for the hotel proofs. The vertical viewing copies are 1080 × 1920 and
720 × 1280 respectively, both at 24 fps with 48 kHz stereo audio.
All four films went through the same launcher. I revised the original
scripts, checked the local director's choices and selected retakes. The
launcher rebuilt the necessary steps without manual edits to intermediate
files or generated footage.

## What changed for a writer

- Give each recurring character and prop a name. The next episode carries
  over the faces, voices, wardrobe, rooms and prop references. In the shot
  review, expand **Cast someone in a new show** to copy an actor into
  another script. Use `Portraits: all` to request extra camera angles.
- Describe a scene or write a screenplay. The local director can choose
  coverage, reactions and pacing. A direction like `Camera: shoulder over Cal`
  fixes the listener in the foreground. Review the voiced Blender cut
  before spending time on the finished pictures.
- Write `[cut]` inside a line to move the camera to the listener while the
  speaker finishes. H3 gets a little extra time to start and finish speech.
  The editor removes those extra frames and keeps the original recording.
- Name important beats. Changing one line or inserting a shot can leave
  the other performances intact. The review shows the clip, the original
  voice, any warnings and commands to replace the motion, change the
  opening photo or keep a specific take. A failed export
  leaves the last verified story available to the next episode.

The [Gemini evaluation](gemini-evaluation.md) records the comparison with
the proposed changes. The local studio is optional. The trials supported
grouping preview jobs and using selected Blender guides. The tested
identity adapter and extra generation steps did little for lip timing.
RefMod and alternate sampling remain available for individual trials.

## Reproduce the four cuts

Run from `F:\film-pipeline\TakeFive` in PowerShell. The hotel pair continues
the existing native H3 *Six Minutes* revision `974b75249ecd0b6d`. Keep its
project and continuity files. **Second Slice starts from an empty series**.
Both screenplays and their saved local directing choices are in Git.
You can run the two bakery commands without the hotel assets.

~~~powershell
.\Check-Studio.cmd --deep
.\Make-Episode.cmd examples/spare-key/05.txt examples/spare-key/06.txt --preview --scene-director --speech-handles all --align-words
.\Make-Episode.cmd examples/second-slice/01.txt --score --studio --reuse-direction examples/second-slice/01-direction.json
.\Make-Episode.cmd examples/second-slice/02.txt --score --studio --reuse-direction examples/second-slice/02-direction.json
~~~

To publish the voiced Blender movie and its shot player first, run one
script at a time with `--through guides` in place of `--preview` or
`--score`. Finish a quick or production film before starting its sequel.
For a rewrite, use the local director menu or add `--reuse-unchanged`
when reusing direction. That lets the director revisit changed beats.

Use the same filenames, source scripts and models. The episode launcher
adds 4100 to the episode number for its seed. The hotel scripts use local
coverage rules. Local Qwen3.5 4B proposed the initial bakery shots. The
bundled Qwen2.5 3B revised three of the sequel's camera choices. The scripts
control spoken cuts, camera overrides, guides and seed changes. All four use
internal speech handles, Whisper word timing, native H3 animation and a
continuous score. The masters and score exports have no burned-in captions.

To make a different show, put a numbered script in a new folder. Drop it
on [Make-Episode.cmd](../TakeFive/Make-Episode.cmd) and choose **5** for a
voiced rehearsal, **4** for an AI preview or **6** for production. Open the
HTML beside the finished movie to inspect the clips. Change the original
text and run it again. See [writing and retakes](../TakeFive/WRITING.md)
for camera, motion and cast controls.

### Check the movies and installation

~~~powershell
$python = '.\runtime\inference-env\Scripts\python.exe'
$hotel = 'Watch/spare-key/05-preview.mp4','Watch/spare-key/06-preview.mp4'
$bakery = 'Watch/second-slice/01.mp4','Watch/second-slice/02.mp4'
& $python -B -m unittest discover -s tests
& $python -B -m takefive.review --compare --costs --prop key --sheet Watch/spare-key/key.jpg @hotel
& $python -B -m takefive.review --compare --prop bands --sheet Watch/spare-key/bands.jpg @hotel
& $python -B -m takefive.review --compare --costs --prop invitation --sheet Watch/second-slice/invitation.jpg @bakery
~~~

The HTML file beside the movie identifies its revision. Each Watch copy and original
export must match the receipt. The checker decodes the film and checks
frame times, line placement and continuity. Compare the [brass key](../TakeFive/Watch/spare-key/key.jpg),
[hospital bands](../TakeFive/Watch/spare-key/bands.jpg) and [sealed invitation](../TakeFive/Watch/second-slice/invitation.jpg)
in frames from the finished movies.

### Try it with prose

[The Invitation](../TakeFive/Watch/bakery-prose/01-preview.mp4) is a
separate 10.83-second scene. Compare the [source text](../TakeFive/examples/bakery-prose.txt),
[voiced rehearsal](../TakeFive/Watch/bakery-prose/01-blender.html)
and [shot review](../TakeFive/Watch/bakery-prose/01-preview.html).
Run it after Saturday at Four, which saves Mara and Cal to the local library.

~~~powershell
.\Make-Episode.cmd examples/bakery-prose.txt --studio --preview
~~~

Two actor IDs and a prop description precede the scene. Local Qwen planned
the five shots from the paragraphs. The command needs no saved direction,
shot overrides or manual edits. All six face references and both voices
match the premiere. A bright flash in Mara's mouth on the first line led
to a second native H3 take using the same photo and voice. The review
lets you compare both. The invitation now stays in view for two seconds.

The four spoken lines in the MP4 measured within two frames of the voice
on the mouth-motion check. The camera check flagged Mara's head turning
near the edge of the picture. The estimated image scale stayed within 1%.
Listen for “I know your handwriting.” Whisper identified “you” instead
of “I” in the mix. The recording matches the line generated from the text.

## What to watch

- **The bakery.** Mara is on the right of the island looking left. Cal
  looks back at her from the left. Compare the opening two-shot, Cal's first
  reverse and the shot over Mara's shoulder when he breaks the news.
  Look for the blue envelope on the island and in both overhead inserts.
  The same opening photograph anchors both inserts. The scripts give
  them different lengths and different lines.
- **The hotel.** June and Eli keep their Piper voices, Kristin and Ryan.
  Rose uses Kokoro bf_emma. Check the striped hospital bands and the
  red fob in the door. The bands change angle a little. The
  corridor changes screen direction across the boundary with episode 4.
- **Performance.** The Blender edit sets the staging. FLUX makes the
  photographs. The four cuts use 18 animated Blender guides with REF2VA,
  30 FL2VA shots and 8 other REF2VA shots. All on-camera speech uses
  the original recording in MiniMax H3. There is no separate mouth pass.
  A guide can help a lean or a glance and can also pull the jaw ahead
  of the voice. Compare [the trials](gemini-evaluation.md) before
  changing a whole series.
- **Retakes.** A late response on Cal's “Monday” line triggered a new
  native take. One take of the locked insert showed a hand opening
  the invitation despite the steady camera. Repeating the same photograph during
  the insert kept it sealed. The final change in the premiere replaced just that
  shot. All 17 other edited clips matched the preceding revision.
  Cached hotel replays reused all 20 clips and matched both earlier
  movies byte for byte.

### Listen across the cuts

The picture changes in the middle of each line. The original voice
continues on the soundtrack. The next shot uses a silent speech track
for that overlap. Times use the first frame of the new shot and a separate
transcription of the scored movie. Speech recognition estimates can vary.

| Movie | Word or phrase | Cut (s) | Estimated onset (s) | Voice continues (s) | Next picture |
| --- | --- | ---: | ---: | ---: | --- |
| The Night Clerk | don't let him in | 21.292 | 21.28 | 1.024 | June |
| So Am I | the boy | 15.833 | 15.84 | 0.888 | Key |
| Saturday at Four | my wife again | 41.792 | 41.82 | 1.130 | Mara |
| Saturday at Four | if I'd be her maid of honor | 60.958 | 60.96 | 1.706 | Cal |
| The Other Order | to bring him home | 47.500 | 47.56 | 1.165 | Cal |

## Verification and cost

Across the four films, 56 shots contain 52 lines, 382 written words
and 41 visible speaking performances. All 4,391 frames decoded on the
24 fps clock. Both streams ended together. The checks found no black
frames, freezes or unexpected internal cuts. The final soundtracks measured about
−16 LUFS each. The lowest line correlation with the timed dialogue
was 0.83. The review pages played individual shots offline in Edge at a
390-pixel viewport. Across the four reviews, 274 local links resolved.

| Film | Revision | Film SHA-256 prefix | All stage seconds | GPU Wh | Latest export (s) |
| --- | --- | --- | ---: | ---: | ---: |
| The Night Clerk | `11021d125c528f22` | `c664acf5697c5523` | 1,821.93 | 39.95 | 6.59 |
| So Am I | `767d995bc12703ce` | `38e50f7e77e264c3` | 1,824.45 | 43.38 | 7.25 |
| Saturday at Four | `10a8ae6d88127ea3` | `291540e09c92d821` | 8,533.17 | 268.51 | 21.92 |
| The Other Order | `f3e38f748c64adb3` | `3bad6efe974cabc8` | 6,211.19 | 199.04 | 24.61 |

The four episode folders recorded **5 h 06 m 31 s and 0.551 kWh** across
all their image, motion and speech stages. This includes previews, samples,
retries and cached runs. Peak VRAM was 16,056 MiB on the RTX 4060 Ti.
Power readings cover the GPU board during those stages. Planning, Blender,
queue time and exports are outside the stage totals. The first production
runs of the bakery films used 76 and 83 minutes of render time, respectively.
A cached run can be much quicker. All generation was local with **$0 in
API fees**. Electricity cost depends on the local rate.

Separately, the five-shot prose test and its trials took 1,231.33 s and
26.03 Wh. Its final revision is `4dc3a5fc60aa3393` and the movie hash
starts with `07be085f37622ea4`. The Guest pilot, insert and extension
experiments and other benchmark runs took 2,911.34 s and 62.39 Wh.
These include a 9.3-second interrupted startup. Together with the four
episodes, that gives **6 h 15 m 33 s and 0.639 kWh** in recorded stages.

Use `--costs` for one revision. The table sums the stage records from all
revisions in each episode's `costs.jsonl` files at delivery. The last column
is the most recent export only. The other experiments are recorded in
`output/series` and `work/upgrade-checks`. Cached checks still take CPU time.

All 176 tests passed. All 28 studio checks were ready, including the
checkpoint checks. Replaying all four films with the local
cache reused all 56 clips and gave identical input texts, voiced rehearsals,
dialogue mixes, individual edited clips, masters and viewing copies.

### What still needs a human review

- The mouth checks estimate timing from facial landmarks and speech
  energy. Cal in shots 003 and 016 of the premiere and Rose in 005
  and 010 of the hotel finale have offsets around four frames. In the
  sequel, review Alice's first answer in 006 and Cal's breath in 008.
  Alice's final retake restores speech motion but loses the visible tears.
- The bakery premiere opens on two people. Review also flags a possible
  extra face in 006 and 018, then in 008 and 015 of the sequel. Shots 006
  and 008 include the listener's shoulder. I saw no unexpected person in
  frames sampled across those four takes.
- I inspected decoded frames, compared dry voices to the exports and
  transcribed the scores. I could not listen to them here. Check “guests”
  in the premiere and “signed” in the sequel by ear. Both have ambiguous
  transcriptions. The two hotel scores transcribed correctly on all 92 words.
- The work demonstrates connected minute-long cuts and selective
  retakes. A three-minute production, physical phone playback and two
  independent viewer reviews remain unverified. The local director stays
  optional. The [upgrade log](gemini-evaluation.md) includes the failed
  trials and the reasons for the choices.
