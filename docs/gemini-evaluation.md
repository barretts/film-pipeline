# TakeFive upgrade log

See the [implementation diff](gemini-implementation-diff.md) for the Blender asset inventory,
remaining workflow gaps and proposed checks for the next episode.

## Baseline, 19 December 2026

Production starts at 1585453 on a 16 GiB RTX 4060 Ti. Existing series, film
copies and their receipts stay in place. The current director pilot already
supports native H3 dialogue, word cuts and reuse of neighboring decisions.
See [director results](director-results.md) for the visual and audio controls.

| Existing revision | Elapsed | GPU board | Peak MiB | Reused motion |
| --- | ---: | ---: | ---: | ---: |
| The Guest 19bb2df5b0e77209 | 21.61 s | 0.011 Wh | 989 | 8/8 |
| Last Train 186670371596edce | 13.80 s | 0.011 Wh | 989 | 5/5 |
| Six Minutes 974b75249ecd0b6d | 4320.66 s | 139.02 Wh | 15896 | 5/21 |

The first two rows are cached replays. The third includes 16 generated takes.
Do not compare the first two directly to cold generation.

## Proposal review

Read Carbon and Neon alongside the chat exports and the installed code.
The pre-wave transcript includes copies of earlier source. The three drop-in
bundles and the later generators describe different interfaces.

- All 112 baseline tests passed. Standalone Wave 1, 2 and 3 passed 6, 5 and
  5 tests respectively in the inference environment.
- Parsed the five generator files without executing their build or deletion
  commands. The first embeds invalid Python in voice_providers and audio.
  The second prints environment information. Extracted the final three
  generators' 14 replacements into an isolated copy alongside the bundles.
  Wave 1 tests there could not import FRAME from the replacement voice module.
  Two H3 fixture tests also lacked the original film folders in that copy.
- Reject the cleanup script. It deletes entire folders without verifying
  duplicates, contains a split path and moves useful launchers.
- Adopt scene cast scoping, named beats, better audio conversion, persistent
  set layouts, camera-aware portraits, local checks and review pages.
- Adapt reuse across the entire pipeline. The proposed ID alone leaves
  positional filenames in FLUX and H3 graph hashes and receipt lookups.
  Verify voice, staging, guide and reference content before reusing a take.
- Benchmark pacing, local expressive voices, clay mouth motion, GPU caching,
  guided sampling and local direction independently. No vendor speed or
  quality claims are acceptance evidence.
- Keep the existing paid text limit and receipt history. The proposed ledger
  can release a settled entry and its example providers do not all reserve
  before billing. Keep paid media off. Check actual installed node contracts
  before using the proposed RefMod graph.
- Defer wholesale schema migration, remote image providers, package moves
  and model training. These add dependencies without demonstrating a better
  episode. Preserve offline replay.

## Changes and checks

Beat names now survive renumbering through direction, image and motion
seeds, guide comparison, edit reports and shot-specific controls. The FLUX
and H3 cache compares actual input bytes per node and preserves legacy lookup.
The existing eight-shot DeepSeek file still validates offline. The local
benchmark now resolves its scratch directory before changing process folders.

The installed audio.cpp and Kokoro Q8_0 generated two distinct mono 24 kHz
performances. The Guest rehearsal with af_heart and am_michael produced nine
lines across eight shots in 465 frames. H3 gets dry speech at 48 kHz.
Natural timing follows the recording. A classic option preserves the old
Piper treatment. GPU trials use separate job directories, fixed model inputs
and independent energy measurements.

Whisper base.en ran in an isolated CPU process, aligning the Kokoro word
“my” to 0.32 s within Eli's recording. Free transcription of the full mix
estimated 0.305 s after the scheduled onset. The reference-reading method
cut at 0.48 s. The new alignment is opt-in. One full-mix transcription
confused “I know” with “No”, but the isolated recording transcribed as
written. Never use a transcript alone as a lip movement check.

### Four-shot H3 trial

Used the first four Last Train cuts (39 frames each), fixed images, guides,
seeds and audio. Each run generated all four videos in its own cache.

| Schedule | Wall seconds | Prompt seconds | Peak MiB | Board Wh |
| --- | ---: | ---: | ---: | ---: |
| Original order, safe | 352.66 | 269.05 | 15860 | 4.8464 |
| Grouped, retained models | 212.26 | 188.68 | 15843 | 4.4886 |

PyAV decoded all 156 frames and NumPy found exact RGB equality for each pair.
No black frames, frozen takes or suspected cuts. The second run was 39.8%
shorter overall and used 7.4% less GPU board energy. Warm filesystem caches
and startup time may explain some of the difference. This is one preview
trial. Keep safe mode available and record the operating mode with each job.
Trial folders under `work/upgrade-checks` are control/478c14ef06fec5ee and
batch/d83a5e1c91681d77.

### Local production checks

Run `Check-Studio.cmd` in TakeFive to list local dependencies, remaining disk,
and free GPU memory. Add `--deep` for H3 and FL2VA checkpoint hashes or
`--json` for tools. On this machine all 27 initial checks passed, including
the optional face, voice and timing tools. Free VRAM changes during each
render. The check never starts a server or downloads a missing model.

The bundled CPU model returned a valid eight-shot Guest plan on its second
attempt. Its first answer had a control character inside JSON. Use
`--director-model local` for constrained scene decisions. With
`--reuse-unchanged` it gets only changed beats and neighboring context.
After repeated invalid responses the launcher identifies the fallback
in the log and records the rules in director.json.

## Implementation order

1. Beat identity, scene cast, dependency checks and take-bound framing.
2. Dialogue pacing, timing handles, local voices and word cuts.
3. Measure H3 scheduling, memory and quality profiles.
4. Persistent room layouts, camera geometry, handoffs and endpoints.
5. Review, selective repair and local environment checks.
6. Actor views, local direction and spending controls.
7. Compare The Guest, continue The Spare Key, then produce two connected
   original episodes of at least 60 seconds each. Log commands, actual costs,
   visible issues and any unverified capabilities.

## Hotel trial and production controls

The [Guest pilot](../TakeFive/Watch/guest-studio/01-preview.mp4) tests an
existing eight-shot script with the new local voices. It runs 19.50 seconds.
This diagnostic is separate from the two short episodes. The
[shot review](../TakeFive/Watch/guest-studio/01-preview.html) links to both
the voiced edit and individual source clips.

Start in TakeFive. The first command uses local rules for coverage. The
second tries a new typing performance and a new opening. The last chooses
the original walk and the second typing take. These last two revision
IDs belong to this workstation. For a fresh reproduction, use the two
IDs shown by the first two runs. Each ID depends on the script, settings,
source and model inputs.

~~~powershell
$guest = @('examples/spare-key/01-directed.txt','--series','guest-studio','--preview','--scene-director','--voice','June=af_heart','--voice','Eli=am_michael','--speech-handles','all','--align-words','--engine','batch')
.\Make-Episode.cmd @guest
.\Make-Episode.cmd @guest --reuse-unchanged --keep shot004 --keep shot006 --keep shot008 --retake shot003=7323 --restage shot001=7843
.\Make-Episode.cmd @guest --reuse-unchanged --keep shot001@ce0875d561544be8 --keep shot003@8edad0a188a0d788 --keep shot004 --keep shot006 --keep shot008
~~~

| Guest revision | New clips | Render stages (s) | Elapsed (s) | Export (s) | Peak MiB | Board Wh |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| ce0875d561544be8 | 8 | 828.58 | 889.11 | 5.53 | 15907 | 24.488 |
| 8edad0a188a0d788 | 2 | 281.15 | 570.57 | 5.86 | 15894 | 6.714 |
| 744fa33bc7214cda | 0 | 13.55 | 154.08 | 5.54 | 705 | 0.031 |

The second walk distorted the desk. The new typing take improved the
estimated speech lag from −7 to −1 frame. Comparing the finished edits
verified seven identical picture clips. The last run used five pinned
takes and three cache hits. An offline transcription recovered the nine
lines and put “my hand” at 8.82 s. The cut is at 8.833 s. In the phone
export the six speaking shots peaked between −3 and −1 frames relative
to the speech envelope. The key moves from the green cuff toward Eli.
Look for variable fingers and small changes at the edge of the desk.

### Optional identity conditioning

TakeFive checks 11 files of the installed MiniMaxH3Mod 0.2.6 against
known digests. Its private runtime has a separate copy of those files. Ume stays separate.
For one guided single the workflow extracts a temporary identity adapter
from the actor reference, applies it before audio sync and saves no adapter.
It requires an explicit `--refmod` beat. Compare the local Eli sample
against the same performance, seed, guide and opening without that switch.

~~~powershell
.\Make-Film.cmd examples/spare-key/01-directed.txt --series guest-studio --episode 1 --seed 4101 --preview --scene-director --voice June=af_heart --voice Eli=am_michael --speech-handles all --align-words --guide shot004=blender --sample shot004 --refmod shot004
~~~

The adapter trial took 157.56 s including startup, 131.40 s for the
prompt, 3.666 Wh and 15878 MiB peak. Visual differences were small. At
zero lag the mouth correlation changed from 0.326 to 0.262. Peak lag
moved from −1 to −2 frames. Keep this optional. The test establishes
local compatibility on this shot. It gives no evidence of a general
identity improvement.

### Direction and publishing

- `Camera: shoulder over Tess, locked tripod` keeps Tess in the foreground
  and Ben as the sole speaking face. A voiced five-shot Blender trial kept
  the two marks through both reverse angles. Automated coverage and written
  shoulders both use the same physical listener and dry recording.
- An extension blends up to 960 samples of room tone at 48 kHz. A join test
  on the 05 and 06 mixes kept all 2,552,000 samples and all 19 lines
  byte-identical inside their speech windows. The sample step at the join
  fell from 78 to zero. A second test preserved another 25 lines. Missing
  dialogue bounds, speech at the join and loud effects inhibit the blend.
- The launcher checks the decoded export, actor versions, viewing copy and
  review link before selecting the new revision for the sequel. A simulated
  failed publish left the old story pointer intact. Offline Edge playback
  from the Watch shortcut stopped the selected Night Clerk shot at 5.500 s
  and the page fit a 390-pixel viewport.
- Power figures cover the GPU board during measured stages. Elapsed time
  includes waiting behind other work on the card. Export time is separate.
  No remote text or media requests were made in this upgrade.

### Reusing a performer in a different story

I recast Tess and Ben in Last Train with the actors who played Mara and
Cal in Second Slice. The new 7.54 s Blender cut has four lines. All six
portrait files match the originals by SHA-256. Tess kept the corduroy
jacket in her new script and spoke with af_bella. Ben kept his denim
shirt and spoke with am_fenrir. This test stops at the voiced rehearsal.
The two photographed bakery episodes test returning roles.

Run from TakeFive after making the bakery premiere. Omit the version
suffixes to use the latest saved actors.

~~~powershell
.\Make-Film.cmd examples/01-last-train.txt --series recast --episode 1 --seed 1812 --out work/upgrade-checks --scene-director --speech-handles all --cast Tess=second-slice-mara@884abce0ee4e3170 --cast Ben=second-slice-cal@06008d674bcafc5f --preview --through guides
~~~

### Timing and continuity defects found during production

- A 179-frame edit exposed 16 samples of rounding in the MP4 time unit.
  Re-exporting the existing master with the movie and track clocks
  aligned gave exactly 179 frames and 358,000 samples at 48 kHz.
  The regression test also checks a 47-frame ending.
- A mid-line cut left eight silent frames in the H3 input while the
  prompt still told the actor to speak. The instruction now ends with
  the dry camera recording. Both the primary and retry prompts are
  checked for FL2VA and REF2VA. The full performance continues over
  the listener.
- When the writer named the brass lock in a camera note, the first
  rehearsal put the key on a table. Blender now also reads the insert
  framing. It distinguishes a reference to the door lock from a locked
  tripod. In the new hotel rehearsals the two lock diagrams have the
  same image checksum despite different shot numbers and lengths.
- A predecessor can get a new take without changing its cast or story
  facts. The sequel now records that exact predecessor when computing
  its revision. Physical shot caches remain independent of that ID.
  An extended movie also keeps the opening references from retained
  shots so a prop check can span the join.

The revised bakery preview exposed a second audio defect. Dynamic
loudness normalization produced 3,060,000 samples but dated the last
packet 50 ms late. The master lasted 63.75 s and the new track claimed
63.80 s. I reproduced the same 2,400-sample excess with synthetic
90-, 114- and 126-frame clips. Building timestamps from the resampled
PCM count preserved all samples and both tracks now end at 63.75 s.
The scored export checks the exact start and duration on every new
encode and every cached replay.

### Insert a shot without losing good performances

In a separate copy of Last Train I added a station clock after the first
shot. Both the first and second versions of the insert kept all five
existing encoded clips identical. Four changed numbers. The original
voice continued over the same reaction. Run the comparison locally.

~~~powershell
$python = '.\runtime\inference-env\Scripts\python.exe'
& $python -B -m takefive.review --compare --costs --prop envelope output/series/edit-sample/e01/cc34b545714de89d/exports/676913ccdfcec8f4/episode.mp4 output/series/edit-sample/e01/28728fdb7c3a73aa/exports/d33f75b15a487306/episode.mp4
~~~

| Edit | New motion | Reused | Render stages (s) | Board Wh |
| --- | ---: | ---: | ---: | ---: |
| Five shots, 179 frames | 5 | 0 | 372.32 | 8.179 |
| First insert, 215 frames | 1 | 5 | 140.33 | 1.422 |
| Corrected insert, 215 frames | 1 | 5 | 143.14 | 1.346 |

The first clock cut copied two strangers from the office image. A
generic shot of the room and an empty table in Blender were poor
references for this detail. The [revised edit](../TakeFive/Watch/edit-sample/01-preview.mp4)
shows only the clock. Its face is darker than in the opening wide.
For an object the audience must recognize, declare a prop and include
its ID in each appearance. The recurring envelope used the same
photograph in the wide and the insert.

The 63.75 s bakery revision retained 15 of 18 clips. Four were held by
revision and eleven came from the automatic cache. The new shots changed
Cal's short question, his confession and the close-up explaining Alice's
memory. The cut to Mara falls at 41.792 s, with “my wife again” heard
at 41.82 s in the scored export. The earlier over-the-shoulder take
introduced an unrelated blonde listener. The replacement single kept
Cal alone in frame.

### Getting a stationary insert

The two bands on the oak nightstand are the same photograph at the
start of each trial. The same motion seed, 55-frame cut, 56-frame H3
grid and offscreen voice were used throughout.

| Direction | Final apparent scale | Upper corner change, 90th percentile |
| --- | ---: | ---: |
| Original fixed overhead | 1.425 | 15.5 |
| Explicit stationary camera prompt | 1.398 | 15.3 |
| Stationary prompt plus Blender movement guide | 1.019 | 2.3 |
| Stationary prompt with the opening repeated at frame 54 | 1.000 | 0.9 |

The last trial took 105.45 s including startup and 1.398 Wh. All
55 frames decoded, with a median grayscale frame change of 0.466
and no detected freeze or jump. In a second comparison the key
already had a motion guide. Clarifying the camera prompt took its
measured scale from 1.395 to 0.992. These results describe the
specific shots. A moving subject can distort this measurement.

For The Night Clerk, leave the photographed bands and key guided.
For the stationary comparison, copy the script and remove
`Motion guide: Blender` from the twins beat. Set `End frame: same`
in that beat. This uses the existing opening at the last frame in
the cut, before any model padding. The script rehearsal produced the
same opening plan and H3 shot key as the isolated render.

### June at the keyboard

The Guest typing tests kept the same photograph, dry performance,
seed 7323 and 44-frame edit. Compare the four-step guided shot with
`--quiet-guide` (stationary proxy mouth) or with `--guided-quality detail`
(six steps). Only change one option at a time. These switches affect
generation, never the soundtrack.

| Variant | H3 prompt (s) | Mouth motion span | Correlation at zero | Peak offset (frames) |
| --- | ---: | ---: | ---: | ---: |
| Standard | 71.86 | 0.276 | 0.581 | −1 |
| Quiet proxy | 101.74 | 0.276 | 0.569 | −1 |
| Detail | 118.46 | 0.260 | 0.541 | −7 |

The two four-step takes looked very similar. The six-step take gave
June a deeper chin dip, with mouth movement further ahead of the
recording by this measure. Keep the standard profile. The standard
job shared a batch, so these times include different load overheads.
The standalone quiet and detail runs used 2.515 and 3.252 Wh on the
GPU board, including startup. The trials live in `work/upgrade-checks`
under quiet-typing/b1b342adf838e8be and detail-typing/507a139f4a44e64a.
The standard job is `work/story-motion/1b4fdb664ac1c69f`.

### Append a new scene

The [extended Last Train](../TakeFive/output/series/append-sample/e01/dcdc95a198d62136/exports/ff04997d976e9f77/episode.mp4)
ends on the corrected clock. The first five clip hashes equal the
original's. The sixth equals the insert in the revised edit. The
extension kept 179 frames, blended 960 samples at the join, and ended
on frame count 215 with no flagged cuts. The prop check recovered the
two earlier envelope appearances from the saved opening references.
All four lines survived, including the one that spans a cut. Minimum
audio correlation was 0.990. Reusing the clock took 5.94 s of rendering
and 4.14 s of export time. GPU board energy for that run was 0.008 Wh.

### Edit one line with the local director

The drop launcher's local rehearsal option produced five shots and
four lines in 179 frames on the bundled CPU planner. This check supplied
the menu keys through standard input and used the real planner, voices
and Blender. The saved viewing copy matched the rehearsal byte for byte.

I changed Tess's last line in a copy of Last Train to “He never got off.”
and ran the same rehearsal with `--reuse-direction` pointing to the
first director.json and `--reuse-unchanged`. The planner received shots
004 and 005, which share a dialogue cut. Decisions for 001 to 003 and
the other three WAV files matched the first pass exactly. The new rehearsal lasted
180 frames. Watch kept the original MP4 under Earlier.

### Two short hotel episodes

In The Night Clerk, Rose was starting her warning with a visible
mouth opening about ten frames before the recording. The animated
Blender guide pushed her face toward the lens. An isolated
`--sample warning` used `Motion guide: Off` on the same photograph,
line and seed. The mouth correlation at zero offset rose from 0.612
to 0.712 and the estimated peak moved from −8 to −1 frame. I chose
that take in the screenplay. The other nine opening frames, all ten
camera tracks and the voiced rehearsal were unchanged.

In So Am I, the revised question starts with Eli's name. The change
resolved a “you lie” recognition error on the mix. A second seed for
Rose on “I wasn't talking about” gave a weaker alignment peak than
the edited take. I kept the stronger delivery. Watch those syllables
and “So am I” for a possible small lead. These estimates compare mouth
opening to speech energy and can be thrown off by breaths and consonants.

The second hotel's key insert still enlarged by 11.1% after switching to
Blender. Reusing the earlier motion seed reduced that to 7.4%. With the
same seed and guide, `End frame: same` placed the original photograph on
frames 0 and 49 of the 50-frame cut. Scale stayed at 1.000 throughout,
with 0.7 upper-corner change, median grayscale frame change of 1.792
and no detected freeze or jump. The preceding shot cuts on “the boy”
at 15.833 s while the original recording continues over the key.

The final [05](../TakeFive/Watch/spare-key/05-preview.mp4) and
[06](../TakeFive/Watch/spare-key/06-preview.mp4) releases each retained
nine of the prior ten encoded clips. The short films ran for 26.000
and 26.667 s. Of 1,264 frames at 24 fps every timestamp matched.
Unprompted CPU transcription of the two scored phone copies recovered
all 92 words. The timing estimate on “don't” was 21.28 s against the
21.292 s cut. For “the boy” it was 15.84 s against the 15.833 s cut.
The speech checks on the encoded copies found a moving mouth in all
13 visible dialogue shots. Two of Rose's estimates in 06 peaked four
frames early, marked in the [review page](../TakeFive/Watch/spare-key/06-preview.html).

| Final episode | Revision | Latest stage seconds | Export seconds | Total stage seconds including trials | Total board Wh |
| --- | --- | ---: | ---: | ---: | ---: |
| The Night Clerk | e885702e2b08b4a3 | 17.81 | 6.50 | 1698.04 | 39.791 |
| So Am I | ff6da6f1ee10d4f7 | 135.56 | 6.67 | 1736.45 | 43.271 |

Totals include preview revisions and sample attempts recorded under
the two episode folders. The separate stationary-band comparison lives
under `work/upgrade-checks`. The last run of 05 selected a successful
sample from cache. The last run of 06 generated one new motion clip.
The launcher also preserved the earlier cuts in Watch.

### Free prose with two existing actors

The [five-paragraph bakery scene](../TakeFive/examples/bakery-prose.txt)
is a separate casting and blocking test. Run it after the bakery premiere.
The commands below use this workstation's saved actors. Omit both
`@version` suffixes to select the latest saved portraits for those names.

~~~powershell
.\Make-Episode.cmd examples/bakery-prose.txt --series bakery-prose --out work/upgrade-checks/prose --studio --through guides --cast Mara=second-slice-mara@884abce0ee4e3170 --cast Cal=second-slice-cal@06008d674bcafc5f
~~~

The first rehearsal replaced the requested insert with a wide view of
both actors. The prose parser understood “insert shot” and missed “an
insert shows”. The second directing pass could also widen a requested
close-up. Written camera sizes now carry through both stages. An isolated
prop gets no visible actors. If the writer puts a sentence over that
insert the voice plays offscreen.

I checked the [revised Blender cut](../TakeFive/work/upgrade-checks/prose/Watch/bakery-prose/01-blender.mp4).
It lasts 332 frames. The blue envelope sits by itself in the third shot,
between two close-ups. The still plan uses the envelope reference and
the camera diagram. The motion plan names only the envelope. The six
actor portraits match the saved actors and all four WAV files match the
first rehearsal. That early test stopped at Blender. See the
[finished plain-text test](#finishing-the-plain-text-test) below.

### Keep the actors when fixing an insert

The first production render of the invitation in Saturday at Four
enlarged the envelope to 2.183 times its opening size. Switching the
insert's ending from `free` to `same` initially changed direction on 003
and 005 as well. In the premiere that gave Cal an unrequested foreground
listener. This endpoint choice on an empty insert now changes only its
own direction. Changing the action, prop or adjacent dialogue still
invalidates affected neighbors.

The revised 18-shot rehearsal retained 17 motion specifications, all
opening images and the complete voice mix. The only change for H3 was
the second anchor at frame 114. The second episode also retains all 17
voice recordings. It uses the first episode's opening seed for the
envelope, with an anchor at frame 94. One Blender guide encoded
differently after rebuilding the scene. Comparing its 158 decoded frames
passed the same equivalence check used for reusing completed guides.

### Cast and choose portraits in the text

The first Explorer comparison exposed a missing setting. Without
`--turnaround all`, the first script in Second Slice would lose all four
side portraits. Both scripts now include `Portraits: all`. Replaying them
without that option matched the earlier voiced Blender movies, all 33
recordings, all 16 motion guides, opening plans and H3 instructions.

The launcher now prints verified actor IDs and lists them in the movie
review under **Cast someone in a new show**. Put an Actor line in the
header of prose or a screenplay. A bare ID uses the current version. Keep
the suffix to lock a particular face and voice. To repeat the Last Train
test, copy its screenplay and replace the two Cast lines with these.
Leave the Wardrobe lines intact.

~~~text
Actor Tess: second-slice-mara@884abce0ee4e3170
Actor Ben: second-slice-cal@06008d674bcafc5f
~~~

The [recast screenplay](../TakeFive/work/upgrade-checks/recast/e01/22144a852374e89b/blocking/preview.mp4)
matched the six portraits, four recordings, mix, opening plan, motion
instructions and Blender edit from the command with two `--cast` options. A second check used the [prose script](../TakeFive/examples/bakery-prose.txt).
Its [332-frame rehearsal](../TakeFive/work/upgrade-checks/actor-script/Watch/bakery-prose/01-blender.mp4),
mix, scene plan and both guides all matched byte for byte. These tests
reuse the assets saved on this workstation. For a different machine use
the IDs saved by that installation.

~~~powershell
.\Make-Episode.cmd examples/bakery-prose.txt --out work/upgrade-checks/actor-script --studio --through guides
~~~

### A speaking mouth during the silent hold

The first full-size take of “She woke up on Monday” stayed almost
closed through the first half of the recording. Speech began near frame
10. The first mouth opening over 0.15 of the mouth width was frame 60.
The jaw kept moving into silence. Its range of 0.113 during speech
passed the old minimum of 0.07. At zero delay the correlation was
−0.489 and even the best of 17 nearby offsets was negative.

The CPU speech check now compares mouth opening during the line with
the silent time outside it, allowing four frames of anticipation and
release. It can flag the take if both correlation and sustained movement
outside the line indicate a mismatch. It requires a trackable face and
enough speech and silence for comparison. This uses the existing single
retry limit. There is no audio shift or separate facial animation.

The check flagged Cal's actual take. I replayed the encoded Guest pilot,
Six Minutes, The Night Clerk and So Am I through the same check. It
flagged none of their 34 visible dialogue shots. That is a regression
check on this material. Small offsets and bad syllables can still pass.

### Choosing between two imperfect takes

The late-speech warning triggered one native retake of Cal on the original
photograph, length and recording. TakeFive selected that second performance.
The mouth reached the same opening threshold at frame 7, three frames
before the voice. Its measured range rose from 0.113 to 0.286. The
zero-delay correlation changed from −0.489 to 0.523. The peak at +4 frames
was only 0.028 higher. Inspect his first syllable and the silent hold
after “me”. A peak only indicates where to review the performance.

Both first attempts at the locked invitation drifted. The original
tiebreak kept a 118.3% enlargement even though the second take reached
only 14.7%. For otherwise comparable flagged camera takes, the selector
now prefers the smaller scale deviation. Deliberate moves and shots
below the warning threshold incur no penalty. Rechecking seven existing
two-take decisions changed only that insert. I still used the stronger
photographic endpoint in the script.

The hotel replays with casting in the review page selected all 20 clips
from cache. Both masters and both scored MP4s matched the earlier cuts by
SHA-256. I played a shot from each review in offline Edge and opened the
casting instructions at a 390-pixel viewport. Each page showed the three
verified actor versions and fit without horizontal scrolling.

### The camera held still while a hand broke continuity

The first anchored envelope insert kept its scale within 0.4%, but H3
showed the invitation open and introduced a hand closing it. This would
contradict the subsequent dialogue. I checked the actual clip against the
Blender guide, which showed an untouched envelope in an empty frame.

The camera check now samples the edited frames of a held insert against
its opening photograph. It reduces both to 90 × 160, smooths grain, removes
the median color shift, then measures the fraction of pixels with a channel
difference above 40 on an eight-bit scale. A 90th percentile above 12%
requests one alternate. This detects a large change in composition.
Small marks, fingers and subtle changes can still slip through.

| Shot | Largest scale | Changed area, 90th percentile | Observation |
| --- | ---: | ---: | --- |
| So Am I, key | 1.000 | 4.0% | Fob moves slightly |
| Saturday at Four, two anchors | 1.004 | 21.8% | A hand opens or closes the envelope |
| Saturday at Four, six anchors | 1.000 | 0.0% | Envelope remains sealed in the sampled frames |

For a locked object insert longer than three seconds with `End frame: same`,
the model now sees the opening photograph about once per second. The
revised prompt specifies an untouched object. These changes were tested
together. The [sample](../TakeFive/output/series/second-slice/e01/e73732330797762c/samples/shot004.mp4)
kept the seed, camera, full 115 frames and the original Blender guide.
Anchors fell on 0, 23, 46, 68, 91 and 114. Its median frame change was
0.265. No cut or frozen clip was detected. The sample's motion stage took
317.06 s and 9.799 Wh. The second script uses the same opening description,
seed, subject and view. Its 95 frames have anchors on 0, 24, 47, 70 and 94.

~~~powershell
.\Make-Film.cmd examples/second-slice/01.txt --series second-slice --episode 1 --seed 4101 --studio --reuse-direction examples/second-slice/01-direction.json --sample order
~~~

### Saturday at Four in production

The [finished 63.75-second premiere](../TakeFive/Watch/second-slice/01.mp4)
and its [shot review](../TakeFive/Watch/second-slice/01.html) use the
[screenplay](../TakeFive/examples/second-slice/01.txt) and
[saved local direction](../TakeFive/examples/second-slice/01-direction.json).
The first full render took 4,535.27 s of measured render work plus
25.71 s for delivery, with 153.835 Wh on the GPU board. It produced
18 takes and two automatic alternatives. It exposed a missing invitation
between the actors, unwanted motion on the insert and two early replies.

The first revision changed 001, 003, 004 and 005, keeping the other
14 encoded clips and the voice mix. The next change replaced only 004
with the six-anchor take. The launcher found that sample in the cache.
It assembled and published the film without generating any more footage.
The selected alternate of Cal in 016 survived both changes.

The scored copy has 1,530 frames and 3,060,000 stereo sample times.
All 13 visible speaking shots have measurable mouth movement. Check
Cal at 7.38 and 52.46 seconds. The energy estimates peak four frames
early and four late. The final push into Cal's face is intentional.
The automatic face count struggled with the two profiles in the wide
shot, the foreground shoulder in 006 and the extreme close-up in 018.
Frames from the delivery show Mara and Cal in the wide and one speaking
face over Mara's shoulder in 006. Cal is alone in the closing reaction.

Whisper placed “my” at 41.82 s and “if” at 60.96 s against picture cuts
at 41.792 and 60.958 s. The original voices continue over the listeners
for 1.130 and 1.706 s. Both receiving camera recordings contain zero
speech samples in those intervals. The continuous transcription misheard
three pronouns or contractions and wrote “tears” for cake tiers. Isolating
the four lines from the dry recordings recovered the written words.
Isolating the same excerpts in the score recovered the pronouns, but
“guests” also became “gasps” on the insert. Check that line by ear.

### Replaying the hotel shorts

After the held-insert change, both short films reproduced with 20
cached clips. The masters, each edited clip and both scored movies
matched the earlier cuts by SHA-256. The two new receipts are
`009cbe202c2d8311` and `9ce733c1e2d5ee91`. The second names the first
as its predecessor. Both Watch reviews link to these receipts. The
paired checks matched all three portraits, voices, costumes, three sets
and both objects. The latest replay took 40.17 s for measured stages
and 13.97 s for the two exports together.

### Separate the voiced rehearsal from the scored preview

A rehearsal requested after a completed quick film could open the film
when the writer pressed **R**. Both modes can use the same revision.
Each now keeps a distinct player. The Watch shortcut ending in
`-blender.html` opens `rehearsal.html` and plays the voiced Blender
movie. The preview shortcut still opens `review.html` with the finished
performances and cast selectors. Rehearsing preserves the saved cast and
current episode pointer.

I reproduced the wrong destination in a launcher test, then opened
The Night Clerk and The Other Order through their new rehearsal links
in offline Edge. Both stopped on the end of the requested shot within
one frame. Both fit a 390-pixel viewport.

### The Other Order

The first production pass lasted 4,987.77 s across rendering stages and
used 164.45 Wh. The score export took 24.52 s. All 18 clips were new.
Two automatic replacements used the same photos and recordings with a
new seed and explicit speaking direction.

| Performance | First take | Selected take |
| --- | --- | --- |
| Cal on the hospital papers | Mouth kept moving in the silent tail. Zero-delay correlation −0.331 | Speech throughout both sentences. Correlation 0.543 with its maximum at zero |
| Alice on her last line | Visible tears, barely any lip motion. Mouth range 0.014 | Range 0.292, peak one frame early. The tear effect is lost |

Cal used FL2VA. Alice's 149-frame shot used REF2VA, the Blender push
and a 158-frame model input. Both routes can succeed or miss the line.
Performance measurements are estimates. Cal's “Alice, please” shot
starts with his mouth already open. It peaks eight frames early over the
whole clip, one frame early inside the spoken interval. I kept his
pointing gesture and the over-the-shoulder reverse.

The initial opening check replaced eight steep profiles with clearer
views of the mouth. Several people then held both hands together in
front of their chests. I asked for close-ups of Mara putting the call
on speaker, Alice answering and Mara receiving the news. The local
director revised only those three camera choices. All 17 voice files,
the complete mix and the timing stayed identical. Use a plain
`Camera: close` when the shot only needs a tighter face.

The last shot also had `gaze left`. The first revised Blender stage
measured −19° and picked the right-facing portrait despite a left-facing
photo prompt. The camera now honors the eyeline for a stationary solo
actor facing front. The corrected projection was +19° with the left
portrait. Comparing rehearsals before and after the code fix showed
only the last opening diagram changed. The 38 selected clips of the
premiere and both short films replayed from cache and their three
published movies were byte-identical to their previous versions.

For “You said those were the forms”, a separate sample kept the same
opening, recording, seed and cut. Sending the photograph and voice to
FL2VA moved the whole-clip peak from seven frames early to one frame
early. The 45% push also disappeared. I chose this take with
`Motion guide: Off` for `consent`. The stronger push remains in the
preceding draft. The trial took 182.94 s in the motion stage, using
5.669 Wh. The 64.03 s of still work also covered the three new close-ups.

~~~powershell
.\Make-Film.cmd examples/second-slice/02.txt --series second-slice --episode 2 --seed 4102 --studio --reuse-direction examples/second-slice/02-direction.json --guide consent=off --sample consent
~~~

Use `--guide consent=blender` to compare against the guided version.
Both cuts leave the recorded words “to bring him home” over Cal's silent
reaction.

### The final four cuts

[Watch the films and reproduce the commands](studio-results.md).
The released sequel to Saturday at Four is
[The Other Order](../TakeFive/Watch/second-slice/02.mp4).
The [shot player](../TakeFive/Watch/second-slice/02.html) includes the cast,
rehearsal and isolated performances. The latest cut retained 14 of 18
edited shots from its first production pass. Another take, the isolated
`consent` trial, came from the sample cache. Only 005, 006 and 018
needed new motion. The selected clips in 012 and 017 are the earlier
native retries. All 17 recordings and the timed dialogue mix stayed the same.

In the new close-up in 006, the camera pushed in 40% and a cup appeared.
TakeFive retried the shot once. It selected a take with a 2.1% change
and no cup. Alice's mouth opens with the line around frame nine and
closes for the initial sounds in “my memory”. The energy correlation
is weak, so review this shot by ear. In 013 the approved shot cuts to
Cal at frame 1,140. Whisper placed “to” at 47.56 s compared with a
47.50 s cut. Mara keeps speaking for another 1.165 s while the receiving
camera track contains no speech. Full-mix transcription wrote “sign”
for “signed” and added “and” before “you do this for me”.

In both bakery films the sealed invitation uses the same opening photo.
The 115- and 95-frame inserts held the seal in place. The second movie
inherits the first's two angle portraits and front view for each actor,
both voices, the costumes, bakery and invitation. Alice and the street
are new. The final pair check on the hotel movies also confirmed the
three returning voices and faces, three sets and both physical props.
The latest four revisions, hashes, stage times and review points are in
[the delivery table](studio-results.md#verification-and-cost).

### Finishing the plain-text test

The [script](../TakeFive/examples/bakery-prose.txt) supplies two actor IDs,
one named object, a room and five paragraphs of action and speech.
I ran it with `--studio --preview`. The local director narrowed a wide
draft to a solo speaker after the room view had been chosen. This gave
Mara the window behind Cal. Choosing the view after the director's pass
puts her back against her wall. The bakery sign can still vary with the
angle. A five-second silent insert now lasts two seconds for a resting
object, with the same overhead photo at frames 0 and 47. The envelope
had almost slid out of view on the first short take.

Mara's first guided take showed a bright patch inside her mouth at
frame 11. A second guided seed repeated the defect on the same word.
I tried a native FL2VA take with the opening photo and recording.
The patch went away and the zero-delay correlation rose from 0.199 to
0.766. This is a measurement of this one delivery.

TakeFive checks for a large white patch inside an open mouth over three
consecutive frames. The check requires a single tracked face and a
voiced clip. In a scan of 71 recordings of speaking takes including
alternate cuts, the alert was confined to Mara's line. It is a useful
warning on this material. It can still miss defects or flag a smile.

For stationary solo dialogue with an automatic Blender guide, the studio
can spend its single retry on the photo and voice. It preserves the
original seed, opening picture, dry recording, timing and handles. The
decision leaves deliberate camera motion, prop work, custom guides,
edited staging and explicit writer choices alone. The other path still
tries a new native take with the requested guidance. Both attempts remain
in [the review](../TakeFive/Watch/bakery-prose/01-preview.html).

Replaying from the text alone matched the earlier `--guide shot001=off`
test byte for byte. Only the first performance and the overhead insert
differ from the original 332-frame preview. The other three edited clips,
all four recordings, both voices and the six saved portraits match.
[The Invitation](../TakeFive/Watch/bakery-prose/01-preview.mp4) now runs
260 frames. The opening camera warning remains visible for inspection.

I then ran `--keep shot001@a89316f255235386` on that same script.
The picture matched but the camera warning disappeared. The review had
used the settings of the original guided shot. It now checks the selected
take's actual camera lock. The repeat kept the same raw take, FL2VA label,
corner warning at frame 12 and film checksum. The review offers script
seed lines on screenplays and command-line controls on prose.
