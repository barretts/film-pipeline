# TakeFive implementation plan for an editable film

**Decision reference for the next production workflow** · Proposed work · [Acceptance tests and evidence sheet](editable-production-checks.md) · [Current production results](progress.md)

[Goal](#objective) · [Folder rule](#the-folder-rule) · [Build order](#build-order) · [What changes on an edit](#what-changes-on-an-edit) · [Stop and recovery rules](#stopping-conditions) · [Evaluation](#evaluation)

## Objective

> **Give TakeFive a story in your own words. Get a watchable, continuous vertical film on the first run. Open the film at any stage, change what matters to you, and render the changes. If you want a fresh interpretation, run the director again in a new folder or overwrite this one.**
>
> A writer and their partner should each be able to do this independently, today or weeks later, without an assistant, technical annotations, hand repairs or repeated full renders.

This is the reference point for **every design question, implementation task, validation failure and release decision**. The primary work is serialized 9:16 storytelling for Instagram and TikTok, 1–3 minutes per episode. A short can end with someone paying for a drink and going home. Respect the story's length, tone and ending. A cliffhanger, a rigid shot count or a special script format would change that brief.

### What the goal commits us to

| ID | Promise to the filmmaker | Evidence that matters |
|---|---|---|
| G1 | **Write naturally.** Hand over prose, dialogue or a screenplay. A writer may supply detailed directions and persistent IDs when useful. | An unfamiliar script goes through the normal launcher with no preparation by a developer. The final film preserves intended actions, speakers, exact quoted dialogue and explicit choices. |
| G2 | **Get a film.** TakeFive makes the creative and technical decisions needed to finish a first cut. | The untouched first movie plays with a legible story, purposeful cuts, audible speech, convincing visible speech and synchronized effects. A viewer can describe what happened without reading the script. |
| G3 | **Keep one world.** People move freely in a persistent room. Cameras cover the performance. Objects, appearances, voices and story facts continue across cuts and episodes. | Compare the acted timeline, camera projections, stills and actual video at matched times. Follow a person and an object into the next angle and the next episode. |
| G4 | **Take control anywhere.** The automated result is the starting point for manual filmmaking. | Change a role, voice, line, camera, prompt, motion, object or edit. Reopen the folder and render with those edits. A fresh director pass offers exactly two destinations, new folder or overwrite. |
| G5 | **Spend only where needed.** Know what an edit will touch. Keep, compare and resume. | The predicted and actual changed shots agree. Unaffected material has matching hashes. Replay a retained cut with zero generation. A new director folder leaves the first folder unchanged. |
| G6 | **Work without a specialist.** Both people can find, understand and repeat the workflow. | Each completes a first cut and a revision on their own. They can identify the active version, see what is protected, recover a previous take and find the exported MP4. |

**The promises are fixed. The methods can change.** DeepSeek through OpenRouter is the intended first director to evaluate. Blender is the shared physical stage. The current local photo, speech, H3 and editing pipeline is the starting point. A different provider, solver, interface or camera treatment is welcome when it passes the same tests. Preserve a working local route. A service choice must remain visible to the filmmaker.

### How to decide any open question

1. **Identify the promise and the user-visible outcome.** What should the writer be able to do or the audience be able to see or hear? Which saved example or new test would reveal a failure?
2. **Separate facts from choices.** Write down the authored facts, manual decisions and affected scope. Leave everything else open to the director. A tiny shop, two door chimes and card payment can be essential while shirt color, lens and cut count stay open.
3. **Find the earliest disagreement.** Compare original text → intended events → physical rehearsal → framed shots → generated pictures → moving footage and sound → saved revision. Fix the first stage that lost the intent. Reuse good downstream work wherever its actual inputs still match.
4. **Compare alternatives on the same material.** Prefer the one that preserves the promises with fewer required interventions, less regeneration and a clearer recovery path. If both pass, choose the simpler option. A fixed seed helps compare attempts. A retained artifact is the evidence for exact replay.
5. **Make the smallest reversible choice.** Resolve ordinary creative ambiguity automatically. Bring the filmmaker a decision only for a real contradiction, a conflict with a selected take during a normal edit, an unavailable essential input or a new spending or sharing boundary. Show the affected shot and practical alternatives.
6. **Record the answer.** Every milestone should cite G1–G6 as relevant, a test ID from the [checks](editable-production-checks.md), the original and revised evidence, the remaining uncertainty and the rollback. Defer work with no clear connection to a promise. If a test rewards the wrong behavior, repair the test and keep the original failure visible.

For example, adding a trigger for the word *scanner* could make one demo look better. The useful test is whether the director can infer an instrument, a target, a hand, contact or alignment, and an audible consequence from unfamiliar wording. A different shop or a ticket inspector should use the same capabilities. A dedicated mesh or sound remains useful as an asset.

## Procedure

### Start from the real system

Use the [vertical episode path](../TakeFive/README.md#produce-a-vertical-series). Preserve existing scripts, completed revisions, local caches and the numbered launcher throughout. Work in a separate test series or a draft derived from a saved revision. Avoid a second production pipeline.

| Current evidence | Reuse | Missing behavior to prove |
|---|---|---|
| [Episode entry](../TakeFive/generation/episode_start.py), [production](../TakeFive/generation/episodes.py), [prose planner](../TakeFive/takefive/director.py), [screenplay](../TakeFive/takefive/screenplay.py) | Plain text and structured inputs, series, previous continuity, saved plans, stage stops and Watch copies. | A chosen LLM interprets the whole scene before shot selection. It records the source of every binding choice and retains identities through restructuring. |
| [Scene direction](../TakeFive/takefive/scene_director.py), [prop direction](../TakeFive/takefive/prop_direction.py), [OpenRouter client](../TakeFive/steering/openrouter_client.py) | Constrained responses, local and remote paths, budget checks, saved decisions and earlier [direction trials](director-results.md). | The current calls choose within limited options. The new director must design the room, performance and coverage and revise a selected part. |
| [Rooms](../TakeFive/steering/rooms.py), [furniture](../TakeFive/steering/furniture.py), [assets](../TakeFive/assets/README.md), [object tracking](../TakeFive/takefive/prop_tracks.py), [episode blocking](../TakeFive/steering/episode.py), [Blender](../TakeFive/steering/blender_film.py) | Editable stage, measured models, grips, support placement, per-shot projection, guides and voiced rehearsal. | A general layout and continuous actor/object tracks independent of the cuts. Current templates, action phrase matching and per-shot marks can lose an actor or object. |
| [Cast](../TakeFive/takefive/casting.py), [audio](../TakeFive/takefive/story_audio.py), [pictures](../TakeFive/generation/story_pictures.py), [H3](../TakeFive/generation/h3.py) | Actor versions, wardrobe, line recordings, native visible speech, projected layouts and reference-guided movement. | Every approved input stays editable, and the final performance is checked against the selected stage. Exact adherence remains a visual question. |
| [Reuse](../TakeFive/takefive/reuse.py), [dailies](../TakeFive/takefive/dailies.py), [review](../TakeFive/takefive/review.py), [finishing](../TakeFive/takefive/finishing.py) | Beat IDs, compatible take pins, hashes, change reports, export checks, review pages and verified replay. | A working folder the filmmaker can reopen, ordinary targeted edits, a change forecast, and a simple choice of destination for a fresh director pass. |

**Known counterexample.** The local [Pump Four rehearsal](../TakeFive/output/series/pump-four/e01/60b8834a91945943/blocking/preview.mp4) used a manually structured script, local rules and the counter kit. It has eight shots and 479 frames. The [storyboard](../TakeFive/output/series/pump-four/e01/60b8834a91945943/blocking/storyboard.jpg) shows an edge-on drink stand-in and an isolated card. The camera check reports all eight guide requests matched their sources, two prop framing warnings and unexplained mark changes of 2.08 m and 1.34 m. A matching file cannot establish that the action was staged correctly. There is no finished movie in that revision. This tests local staging and validation. DeepSeek scene construction remains untested here.

### The experience to build

Give the existing launcher two clear paths into the same production. These are proposed actions. Current [command-line controls](../TakeFive/README.md#choose-what-to-render) remain available.

**Make a first cut.** Drop in the writing. Use the saved production preferences for format, provider, allowed spend, privacy and quality. Start from an empty library or select a series. TakeFive plans, casts, measures speech, constructs and rehearses the action, directs cameras, renders, assembles and checks a playable draft. No mandatory approval screens between valid stages. Optional stops expose cast, scene, rehearsal, photographs and sample motion. Work can resume from any of them.

**Open and revise.** Play the film. Pause on an issue and select the shot, person, spoken line, object or sound by name. Show the script excerpt and the exact inputs that produced this version. Offer the relevant controls first and advanced details on request. Opening a project never triggers a provider call or a render.

- **Edit and render changes** uses the current folder's saved direction, including the filmmaker's edits. Replacing a line, a camera or a prompt never starts a full director pass by itself.
- **Regenerate a selection** makes another still, voice reading, performance or angle for the chosen scope. Compare the results and keep a take or return to a retained one. Existing take pins remain useful here.
- **Run director again** starts a fresh interpretation. The user chooses the destination once. This is the only behavior needed for a full rerun.

#### The folder rule

| Choice on a director rerun | Exactly what happens |
|---|---|
| **Make a new folder** (recommended default) | Start a fresh production in a new sibling folder, for example `Pump Four/episode-01/second-cut` next to `Pump Four/episode-01/first-cut`. The prior folder, manual edits and exports remain intact. Both are versions of the same episode. |
| **Overwrite this folder** | Show the exact destination and say that new direction will replace generated work and manual edits there. Choosing this action explicitly authorizes replacement. Successful completion leaves the new production at that path. Do not promise undo. |

Use the submitted script, selected production settings, referenced source assets and chosen preceding episode as the starting inputs for either option. An edit intended for the next interpretation can be written into those inputs before rerunning. Never attempt to merge the old and new directions or carry manual locks across a fresh pass. No per-item conflicts, history browser or version-control terminology are needed. Cancel leaves everything alone.

Keep the original script, imported originals, shared cast library and other films outside the replacement boundary. Restrict overwrite to the named TakeFive production folder and its owned outputs. Resolve the path and reject unrelated directories or a linked path outside that boundary. Prepare replacement work separately, verify it to the stage requested, then swap it in. An interruption before the swap should leave the old folder usable. A temporary recovery copy during the swap is sufficient. Never change a released sequel because an alternate folder exists.

An ordinary edit can show a short impact summary before an expensive render. Show which shots will change, what can be reused and the estimated time and spend. If the user requests a bounded preview, continue through that preview without extra checkpoints. An explicit full director rerun follows the two choices above.

For a first implementation, extend the familiar review and launcher experience. A local editor or another desktop arrangement is acceptable. A generated HTML report can remain a read-only record. All write actions must reach the real production controls and survive closing the interface. Provide keyboard navigation, labeled controls, visible focus, text status alongside color, scalable text, transcripts, scrubbing and independent audio audition. Keep the writer out of intermediate JSON and command construction.

### The editable production

Keep the original writing intact. Preserve a readable **effective script and direction** showing what TakeFive understood, what it inferred, and what the filmmaker changed. Let the user promote a revision into their writing deliberately. A manual camera move should never rewrite their dialogue.

The following describes information that must survive a save. It can live in the current project files plus a small project record. File names, storage format and editor technology are implementation choices.

| Saved information | Minimum contents and behavior |
|---|---|
| Source and story | Original text snapshot, scene order, source passages, exact lines, facts, goals, entrances, consequences, optional explicit instructions, ambiguities and their resolution. Record the incoming continuity version. |
| Director decisions | Requested and actual planner, prompt and capability versions, bounded inputs, validated choices, reasons, corrections and cost receipts. Mark author, operator, model, imported and fallback choices distinctly. Keep credentials out. |
| Actor and role | Stable performer version, role, appearance references, wardrobe per story interval, voice selection, pronunciation and delivery. Separate performer defaults from use in one film. |
| Location and objects | Location version, dimensions, orientation, geometry, doors, landmarks, furniture, accessible surfaces, movable parts, grips, object identity, state and ownership. Keep approved assets with the project or in a verified retained library. |
| Performance | Ordered events, prerequisites, participants, world positions, gaze targets, gestures, paths, contact intervals, hand occupancy, visible and offscreen changes, sound cues and measured line timing. |
| Coverage | Scene time ranges, cameras, compositions, movement curves, focus targets, cut points, visibility requirements, sound across cuts, authored exceptions and projection evidence. |
| Generation and edit | Resolved prompts and user edits, exact references, guides, model settings, recordings, seeds, attempts, selected takes, edits, mix, exports, costs, review findings and approvals. |
| Working folder | Episode identity, selected predecessor, current selections, imported source references, checksums, last valid render and enough information to resume. Keep internal revision keys behind the folder interface. |

#### Ordinary edits within one folder

- Give people, locations, props, events, lines, shots, cameras and takes stable identifiers within the current production. Display names and shot numbers can change. An inserted reaction should leave a custom recording attached to the same line. A fresh director rerun has no ID matching obligation across folders.
- Use saved choices as the inputs on reopen. The user can change one role, this line, this shot, this wardrobe interval or the room. Only offer scopes that make sense. Recasting a role includes its shoulder shots. Changing a role's outfit leaves its voice intact.
- Distinguish a chosen camera from a pinned video. The same camera can film a new performance. A pinned take has exact pixels and duration. When an edit makes it incompatible, show the concrete reason and let the filmmaker keep the old edit or replace that take. Never label stale footage current.
- A user can paste in a new direction for a selected decision, such as a slower push on one reaction. Show the proposed change on that selection. General reinterpretation of a rewritten story takes the fresh director path.
- Retain originals or verified references for imports. Relink a missing file by name. A completed movie stays watchable when a model is unavailable.
- Let the filmmaker open the editable Blender stage from the project, change a camera, actor, set or animation and save. Read edits from that stage for the next render. Use object and camera IDs to update affected shots. When an edit cannot be translated back into generated controls, use the saved Blender stage and baked guides directly, state the affected scope and preserve the file.

### From a script to a first cut

The following are responsibilities, which can be fulfilled in one process. Split model calls only when context size, validation or selective revision justifies it. The director reasons about creative intent. Blender and the production tools calculate placements, timing, visibility and deliverables.

| Order and owner | Inputs → work → saved output | Evidence to proceed |
|---|---|---|
| 1. Writer and director | Text, previous episode facts and selected inputs → infer scenes, roles, unstated necessities, story events, exact dialogue and intended effects → editable scene brief with source references. | Every authored obligation maps to an event or line. No changed speaker, added plot or lost instruction. |
| 2. Casting and sound | Brief, cast library and supplied references → select or create performers, wardrobe and voices, record dialogue, audition if requested → selected references and measured performances. | Identities resolve. Words and speakers match. Each dry line has a stable ID and measured length. |
| 3. Production design | Brief, location history and asset capabilities → propose a floor plan, choose or construct functional props, place landmarks, supports and doors → reusable, editable set and asset inventory. | Scale, access, clearance, object count, movable parts and interaction points work for the intended action. |
| 4. Performance | Set, brief and measured audio → choreograph all actors and object transitions on one scene clock → continuous staged performance with editable curves and events. | Each action has a valid start, visible or justified offscreen path, contact where needed and resulting state. No camera is necessary to explain the physical history. |
| 5. Cinematography | Performance and story intent → choose camera positions, lenses, moves, framing, cuts and reaction timing → directed coverage and a voiced Blender rehearsal. | Required actions are readable. The room, opposing looks, speakers and object positions agree across cuts. |
| 6. Rehearsal review | Physical state, projections, key frames, contact windows and sound → locate failures, request bounded corrections → accepted rehearsal or explicit findings. | A coverage failure changes the camera first. A physically impossible action goes back to staging. Recheck affected neighbors. |
| 7. Pictures and motion | Accepted coverage, cast, poses, dry speech and prompts → photos, motion guides, native speech performances and selected takes → reviewable footage. | Actual frames and audio satisfy their event checks. Preserve successful takes and repair the earliest mismatch. |
| 8. Edit and delivery | Selected takes, measured lines, practical sounds and optional score → continuous mix, cut, checked MP4 and editable draft → Watch entry and resumable revision. | Decodable movie, correct sound and edit, named remaining issues, exact input lineage, costs and recoverable prior version. |

The normal order is performance before coverage. Let a director ask for a performance adjustment discovered while composing a shot. Make it an explicit revision of that interval and recheck downstream state. A reaction cut, an offscreen sound or an intentional time jump can convey action without showing every step. The intervening world state still has to make sense.

### Build order

Each milestone should produce something a filmmaker or tester can open. Keep a short implementation log with the current milestone, the next failed test and the command for the last working result. Commit the smallest verified change at a time. Keep large generated media and credentials outside Git. Continue through successful gates without waiting for approval of routine creative decisions.

| Milestone | What becomes possible | Depends on | Exit evidence |
|---|---|---|---|
| 0 · G1–G6 | Reproduce today's strengths and failures | Existing revisions | Baseline packet and untouched prose test |
| 1 · G4–G6 | Open a film and render a change without rerunning direction | 0 | F1–F4 with saved inputs and a verified replay |
| 2 · G2, G4, G5 | Revise a real camera, voice and prompt end to end | 1 | E3, E5, E9 and E11 with before/after movies and actual jobs |
| 3 · G1, G2, G5 | Give the chosen LLM creative responsibility for an unfamiliar script | 0, 1 | S1, S8, authored facts, inferred events, provider receipt and playable dialogue |
| 4 · G1, G3 | Build the room and missing props from the plan | 3 | S2–S3 and a set with working interaction points |
| 5 · G2, G3 | Perform a scene continuously and film it from multiple angles | 4 and measured sound | S4–S6 and a voiced rehearsal with an independently changeable camera |
| 6 · G1–G3, G5 | Get a watchable first cut through the regular launcher | 2, 5 | P1, S7, S9, untouched movie, actual cost and retained evidence |
| 7 · G4–G6 | Finish ordinary manual controls and test a fresh director pass | 6 | E1–E12, F1–F4 and the partner exercise through the user interface |
| 8 · G1–G6 | Demonstrate generality and serialized production | 6, 7 | R1–R5 with an unseen story, connected episodes, verified export and recovery |

This order puts a real edit and a real automatic film ahead of polishing every control. The language work in 3 can proceed alongside 2 once the folder boundary is established. If a component already passes the relevant test, retain it and move on. Do not wait for a complete asset catalog, custom editor or exhaustive animation vocabulary to attempt the first cut.

#### 0. Preserve a baseline and define the evidence

**Work led by** production engineering and review. **Use** existing films, first rehearsal and a separate plain-text brief.

- Record the checked-in source revision, any in-progress script or cue changes, installed capabilities, active provider, model and asset versions. Save exact invocation, seed, output folder and checksums for each comparison. Local output and Watch links may be absent on a fresh checkout. Mark such evidence missing and use a verified local equivalent.
- Keep the original Pump Four rehearsal as a failing reference. Save the [plain-language test](editable-production-checks.md#p1-pump-four) separately. Never turn the annotated rehearsal script into the automatic test input.
- Use the bakery camera comparison for opposing dialogue and room continuity, Last Caller for movement and a line across a reaction, and a completed series for reopen and extension. Record what each proves. A voiced rehearsal alone cannot certify H3 performance.
- Pick a previously unseen brief only after the feature works. Keep it outside development examples and model instructions. Record the human interventions, rerenders, time and energy of the existing route where measurable. Unknown values remain unknown.

**Advance** when someone can point to the exact working film, the exact failed stage and the test that distinguishes them. Archive input and media references before modifying code.

#### 1. Separate running the director from rendering the saved project

**Work led by** episode launcher and project persistence. **Start in** [episode_start.py](../TakeFive/generation/episode_start.py), [episodes.py](../TakeFive/generation/episodes.py), [casting.py](../TakeFive/takefive/casting.py) and [reuse.py](../TakeFive/takefive/reuse.py).

1. Give each user-visible production folder an explicit series, episode and selected predecessor. Keep one small saved index of its current inputs, stage files, render selections and last playable cut. Resolve paths relative to the production wherever feasible. Use existing verified media keys internally. Two different folders for episode one still mean episode one.
2. Separate **run director**, **save edits**, **render saved work**, **resume** and **open movie**. Opening and replaying exit before model selection, story compilation, paid planning or GPU setup. Rendering consumes saved decisions and explicit edits. An interrupted attempt resumes from the last verified stage without resubmitting already paid work.
3. Implement the [folder rule](#the-folder-rule) at the launcher boundary. Sibling names must be unique. Keep each production's review page, movie, inputs and chosen stage together. Reuse immutable material safely. A writable Blender file or prompt in one folder must never change another folder through a shared writable link.
4. Isolate the movie the user is viewing from the default predecessor used for the next episode. Verify where `current.json`, the Watch copy and the predecessor reference are updated. Give the filmmaker one obvious way to select the version to continue. Legacy projects retain their existing route. Keep already released children tied to the exact facts and assets they consumed.
5. Open a completed older revision in a fresh working folder. Read its actual selected take, stage and dialogue. Mark a missing input unavailable instead of inventing a reconstruction. Avoid migrating the whole output tree.

**Advance** on [F1–F4](editable-production-checks.md#folder-tests). Start with small fixtures containing saved edits, then use a real completed film. At this milestone exercise the launcher and persistence operations directly. Repeat through the user interface in milestone 7. A failed overwrite or a plain reopen that launches direction blocks this milestone.

#### 2. Prove selective editing on an existing film

**Work led by** editing UI, generation and reuse. **Start in** [dailies.py](../TakeFive/takefive/dailies.py), [story_audio.py](../TakeFive/takefive/story_audio.py), [story_pictures.py](../TakeFive/generation/story_pictures.py), [episode.py](../TakeFive/steering/episode.py) and [reuse.py](../TakeFive/takefive/reuse.py).

- Put three controls next to the current shot. Open its camera in Blender, replace a recorded line, and edit the motion direction. Show the actual values used in the selected take. Use the existing edited-stage, recording and shot-sample paths wherever compatible.
- Make a change forecast before expensive work. Separate estimated changes from confirmed ones. A new voice needs measurement before final timing is known. A camera edit needs new projection before deciding which portraits or surfaces it exposes. Offer inexpensive checks first.
- Compare effective inputs at each stage. Resolve dependencies by stable identity and local time, including neighboring handles, foreground actors, reflected objects, previously hidden props, shared backgrounds and audio bridges. Use the existing `changes.json` and `reuse.json` evidence, with the name of the change that caused each downstream job.
- Include actual edited data, selected asset versions, guide and recording hashes, provider/model settings, seed and relevant implementation versions in reuse decisions. Avoid invalidating every performance because a folder, display label or global edit timestamp changed. Verify retained files before use.
- Expose the selected version beside an alternate at the same scene time. Keep edits across a close and reopen. Confirm actual render jobs against the forecast. If the forecast was uncertain, say what was learned.

**Advance** after a real shot changes on screen, a different line is audible and synced, and a prompt change reaches the intended model. Keep the untouched shots byte-identical at the selected-take level. Demonstrate that a mix-only edit schedules zero photo and motion jobs. See [E1–E12](editable-production-checks.md#edit-tests) for later controls too.

#### 3. Turn the screenplay into an actionable production brief

**Work led by** LLM direction, casting and speech. **Start in** [compile_script](../TakeFive/generation/episodes.py), [director.py](../TakeFive/takefive/director.py), [scene_director.py](../TakeFive/takefive/scene_director.py), [prop_direction.py](../TakeFive/takefive/prop_direction.py) and [the provider client](../TakeFive/steering/openrouter_client.py).

1. Add a selectable production director to the normal episode route. Report what actually interpreted the story, designed the set, planned movement and chose coverage. Today enabling `Follow Blender` routes guides and scene direction. It does not itself select DeepSeek. A local prose planner followed by a cloud camera choice must be identified as that combination.
2. Use the existing DeepSeek integration as the first remote text director when explicitly enabled and funded. Offer a capable local model under the same input and validation rules. Preserve a clearly labeled rules path for older material. Never silently replace the user's selected director with rules and report LLM success.
3. Make direction guidance part of the running application. Adapt the [writer](../.agents/skills/takefive-script/SKILL.md), [director](../.agents/skills/takefive-director/SKILL.md), [staging](../.agents/skills/takefive-blender/SKILL.md) and [review](../.agents/skills/takefive-review/SKILL.md) practices into concise, versioned model instructions. The current [scene](../TakeFive/takefive/scene-direction.md) and [prop](../TakeFive/takefive/prop-direction.md) prompts are the actual starting point. Project skills guide Codex separately. Test the actual request and response without Codex present.
4. Supply a brief, prior continuity, selected overrides, relevant asset capabilities, supported geometry and motion operations, stage limits and a structured output format. The model should request objects by function and appearance, give relationships and measurable spatial intent, identify unknowns and propose visible alternatives. It may suggest new compositions of supported operations. Keep executable code, filesystem operations and unrestricted shell commands out of model output.
5. Preserve verbatim spoken lines and speaker assignments unless the writer asks for rewriting. Distinguish quoted speech from a suggestion such as “she thanks him.” Infer what an ordinary transaction requires. Give each event a source, participants, relevant objects, starting conditions, intended change, cue, end state and evidence the audience needs. Store story facts separately from inferred performance choices.
6. Keep structured screenplay directives as explicit author controls. Parse those reliably. On the prose path, the LLM resolves meaning, pronouns and unstated actions. Avoid requiring a verb from a trigger list to create a path, a transfer or a sound. A deterministic executor can implement a finite set of operations such as follow a path, reach, attach, rotate, release, make contact, play a cue and change a state.
7. For longer scripts, establish the episode outline and continuity first. Work in bounded scene windows with only incoming state, adjacent intent, unresolved tasks and relevant asset choices. Merge by ID and source span. Check for dropped lines, repeated actions, story changes and incorrect ordering before directing coverage.
8. Resolve cast versions, wardrobe and voices. Record or synthesize lines early enough to time the action. Preserve dry audio separately from ambience, music, door sounds and effects. Make a missing or changed line a visible planning error.

**Advance** when the intended production model, under an authorized run, produces a validated brief for natural prose and a paraphrase. Show the actual receipt, implied objects and actions, selected performers and audible lines. A recorded response tests parsing offline. Only a real invocation proves live routing.

#### 4. Construct a usable physical set from that brief

**Work led by** Production design and Blender engineering. **Start in** [asset lookup](../TakeFive/takefive/prop_library.py), [placement](../TakeFive/takefive/placement.py), [sets](../TakeFive/steering/sets.py), [furniture](../TakeFive/steering/furniture.py) and [prop rigging](../TakeFive/steering/prop_rig.py).

- Begin with functional requirements. A container may need a lid or opening, a grip, clearance, a shelf or an interior. A terminal needs a reachable reader zone. Identify which properties must read in a close-up and which can remain background detail.
- Let the director arrange a room using dimensions, orientation, anchors, adjacency, fixture placement, walkable paths, sightlines and distinct wall landmarks. Reuse an approved location version first. Offer existing kits as useful arrangements. Allow a new combination of walls, openings, shelves, equipment and supports when none fits.
- Prefer a suitable measured model from the [Blender library](../TakeFive/assets/README.md). Rank by function, silhouette, size, required motion, usable anchors and camera distance. If missing, construct a project-local model from a bounded description of shapes, materials, joints, parent relationships and interaction points. Give it a persistent ID, dimensions, origin, orientation, usable surfaces, contact targets, states and reference views. Allow a user-supplied replacement.
- Validate the complete geometry in Blender. Check finite coordinates, units, plausible footprint, support contact, overlap, reach, hinges, usable access on both sides and the visibility of required details. Enforce a practical complexity budget. A cheap proxy is fine when it communicates the intended action. A blank rectangle standing in for a required moving mechanism fails that test.
- Keep the set editable and stable through all views. Produce a plan view, a marked contact view, neutral product references and the actual stage. Reuse an accepted asset across shots and episodes. Make promotion to the shared library deliberate.
- If a required asset cannot be built, try one simpler physical construction or different coverage that still communicates the same action. Never omit the action, substitute a different payment method or pass a missing asset because the model output was valid JSON.

**Advance** after the shop and an unrelated room can be inspected in Blender from opposite directions. Demonstrate a new functional prop built without project-specific source code, usable contact targets and a clear path to perform the action. Save the model request and produced set for replay.

#### 5. Animate the performance once, then cover it

**Work led by** Blender animation, sound and cinematography. **Start in** [episode staging](../TakeFive/steering/episode.py), [object state](../TakeFive/takefive/prop_tracks.py), [Blender animation](../TakeFive/steering/blender_film.py), [timing](../TakeFive/takefive/story_audio.py) and [guide export](../TakeFive/steering/guide_bundle.py).

1. **Establish scene time.** Keep one timeline per uninterrupted scene. Use measured speech samples and a deterministic mapping to the existing 24 fps picture clock and 48 kHz mix. Save named moments for contact, speaking, reaction, handoff and departures. Reserve motion and speech handles before trimming. A shot is a view of an interval on this timeline.
2. **Plan paths and performance.** Let the LLM choose goals, pauses, relative timing, gaze, posture, gestures and movement. Calculate collision-free paths, travel times, orientations, foot placement, reach and hand targets in the stage. Preserve the previous position and heading even while someone is offscreen. When travel needs more time, change pacing or show a motivated time skip. Never silently reset to an entrance mark.
3. **Track contact.** Record the object, supporting surface or hand, its transform relative to that support, the contact interval, release, final position and resulting state. Respect occupied hands, grip orientation, articulated parts, weight and clearance. The hand leaves a counter differently from an object it picked up. At every frame there should be a physically plausible reason for the object to move.
4. **Attach sound to the action.** Bind a practical sound to the event that causes it, including repeated uses of the same object. Place a bell when a door starts moving, a scanner beep when the reader meets its target and a distinct approval tone after contact. Retiming the action moves its sound. Keep source, volume and manual offset editable. Let a practical cue ring over a cut.
5. **Select coverage after staging.** Give the LLM the performance, key moments, room layout, actor sightlines, desired tone and framing constraints. Choose what the audience should see at each moment, including held wides, singles, shoulder shots, inserts, camera travel and listener reactions. Evaluate alternatives against the actual geometry, using the narrow vertical crop. A tripod holds while people move. A track follows an intentional path.
6. **Keep a line independent of a cut.** Let one recording bridge a reaction without restarting or duplicating it. Only the visible speaking interval drives a mouth. Preserve listener silence and head turns. Check first and last syllables and adequate unseen handles.
7. **Bake and inspect.** Preserve editable cameras, named actors and objects, paths, poses, event markers and the stage. Derive per-shot guides, projected landmarks, target positions, occlusion evidence, contact frames and storyboard from that same performance. Include events briefly visible between first, middle and last samples. For intentional time jumps record the outgoing and incoming state and why it changed.
8. **Prove camera independence.** Move one camera in Blender, then move a cut across a gesture. Compare the same scene-time transforms, grip and sound anchors before and after. With no requested performance edit, all three must stay unchanged. Recompute visibility, guide images and coverage-dependent sound or speech inputs.

**Advance** when the [voiced rehearsal tests](editable-production-checks.md#scene-tests) pass. The audience should be able to follow the customer, the can, the card and the clerk. No required interaction can depend on a caption explaining what failed to appear.

#### 6. Review, render and deliver the untouched first cut

**Work led by** production, media generation and review. **Start in** [episode guides](../TakeFive/generation/episode_guides.py), [picture planning](../TakeFive/generation/story_pictures.py), [performance](../TakeFive/generation/performance.py), [camera checks](../TakeFive/generation/review_camera.py), [sync checks](../TakeFive/generation/review_sync.py), [review](../TakeFive/takefive/review.py) and [export](../TakeFive/takefive/social.py).

- Run cheap checks before large renders. Parse and validate the brief. Evaluate world state and contacts at event times, swept paths and the camera projection at critical frames. Check visibility of faces, mouths, required props, backgrounds, movement direction and target eyelines. An intentional occlusion can be correct. The requirement is that each important fact reads somewhere in its intended interval.
- Make visual review a bounded part of the automated path. Give a capable vision model compact, labeled frame groups with the relevant brief and expected evidence. Ask what is visible, where, when and with what uncertainty. Compare adjacent views and motion around contact. Verify with geometry and measured signals wherever possible. Keep the original observations and footage. A model that cannot inspect images should never sign off a visual test.
- Prefer local vision when available. Sending actual frames to a remote model is a separate data and cost decision from using text direction. With no permitted vision reviewer, run local deterministic checks, identify the missing visual checks and deliver a clearly marked draft if otherwise playable. Keep human viewing as the acceptance test for this development effort.
- Use the chosen Blender camera at actual shot times for opening photographs and any required ending frames. Include projected identity, wardrobe, object silhouette, wall landmarks, foreground occluders and gaze. Save both resolved photo prompts and reference order. A changing pose, actor path or traveling camera needs its true end state. Only use the opening image as a closing constraint when that pose genuinely recurs.
- Feed the same guide, reference images and clean timed audio into the existing native H3 route. Keep guided retries guided. Verify the actual model, guide source and selected take. Detect unexpected pushes, jumps, frozen expressions, a second person talking or reversed physical contact. A new endpoint can improve a shot or create a visible jump. Compare the middle of the action as well as the endpoints.
- Assemble the selected takes against the master mix. Keep captions optional and separate. Check duration, edit boundaries, speech, effects, continuity and playback on a phone-sized display. Save the first automatic cut, any internal retry receipts and findings before any manual improvements. Show unresolved issues at the correct time in the editor.
- Begin short, at preview resolution. Use representative hard shots to test production resolution before a longer run. A different resolution or model may produce a different performance. Retain both and recheck. Do not assume the preview certifies the final export.

**Advance** when Pump Four runs from unannotated prose through the real user launcher and passes [P1](editable-production-checks.md#p1-pump-four) on its own first cut. No hand-written camera plan, intermediate file repair, silent removal of a difficult action or manual substitution may count toward that result. Preserve failed trials, fix their earliest cause, and record the next fresh attempt separately.

#### 7. Complete the hands-on workflow

**Work led by** editing, production and usability. Extend the three working edits from milestone 2. Reuse the same project and preview controls.

| Stage | What the filmmaker should be able to do |
|---|---|
| Writing and timing | Read the interpreted action next to the source. Correct a line, pause, delivery, cue, shot duration or cut. A new interpretation of a rewritten story uses the folder choice. |
| Casting | Replace a performer or supply identity references. Change hair, clothing or accessories for the selected interval. Save a performer for reuse independently of this role. |
| Voices and sound | Audition another voice, import a recording, replace one line, alter timing, add an effect, move a practical sound or change music and levels. |
| Set and props | Reposition furniture, swap or resize an item, edit its grip and states, and save the set in Blender. Review reach and visibility from all affected cameras. |
| Performance | Adjust a path, glance, gesture, hand, target, release or reaction. Scrub the full event and the angles that show it. |
| Coverage | Move a camera, change focal length or movement, change the speaker or reaction angle and slip a cut while keeping the underlying action. |
| Photographs | See the source camera and generated photo together. Edit positive or supported negative instructions, import a replacement photo, choose a seed or change the endpoint. Keep mandatory identity, image bindings and timing visible. |
| Motion | Edit performance prompts independently of photography, compare takes, regenerate a chosen interval or shot, select a compatible guide, seed or installed model, and retain the chosen version. If only whole-shot rendering exists, show that cost before proceeding. |
| Edit and output | Trim handles, move the cut, choose a take, adjust the crop, mix or captions and export again. Offer playback of the previous retained take and the edited film. |

Add conversational help only over these working controls. “Make his reaction warmer and hold it half a second” should propose a change to the relevant acting and edit interval. If usable tail frames exist, try them before generating motion. If no reaction exists, explain the new shot or performance needed. A request to direct the entire film again always uses the folder rule.

**Advance** when both the user and a partner can complete [the filmmaker exercise](editable-production-checks.md#partner-exercise) and find the results after reopening. Record help requests as usability evidence. Correct the obstacle in the product before declaring independent use.

#### 8. Prove generality and series continuity

**Work led by** production and acceptance review. **Start in** [episode continuation](../TakeFive/takefive/extension.py), [casting](../TakeFive/takefive/casting.py), [episode launch](../TakeFive/generation/episode_start.py) and [review](../TakeFive/takefive/review.py).

- Run a paraphrase and a genuinely unfamiliar setting with a different interaction. Accept different creative solutions. Require preservation of authored facts and the same level of useful human control. If a scene triggers a new special case, repeat the test with a fresh unseen story after the general fix.
- Make two connected 20–30 second films from fresh writing. Carry a returning cast, a voice, a wardrobe interval, a distinctive room and at least one object with changed ownership or state. Demonstrate one mid-line cut. Start the second film from the chosen version of the first.
- Then produce two connected 60–180 second episodes, at least one minute each, through the same path. Include a return to an established location and a meaningful story consequence. Include one 120–180 second example before claiming the upper range. State the longest duration actually verified.
- Reuse a performer in an unrelated film and verify that the old costume, relationship and prop ownership stay with the previous role. Edit one episode independently. Continuing an alternate version must be explicit. A later published episode stays playable even if an earlier working folder is overwritten.
- Compare first drafts, revised cuts, alternative director folders, selected-take checksums, retry reasons, actual cost and independent use. Promote the new path only with visible, audible evidence. Keep the legacy launcher available for old work.

**Advance** when [the release checks](editable-production-checks.md#release-tests) pass. If a short works and the serial test fails, report the short result and the exact remaining gap.

### What changes on an edit

Use this table for the preview and tests. It describes intended behavior on **ordinary edits in a saved production**. An explicit director rerun starts fresh under the folder rule. Reuse compatible immutable inputs when appropriate, without bringing the old creative decisions into the new interpretation.

| User change | Recheck or regenerate | Normally preserve |
|---|---|---|
| Change the music, mix or captions | Mix, overlays, affected exports and playback | All stage, picture, performance and voice sources |
| Edit offscreen sound or speech | Sound, timing, cue alignment and any newly overlapping visible speech | Pictures if lengths and visible performance inputs match |
| Replace a visible recording | Measure speech, mouth and reaction timing, handles, affected guide intervals, visible speaker takes and mix | Room, cast, independent lines and compatible listener footage |
| Replace one voice for a role | Re-record its unoverridden lines and propagate the measured differences | Identity, outfit, other voices and compatible manual recordings |
| Change a face or hairstyle | References and all views that expose the change, including foreground, reflections and downstream frames | Voice, action and camera plan when dimensions and sightlines still fit |
| Change height, body or wardrobe | Relevant references, reach, contact, occlusion and affected footage | Other roles and independent intervals |
| Move one camera | Its framing, walls, sightline, reference choice, guides, photos, motion, edit and transition checks | Physical trajectories, contacts, measured audio and other angles when independent |
| Move a shelf | Paths, reachable anchors, changed backgrounds, dependent props, reflections, resulting views and possibly timing | Unaffected rooms, unrelated sound and shots with proven equivalent inputs |
| Change a gesture or transfer | From the changed event forward until physical state rejoins the saved state. Include later visible consequences. | Earlier shots and unaffected intervals |
| Edit a photo prompt or image | That reference and all dependent opening, closing and motion outputs | Voice and physical rehearsal unless the camera or physical intent changed |
| Change only a motion prompt or seed | Targeted motion, take checks, dependent endpoints, edit and export | Approved photographs, source audio and guide |
| Move a cut or reframe | Re-cut existing handles if they cover the new interval. Otherwise extend the affected sides. Check lip timing across the join. | Existing takes that still cover the action and keep the speaker assignment |
| Retry or reopen with identical inputs | Verify retained files, return saved results and report any missing dependencies | No new model or generation calls on a verified replay |

**Example.** You move the payment camera higher and to one side, change Lina's voice and ask for warmer lighting in the photograph of the refrigerator. The forecast should show three reasons. The payment insert needs a new view. Her visible line needs new speech and corresponding facial movement. Its duration may move a cut. The refrigerator image and footage that actually consume it change. The entry and exit stay as shot if their effective inputs match. The actual comparison must confirm or explain every additional render.

## Stopping Conditions

### When to continue, repair or stop

The default limits below are starting policies for evaluation, adjustable for measured results, machine resources and the filmmaker's chosen budget. They are cumulative across nested calls and restarts of the same attempt. One full director rerun is a deliberate new attempt, still governed by the user's spending limit.

| Condition | Response and limit |
|---|---|
| Valid interpretation, stage or take | Save it, keep going and skip optional polish. Avoid endless improvement loops. |
| Invalid or incomplete LLM response | Send the smallest concrete failure and relevant context for one correction per failed planning unit. Revalidate against the original text. A second failure leaves an identified unresolved item. |
| Invalid path, unreachable object or hidden action | Allow one targeted staging revision and one distinct camera alternative if relevant. Recheck the whole affected time interval. No repeat of the identical plan. |
| Bad photo or performance | Allow at most one targeted photo correction and one changed-input motion retry per affected shot, including existing automatic retries. Reuse good stages. A bad room needs a staging correction first. |
| Several shots fail for the same reason | Pause the affected batch, find the common input, correct it once and test one representative shot. Do not launch a separate expensive retry for every symptom. |
| Review uncertain or a single shot unresolved | Finish independent work within budget. Show the best playable draft with time-coded findings if possible. Mark any missing or substituted shot clearly in a review copy. A failed required action cannot pass the delivery test. |
| Missing provider, budget or sharing permission | Use already authorized alternatives only. Preserve the request and validated work, identify the affected step and support local resume. No silent paid call or uploaded image, voice or script. |
| Interruption, device failure or incomplete write | Resume at the earliest unverified dependency. Validate output and receipts before reuse. An ambiguous remote charge needs reconciliation before resubmission. Preserve the previous folder until replacement succeeds. |
| Author conflict or unknown creative choice | Infer ordinary details. Escalate only a choice changing explicit story facts, a genuine conflict with the requested edit or an authorization boundary. Give the filmmaker the affected beat and the smallest decision. |

**Spending.** Set a finite run limit for money, elapsed GPU time and total automatic corrections before generation. Display estimates from comparable local receipts when available. Reserve costs for work in flight, count failed requests, stop before exceeding the remaining allowance, report unknown estimates honestly and avoid treating previous one-off authorization as an ongoing budget. A cached plan or export should not require a fresh paid call. Local electricity is reported separately from provider fees.

**Release.** A plan, a voiced rehearsal, an intermediate photo, a file checksum and a successful test suite establish different things. A completed short needs a watchable first-run film. A completed editable workflow also needs the ordinary edits and both director destinations. Completion of the series objective additionally needs connected episodes and independent use. A limit reached with obligations outstanding means incomplete.

## Procedure Risks

| Failure that would matter | Prevention and recovery |
|---|---|
| The director becomes a second keyword parser | Require prose paraphrases and an unseen setting. Review the production model's actual event and layout choices. Preserve deterministic operations below semantic interpretation. |
| A plan reads convincingly but cannot be acted | Require contact targets, reachable paths, sightlines and a cheap rehearsal. Return the earliest failed precondition to the responsible stage. |
| A validated guide is ignored by the video generator | Compare real motion and contact against the guide at matching times. Track the model and actual references used. Preserve speech, continuity and necessary action when changing angle or simplifying coverage. |
| Strict controls produce stiff actors or jumps | Evaluate gaze, expression and movement alongside framing. Use a closing anchor only when the original pose belongs at the end. Validate speech timing and the middle of the motion. |
| An ordinary edit unexpectedly runs the director | Separate the buttons and execution paths. Assert zero full-director calls when rendering the saved project. A fresh director pass names the folder it will replace or create. |
| A fresh folder alters the prior film or its sequel | Isolate writable inputs. Verify the original folder after a new-folder run. Protect shared assets, predecessor facts and independent exports. Test interrupted overwrite on a disposable copy. |
| An estimated cheap change becomes a full rerender | Forecast from current inputs, recompute after actual timing and geometry, stop before unexpected major spend and reconcile predicted work against receipts. |
| A large rewrite delays the first useful film | Keep the old route working. Use one existing dialogue cut for the first edit, one new short for generation and one unfamiliar script for generality. Defer broad editor redesign, asset catalog expansion and unrelated effects. |

## Evaluation

Use the [acceptance tests and evidence sheet](editable-production-checks.md) for each milestone. **Start every review with the [goal](#objective).** Compare results at the same timecodes, inspect the actual movie with sound and ask a viewer who has never read the script what happened. Preserve the untouched first result separately from improved edits. Record when a person had to intervene. A failed automatic run followed by a successful hand correction is valuable editing evidence and a failed first-cut test.

**Planning evidence checked.** The existing episode route, model selection, skills and runtime direction prompts, stage and prop code, timing, revision checks, review controls and saved rehearsal were inspected. The camera check on the saved Pump Four revision reported the discrepancies above. The implementation, live directing calls, future rerenders, release suite and partner exercise are proposed work.

**Next owner.** Production engineering starts with milestone 0 and the folder tests. The first practical demonstration is opening an existing film, changing one camera, rendering just that selection and reopening it. The first automatic directing demonstration starts from the unannotated brief. Both are required to establish the core workflow.
