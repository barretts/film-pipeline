# TakeFive implementation diff

**Follow-up, 20 December 2026.** The [library integration and film results](prop-results.md)
cover the later work on real objects, shared surfaces, seating and transfers.
The comparison below records the earlier baseline.

**20 December 2026 · production baseline `1585453` → inspected revision `96e858f`**

**The Blender upgrade is partial.** Eight room layouts work from a script. The bakery has a window, island and shelves. The hotel has a reception desk, bedroom and corridor. A mug, phone and bag all start as the same flat box. Specifying dimensions changes the size but leaves the shape rectangular. Two objects described as side by side can occupy the exact same spot.

**My recommendation is to fix placement first.** A larger asset library will help once the stage can keep a cup on a counter and two actors in separate chairs. The [two-shot test](#a-scene-that-exposes-two-missing-behaviors) below reproduces both issues without generating a video.

- [Blender inventory and measurements](#blender-inventory) cover the room and prop differences, including the earlier hotel stages.
- [Production workflow](#production-workflow) compares the three Gemini waves with what a script can reach.
- [Verification](#verification) distinguishes checks run for this audit from earlier trials and open acceptance criteria.
- [Recommended order](#recommended-order) ties each remaining production task to a test.

## Where the accepted plan stands

| Work in the [implementation order](gemini-evaluation.md#implementation-order) | What a writer can rely on | Remaining gap |
| --- | --- | --- |
| Editing and reuse | Writers can name beats and keep a take from a particular revision. | A new reaction can change the next actor mark and its guide. |
| Voices and cuts | Saved voices, recorded dialogue and mid-line cuts work. | Voice cloning and automatic verification of the spoken words are missing. |
| H3 scheduling | Grouping helped a four-shot preview. | Production memory use still exceeded both proposed limits. |
| Blender | Eight layouts and sized stand-ins are available. | Seating, multiple objects on one surface and a complete handoff need work. |
| Quality checks | Reviews, selective retries and installation checks work. | The checks cannot tell which of two actors moved their lips. |
| Casting and direction | A saved actor can change roles. The local director handles revisions. | Face stability on a turn and a larger GPU planner remain unproven. |
| Finished films | The hotel pair and the minute-long bakery pair passed export and continuity checks. | A fresh unaided writer, independent viewer feedback and a three-minute film remain untested. |

## Scope

I compared the [accepted upgrade plan](gemini-evaluation.md#implementation-order) with [Make-Episode.cmd](../TakeFive/Make-Episode.cmd), its dependencies, saved stages and selected takes. The original [production plan](implementation-plan.md), [script goals](script-to-video.md) and [director pilot](deepseek-director-plan.md) supply the acceptance criteria. The [studio report](studio-results.md) has the films, exact commands, costs and viewing notes.

The local `gemini/` folder contains proposals and sample code. Source references below use `film-pipeline-carbon.md` lines 460–472 (C1–C7), `film-pipeline-neon.md` lines 211–235 (N1–N7), and the three `takefive-waveN/WAVEN_INTEGRATION.md` inventories. The [proposal review](gemini-evaluation.md#proposal-review) covers the chat exports, standalone tests and five generators. These original inputs remain outside Git.

**Verified** means the behavior was observed in code, a test or a saved production artifact as specified. **Partial** means a narrower path works. **Separate** means another launcher has it. **Deferred** and **declined** are scope decisions. **Unverified** means a specific success criterion still lacks evidence. The proposals include alternatives and aspirational benchmarks, so a single completion percentage would be misleading.

## Blender inventory

There was no pack of ready-made `.blend`, `.obj`, `.fbx`, `.glb`, `.gltf` or `.stl` models to import. Wave 2's `TakeFive/steering/sets_kits.py` names seven layouts, classifies six kinds of objects and suggests default sizes. Its furniture helper only branches on bedroom, corridor, table room and unfurnished. It supplies no modeled mug, phone or bag. TakeFive builds editable stand-ins in Python.

### Rooms

[Room selection](../TakeFive/steering/rooms.py#L5) accepts eight explicit `Kit` values. I built all eight in Blender through the [production set builder](../TakeFive/steering/sets.py#L90). The name and description influence the default. An explicit kit wins, then `EXT.` selects street. A previously specified kit stays attached to its named location.

| Gemini request | Current episode behavior | Difference |
| --- | --- | --- |
| `counter_lobby` | `reception` has a long desk, trim, staff and visitor marks. `counter` has a smaller top and plinth. | Both work. The wide lobby camera still has a special case. |
| `bedroom` | `bedroom` builds a bed, bedside furniture and oak table. Suite maps here. | Verified in the hotel sequels. Older revisions keep their original stages. |
| `corridor` | `corridor` has its own hallway and runner. | Verified in the sequels. Screen direction changes across the episode 4–5 boundary. |
| `table_room`, sofa and shelving | `kitchen` includes an island, cupboards, window and shelves. `office` includes one seat, worktop and cabinet. `Cafe` selects `counter`. | Partial. No general dining or sofa layout, paired seats or separately placeable shelving. Bare `Dining Room`, `Living Room` and `Restaurant` selected `neutral`. |
| `radio_room` | `Radio Room` selects `office`. [Older staging code](../TakeFive/steering/sets.py#L225) can build a transceiver and microphone. | Separate. The [episode planner](../TakeFive/steering/episode.py#L50) emits only `interior` or `street` as the set kind. `Kit Loft: radio_room` is rejected. |
| `exterior` | `street` builds pavement, curb and facade. | Partial. Street and platform use the same layout. A garden exterior has no garden geometry. Snow scenery exists in a separate path. |
| `unfurnished` | `neutral` provides a room shell. A table insert can request a support in neutral, corridor or street. | Equivalent for an empty interior. The writer cannot arrange arbitrary furniture or bind a prop to a named shelf. |

**For a script today**, `Kit Bakery: kitchen` and `Size @invitation: 16 x 1 x 10 cm` work after the corresponding declarations. See [Saturday at Four](../TakeFive/examples/second-slice/01.txt). Reuse the same name and `@` ID. Assign `Holder` when custody changes. Use a separate detail shot when a prop must be legible during an over-the-shoulder exchange.

### Props

[build_prop](../TakeFive/steering/sets.py#L9) chooses geometry by keywords. **The key, pendant, wristbands, flat box and optional seal already existed at `1585453`.** The upgrade added explicit sizing and improved placement supports and sleeves. In Blender, `Size` rescales the existing geometry along three local axes. It cannot change the shape or the way the hand grips it.

| Wave 2 class | In-memory Blender test | What is missing |
| --- | --- | --- |
| `flat_card` | A card made one box. A sealed invitation added a seal and matched 16 × 1 × 10 cm when sized. | No dedicated folded or opened state. |
| `small_hardware` | A brass key with fob made 20 mesh parts. A coin made one box. | Round coins, rings and other small hardware have no general shape rule. |
| `cylinder_cup` | A mug and a bottle each made one box. A sized mug was a 9 × 9 × 11 cm box. | Upright body, handle, neck, base and grip. |
| `handset` | A telephone handset made one box. | Phone or radio proportions, earpiece and grip. |
| `bag_box` | A bag made one box. Explicit dimensions resized a briefcase. | Category defaults, handle and carry orientation. |
| `wearable` | A pendant and a pair of wristbands each made four mesh parts. A watch made one box. | General wearable shapes and attachment to wrist, neck or clothing. |

The unsized card, coin, mug, bottle, phone, bag and watch each had eight vertices and identical **15.9 × 0.9 × 9.7 cm** bounds. A photograph can still show a convincing object. The guide provides little information about its outline, pose or contact points.

### What the saved stages show

I opened the 17 current episode stages available locally in **Blender 5.2.2 LTS** with automatic script execution disabled. All 153 camera markers matched the cumulative shot lengths in `blocking.json`. All used CPU Cycles and had zero linked Blender libraries. That check covers the saved stages on this machine, including earlier experiments. It says nothing about whether a generated face moves convincingly.

| Stage or script | Observed behavior |
| --- | --- |
| [Six Minutes script](../TakeFive/examples/spare-key/04.txt) | Saved `974b75249ecd0b6d` contains an office worktop in Corridor, Memory and Suite. Planning that text today against episode 3 selects `corridor`, `neutral` and `bedroom` respectively. I used a placeholder clock to test layout selection and left the saved film alone. |
| [The Spare Key 5 and 6](studio-results.md#what-to-watch) | Each has three rigs and ten cuts. Reception ledge, suite bed and corridor runner are present. The library contains key, pendant, envelope and bands. Only key and bands appear in these shot plans. |
| [Second Slice 1 and 2](studio-results.md) | Each has 18 cuts. Two rigs become three when Alice joins. The island and window persist, the sequel adds street pavement, and both scripts reuse `@invitation`. |
| [The Invitation](studio-results.md#try-it-with-prose) | Five shots and two rigs. The prose test uses the same bakery layout class and a separately declared invitation. |

#### Surface contact

**Verified defect.** [insert_mark](../TakeFive/steering/sets.py#L48) sets a fixed origin height. [The animation code](../TakeFive/steering/blender_film.py#L315) rotates table and palm inserts by −90° around X. It never uses the transformed base of the prop to seat it on the surface. Changing thickness can turn a gap into an intersection.

| Source | Frames checked | Gap above support |
| --- | ---: | ---: |
| Guest studio key slide, Lobby ledge, shot 006 | 41 | +1.50 cm |
| Hotel 5 shot 004 and 6 shot 003, bands on Suite oak table | 141 | +2.15 cm |
| Bakery 1 shots 001 and 004, bakery 2 shot 004, sized invitation on island | 265 | +2.06 cm |
| Prose shot 003, unsized invitation on island | 48 | +1.90 cm |
| In-memory mug test on island, 9 × 9 × 11 cm | One placement | −2.15 cm |
| In-memory bag test on island, 34 × 16 × 24 cm | One placement | −5.65 cm |

For each saved frame I confirmed overlap along X and Y, transformed each child mesh's bounding corners by its world matrix and subtracted the top of the support from the lowest prop corner. Positive means floating. Negative means partly inside the surface. The mug and bag used the production insert position and rotation in memory. These are measurements of the **Blender guides**. The [finished invitation comparison](../TakeFive/Watch/second-slice/invitation.jpg) shows a stable sealed envelope.

#### Hands and continuity

- [The Guest](../TakeFive/examples/spare-key/01-directed.txt) places the key on the counter, names June and Eli and ends the slide at his fingertips. Both the current parser and saved studio continuity say `Lobby`. That matches the last declaration. The next script needs `Holder key: Eli` if he takes it. The [pilot review](director-results.md#evidence) saw the key reach his fingers but could not see June fully release it.
- [Stage planning](../TakeFive/steering/episode.py#L168) picks a side from actor order, infers placement and identifies the first two names for the slide. Clothing and skin cues help distinguish sleeves. The insert uses separate hands. There is no continuous constraint from June's fingers through the slide to Eli's grip.
- [Prose inference](../TakeFive/takefive/screenplay.py#L425) handles a limited set of possession verbs. There is no validated sequence of hand, support, open/closed state and custody for a prop. A sealed reference and repeated anchors helped the invitation. They would need revisiting for a deliberate opening.

#### Camera and dialogue

- **Verified in a minimal script.** With `Ada looks at Ben.`, a silent wide stages both. Add `Ada: I kept it.` and a written wide or medium stages Ada alone. `Camera: shoulder over Ben` restores Ben's body while keeping only Ada as the speaker. Mentioning `@mug` in that shoulder shot raises a request for a separate insert. See the [screenplay rules](../TakeFive/takefive/screenplay.py#L118).
- [Scene scoping](../TakeFive/takefive/scene_director.py#L21) works when a third performer belongs to the series. In the same scene, adding Mia's line removed automatic shoulder coverage for Ada. A named foreground listener still works. Shared silent wides and single-speaker reverses are the reliable options. A freely staged two-face dialogue shot remains open.
- [Projection](../TakeFive/steering/blender_film.py#L384) measures head, facing direction, yaw, shoulders and **prop origin** at the start, middle and end. [Framing checks](../TakeFive/steering/rooms.py#L40) catch some obstructions before rendering. Portrait selection follows camera yaw. Partner eye height, full-frame occlusion, prop bounds and furniture collisions lack general checks. Actor order still influences the camera side.
- I projected the full prop bounds on all **560 prop frames** in the four studio films plus prose. All fit the image. In older hotel guides, actual vertices of the rising key extend below the picture for seven frames in episode 1 shot 003, and the chain extends above the picture throughout episode 4 shot 006. The charm fits. A future check should account for intended entrances and cropped chains.
- [Opening and ending photographs](../TakeFive/generation/story_pictures.py#L106) can follow the same Blender stage. Incidental inserts with no corresponding object may skip it. A written ending can request a new photo, `same` can reuse the opening, and `free` allows motion. The earlier image-number syntax remains compatible. The same room geometry cannot guarantee identical windows, hands or furniture in generated pixels.

#### A scene that exposes two missing behaviors

I passed this text through `screenplay` and `stage_plan`, then baked two 48-frame shots in Blender without rendering. Each result below held at the first, middle and last frames of its shot.

~~~text
Cast Ada (Kristin): Curly brown hair.
Cast Ben (Ryan): Dark hair.
Location Loft: A sunny apartment.
Prop mug: A ceramic cup.
Kit Loft: kitchen
Prop bag: A small travel bag.
Holder mug: Loft
Holder bag: Loft

INT. Loft
Camera: wide
Hold: 2
Ada sits at the table. Ben sits opposite Ada.

Camera: insert
Hold: 2
The @mug stands on the table next to @bag.
~~~

1. Both actors requested the [same seat](../TakeFive/steering/episode.py#L107). Blender [separated them](../TakeFive/steering/blender_film.py#L57) by 0.50 m along X. They sat side by side at Y = 0.93 m. The kitchen contained no chairs.
2. Both prop origins were at **(1.32, 0.45, 0.884) m**. The two identical boxes occupied the same space. Giving them separate IDs preserved the names and descriptions, with no separate positions on the island.

## Production workflow

### Wave 1 · dialogue, rendering and edits

| Proposal | Verified behavior | Remaining difference |
| --- | --- | --- |
| C1 · Pacing and audio conversion | [Dialogue](../TakeFive/takefive/story_audio.py#L57) trims recordings, accepts WAV/MP3, and uses [polyphase resampling](../TakeFive/takefive/audio.py#L29). Normal episode speech skips Rhubarb. Default speaking minimum is 1.25 s, tight is 0.75 s and explicit holds still work. [Score](../TakeFive/takefive/score.py#L92) skips the room echo for exterior and radio lines. | Classic and older paths keep previous timing and viseme processing. Short replies still need enough time for the recorded line. The internal H3 handles are trimmed in the edit. No blanket improvement in consonant timing was demonstrated. |
| C1, C7, N5 · Expressive voice providers | [28 English Kokoro presets](../TakeFive/takefive/voices.py#L15) plus two Piper presets, per-role overrides, pronunciation and line recordings. The films used up to three speaking voices each. | Partial. [Automatic casting in prose](../TakeFive/takefive/director.py#L47) still offers Kristin and Ryan to new roles. Kokoro responds to some tone cues by changing speed. No cloned voice, user-defined synthesis command, paid TTS, voice audition panel or four-voice film test. |
| C2, N2 · Checkpoint grouping | [H3](../TakeFive/generation/h3.py#L247) groups jobs by checkpoint and adapter and can retain the same engine across compatible retries. [Preview defaults to batch](../TakeFive/generation/episodes.py#L348). Both hotel previews used batch, both bakery productions used safe. | Partial. [Safe mode](../TakeFive/generation/local_engine.py#L92) still disables caching, and GPU reserve remains 1.0. The [four-shot trial](gemini-evaluation.md#four-shot-h3-trial) went from 352.66 to 212.26 s with equal RGB frames. A 17–20 shot run with only two loads remains unverified. The recorded 16,056 MiB studio peak exceeds Carbon’s 15,400 MiB and Neon’s 15.2 GB targets. |
| C2, N7 · H3 quality and motion | [Native graphs](../TakeFive/generation/h3.py#L115) use eight steps for FL2VA, four and 0.75 sparsity for standard REF2VA. Explicit guided REF2VA can use `--guided-quality detail` with six steps and 0.45. `--quiet-guide` is optional. | [June's typing trial](gemini-evaluation.md#june-at-the-keyboard) had a one-frame lead on standard and quiet, seven on detail. Keep standard. No blind 8- or 16–20-step REF2VA comparison, [per-reference retention instructions](../TakeFive/generation/story_pictures.py#L82) or interchangeable motion backend. |
| C3, N4 · Stable edits | [Named beats and content IDs](../TakeFive/takefive/screenplay.py#L392), [per-shot guide reuse](../TakeFive/takefive/reuse.py), content-based [media keys](../TakeFive/generation/media_cache.py) and `--keep beat@revision` preserve compatible takes. [Last Train](gemini-evaluation.md#insert-a-shot-without-losing-good-performances) kept five of five original clips through insertion. | Numeric shot and line labels still move. Identical repeated actions need explicit beat names. The [episode 3 test](#verification) preserved the recipes. A full generation run would be needed to verify every downstream cache hit. |
| C3 · Framing and extension | [Explicit `--framing PATH`](../TakeFive/generation/episodes.py#L220) supports crop, moving region and reaction lead. [Take hashes](../TakeFive/generation/episodes.py#L587) protect against applying an edit to another clip. [Append](gemini-evaluation.md#append-a-new-scene) preserved five clips and blended 960 samples. | The launcher does not pick up arbitrary nearby JSON automatically. [The 20 ms join](../TakeFive/takefive/extension.py#L36) is limited to quiet edges without speech or a loud effect. |

### Wave 2 · staging, review and project structure

| Proposal | Verified behavior | Remaining difference |
| --- | --- | --- |
| C4, N2, N6 · Sets and preview speed | [The Blender findings above](#blender-inventory) cover all seven proposed kits and six object classes. [Preflight](../TakeFive/steering/episode.py#L287) can correct a poor shoulder view before rendering. | CPU Cycles and the [per-frame character ID check](../TakeFive/steering/film.py#L50) remain. A fallback can still rebuild the stage. The launcher lacks Workbench preview and a single-pass guarantee. The proposed 60% time saving is unverified. Reception still has bespoke staging. |
| C5 · Reusable assets and guide takes | Named sets, wardrobe, props and actors persist. [Episode guides](../TakeFive/generation/episode_guides.py) accept Blender or a checked external clip. | Separate. [Parent asset dependencies](../TakeFive/generation/film_assets.py) and [`--guide-take`](../TakeFive/generation/directed_film.py#L64) remain in the directed tools. No script-level parent/variant graph or shared Pydantic schema. |
| C5, N1, N6 · Providers and packaging | [Local FLUX.2 Klein](../TakeFive/generation/opening_frames.py#L21) uses shared graph code. [Source hashing](../TakeFive/generation/make_film.py#L54) excludes the former LTX helpers. | Deferred. No arbitrary ComfyUI still template or paid image backend in the episode launcher. [Episode](../TakeFive/generation/episodes.py#L440) and [Blender](../TakeFive/steering/film.py#L96) revisions still depend on source files. No general stage-version scheme, single packaged CLI, launcher consolidation or archive migration. |
| C5, N3 · Dailies and installation | [Offline HTML](../TakeFive/takefive/dailies.py#L94) links the original voices, shots, attempts, warnings and retake, restage and keep commands. [Doctor](../TakeFive/takefive/doctor.py) checks the local setup and optional hashes. | The player requires the corresponding local media. Commands are copied into the workflow. There is no portable all-in-one review file, in-page render action or combined per-shot GPU and paid spend report. |
| C5, N3 · Automated quality checks | [Timing and camera checks](../TakeFive/generation/inspect_take.py#L35) can prompt one more take. The timing rule requires at least 16 voiced frames, an offset of at least five frames, a peak above 0.50 and improvement over zero lag above 0.25. Drift needs both corner change and scale change. | Partial. [Face tracking](../TakeFive/generation/review_sync.py#L161) counts up to two faces and flags ambiguity. It cannot reliably attribute motion to the speaker versus listener or check actor likeness. Face checks still use the optional `runtime/sync` environment. [Unresolved hard failures](../TakeFive/generation/episodes.py#L562) stop export and keep the review. There is no watermarked fallback. |

### Wave 3 · local direction, cast and costs

| Proposal | Verified behavior | Remaining difference |
| --- | --- | --- |
| C6, N7 · Director | [Studio mode](../TakeFive/generation/episodes.py#L278) can run local direction, use saved choices, add speech handles and align words when installed. [Local revisions](../TakeFive/takefive/scene_director.py#L156) ask for up to eight changed beats at a time with neighboring context. [One edit](gemini-evaluation.md#edit-one-line-with-the-local-director) revisited 004–005 and left 001–003 intact. | Partial. `--scene-director` alone can use rules. A failed local answer can fall back to rules. The [planner](../TakeFive/takefive/director.py#L16) uses a Qwen-style template and defaults to CPU. Offload requires a compatible build. No bundled CUDA planner or demonstrated sub-ten-second 8–14B run matching DeepSeek. |
| C6 · Training | Local 3B and 4B planning and saved DeepSeek choices have been exercised. | Deferred. No approved-plan training export or Unsloth fine-tuning loop. The existing `.omp/hooks/post/unsloth-log.ts` still defaults to workstation paths with environment overrides. |
| C7 · Word timing | [Whisper base.en](../TakeFive/takefive/alignment.py#L52) aligns known words offline. [Caption timing](../TakeFive/takefive/social.py#L62) can use the same data. Five mid-line cuts were [checked in the scored films](studio-results.md#listen-across-the-cuts). | Reference readings remain a fallback. Forced alignment cannot independently verify the spoken words. Captions were intentionally omitted from the released masters. |
| C7, N5, N7 · Digital cast | [Actor versions](../TakeFive/takefive/casting.py#L76) preserve the portrait, optional left/right angles and voice choice. A new role can change wardrobe. [Recasting Mara and Cal](gemini-evaluation.md#reusing-a-performer-in-a-different-story) preserved all six portrait hashes through a voiced rehearsal. | No saved voice recording for cloning, dedicated full profile or back view, stored identity adapter or general proof of facial stability during a turn. The recast rehearsal stopped before photographic generation. |
| C7, N7 · RefMod | [`--refmod`](../TakeFive/generation/episodes.py#L529) extracts a temporary portrait adapter for a single visible actor on REF2VA. [Eli's matched trial](gemini-evaluation.md#optional-identity-conditioning) changed zero-lag mouth correlation from 0.326 to 0.262. | FL2VA explicitly rejects it. No persistent adapter library. The trial measured timing and showed small visual differences. It did not establish a general identity benefit. |
| Wave 3 · Spending | [OpenRouter text direction](../TakeFive/steering/openrouter_client.py#L172) reserves before sending and keeps uncertain spend reserved. The four studio cuts used local generation. | Declined the proposed common ledger because settlement and reservation behavior was unsafe in the sample. No automatic paid voice, image or video calls from this path. |

### Other differences worth keeping visible

- **Direction and continuity.** [The director instructions](../TakeFive/takefive/scene-direction.md) feeds a bounded choice of coverage, response, cue, pacing and ending into [existing beats](../TakeFive/takefive/scene_director.py#L55). It can shift a cut into a line. It does not freely split the scene into new camera setups or schedule independent action sequences for every actor. [Prose planning](../TakeFive/generation/episodes.py#L165) supplies current people, locations, props and the last two history entries. Long-running plot contradictions are outside those checks.
- **H3 inputs.** [Screenplay validation](../TakeFive/takefive/screenplay.py#L382) limits visible roles plus props to nine. It lacks a second check of the fully assembled graph against Neon’s proposed 12-file budget, a cost preview and a list of dropped views. A direct synthetic call to `h3.graph_for` emitted ten reference image fields when given ten fake cast keys. This bypassed the parser and stopped before ComfyUI. The real selected graphs used at most three direct REF2VA image fields, one video and one audio input. Guide images use separate nodes. No production overrun was observed.
- **Cleanup.** I hashed 18 MP4s under `TakeFive/films/spare-key` and found 14 unique files. Four top-level films match four separate copies under `h3-dialogue`, totaling **125,143,581 duplicate bytes**. The proposal's roughly 296 MB estimate includes distinct versions. Keep earlier takes and links intact. The [cleanup and generator review](gemini-evaluation.md#proposal-review) explains the rejected script and incompatible replacements.
- **Legacy tools.** The ten root launchers in `TakeFive` include the new studio check. The older directed path still calls the Codex CLI in [scene planning](../TakeFive/generation/scene_planner.py#L44), [endpoint generation](../TakeFive/generation/endpoint_stills.py#L69) and [video direction](../TakeFive/generation/directed_video.py#L115). The ordinary episode workflow has no such requirement. Project history, setup tools and experiments remain accessible.
- **Long takes and dubbing.** The [continuous-shot experiment](implementation-plan.md#optional-experiment--hold-one-shot-past-a-normal-generation), multilingual dubbing and performance transfer remain optional. The current method uses cuts and continuous dialogue. These experiments can wait.

## Verification

**Run for this audit.** All 176 project tests passed and all 28 deep studio checks were ready. I inspected the Blender stages, tested the kit and prop builders and compared both released pairs using `takefive.review`. No movies were regenerated. No paid requests were made.

| Production evidence | Result |
| --- | --- |
| Four selected films | Two hotel previews at 26.00 and 26.67 s, two bakery productions at 63.75 and 66.54 s. 56 shots, 52 lines, 41 visible speaking shots and five mid-line cuts. No picture warnings from the export checker. |
| Reference continuity | The hotel comparison matched three returning performers, three rooms, key and bands. The bakery matched both returning performers with left and right portraits, the bakery and invitation, and identified Alice as new. Reference matches do not measure every generated frame. |
| Finished frames | In the [hotel key samples](../TakeFive/Watch/spare-key/key.jpg), the red fob and door lock match closely. The [wristbands](../TakeFive/Watch/spare-key/bands.jpg) remain pink on the left and blue on the right, with a change in lighting and angle. They appear as loops even though Blender uses flat strips. The two bakery inserts retain the blue envelope and gold seal. |
| Selected workflow graphs | All 56 take keys matched the selected plan entry. All 56 openings referenced Blender, 18 shots used an animated REF2VA guide, 30 used FL2VA and eight used other REF2VA setups. Only two used a separately photographed ending. Four selected takes were second attempts. |
| Human review | Nine shot links carried warnings across the four cuts. Hotel 6 has 005 and 010. Bakery 1 has 001, 003, 006, 016 and 018. Bakery 2 has 008 and 015. The separate prose preview flags 001. [Listening and viewing notes](studio-results.md#what-still-needs-a-human-review) also call out Alice's 006. |

**Insertion experiment.** In memory I inserted a two-second close-up of Eli taking a breath before shot 002 of [The Last Page](../TakeFive/examples/spare-key/03.txt). I compared the current rules director with and without that insert, carrying episode 2 continuity, shifting the recorded dialogue clock by 48 frames and keeping seed 4103. All 17 old beat IDs and the opening and motion recipes before Blender matching were identical. The two adjacent direction dependencies changed. **15 of 16 downstream shots** passed [guide compatibility](../TakeFive/takefive/reuse.py#L235). The next Eli shot changed its start and end marks from `work` to `carry` because Eli had already appeared. Only an actual rebuild would establish whether the final pictures and cache keys match.

**Earlier verified trials.** [Line, costume and append changes](production.md#continuity-and-selective-edits), [the director comparison](director-results.md) and [the four-cut replay](studio-results.md#verification-and-cost) are prior evidence. The replay reused all 56 clips. The 16 standalone Gemini tests covered the sample modules in isolation. They are separate from the 176 production tests.

### Recheck locally

Run in PowerShell from `TakeFive` with the saved studio files. These checks use existing media and omit contact-sheet writes.

~~~powershell
$python = '.\runtime\inference-env\Scripts\python.exe'
.\Check-Studio.cmd --deep --json
& $python -B -m unittest discover -s tests
$hotel = 'Watch/spare-key/05-preview.mp4','Watch/spare-key/06-preview.mp4'
$bakery = 'Watch/second-slice/01.mp4','Watch/second-slice/02.mp4'
& $python -B -m takefive.review --compare --costs --prop key @hotel
& $python -B -m takefive.review --compare --prop bands @hotel
& $python -B -m takefive.review --compare --costs --prop invitation @bakery
~~~

For stage inspection, resolve `output/series/<series>/eNN/current.json` to its `version`, open `<version>/blocking/stage.blend` and use `<version>/blocking.json` to locate a shot. Frame zero starts the first shot. `opening-frames.json` contains the photographic references. Use `take-selection.json` to find the selected attempt and its plan, since a retry may change the H3 mode. These files stay on the production machine.

## Recommended order

These are proposed checks for future work. None requires changing a successful film in place.

1. **Fix contact and separation.** Measure the base after rotation and scaling, place each object independently and check surface overlap before spending GPU time. Repeat the mug and bag scene and the key slide. A useful starting tolerance for a resting object is 2 mm with no unintended overlap between the objects.
2. **Add the missing shapes and grips.** Start with a handled mug, bottle, phone, bag and coin. Keep `Size` as an override. Verify silhouette, orientation and hand contact from a wide shot, reverse and insert. Confirm an unrelated take still reuses its inputs.
3. **Follow one handoff through two scenes.** Track giver, receiver, hand, support and visible state. Have June slide the key, Eli pick it up, then show him using it at the door. Check the rehearsal and final pictures for one key, the correct sleeves, matching hands and no unexplained reset.
4. **Stage a seated conversation.** Add two named chairs and marks for a table or sofa. Test actors opposite one another, a third entrant, eye height, two-person coverage and a silent listener. Review the resulting shots with sound and muted.
5. **Test the writer experience.** Have a second writer complete a fresh episode unaided, then make a line edit and costume edit. Check the preview on a phone, collect the two independent [performance reviews](director-results.md#costs-and-release-decision) and test a two- to three-minute cut. The finished studio examples cover short prose and minute-long screenplays.

Keep the optional model experiments separate. Before changing defaults, compare matched takes at the same seed and duration, count actual checkpoint loads, and record peak memory and retries per finished minute. For the multi-face check, include a silent listener who opens their mouth and verify that a warning identifies the right person.
