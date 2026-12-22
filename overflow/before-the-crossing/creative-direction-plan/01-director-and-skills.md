# 1 · Give the director a reason to choose

[Plan](README.md) / [Baseline](00-baseline.md) / [Next · Camera audition](02-camera-audition.md)

**Deliverable.** Both a local run and an explicitly approved text provider can apply the same tested directing guidance. The writer can give a single paragraph, ask for a particular feeling, or prescribe an exact shot. The director can explain a choice in terms of what a viewer will see and hear.

## 1.1 · Establish the limits of creative authority

Keep four separate categories in the run record.

1. **Fixed facts.** Supplied dialogue, intended speaker, story events, order where causal, relationships, established continuity and the actual room. The brief may leave details unspecified.
2. **Filmmaker decisions.** Explicit direction, a chosen photograph, a kept take, a saved camera, an imported performance, a named actor or an exact layout. Preserve the scope of each decision. A sketch is evidence of relationships and scale estimates. A saved layout is deliberate geometry.
3. **Creative choices.** Point of view, pace, physical business, staging between marks, negative space, lens, light, cut timing and visual motifs. Explore these where the first two categories leave room.
4. **Preferences.** Optional examples and past choices with scene, episode or series scope. A writer's current direction outranks these. Do not infer a permanent rule from one selection.

If facts or explicit decisions conflict, locate the conflict by source segment and affected beat. Try another legal camera or path first. A physically impossible locked shot deserves an actionable warning and the last good version. A deliberately awkward composition remains valid when the writer asked for it.

## 1.2 · Make project skills and runtime prompts share the craft

Keep the four [project skills](../.agents/skills/) for people and coding assistants. Extract the reusable cinematic advice into a proposed `TakeFive/direction/` directory shipped with the launcher. The launcher must work if the user installs only `TakeFive`. It should never depend on the coding assistant's home directory.

| Proposed file | Purpose |
| --- | --- |
| `direction/index.json` | Explicit, versioned list of approved text files and relevant task IDs. Includes prompt budget and required schema version. |
| `direction/craft/*.md` | Eight short purpose-specific briefs, starting from [the cards](craft-briefs.md). Keep each independently testable. |
| `direction/examples/*.json` | Paired decisions with scene facts, a plausible weak choice, a stronger alternative and an observable reason. Use original examples. |
| `takefive/craft.py` | Load allowlisted excerpts, normalize newlines, bind role and task, and return content, version and digest. No execution, file discovery by a model or provider calls. |
| `takefive/intent.py` | Validate the creative brief and link it to established people, locations and event IDs. |
| `tests/test_craft.py` and `tests/test_intent.py` | Verify the actual prompt, source links, optional choices, precedence, fallback and invalidation. |

Change [the director skill](../.agents/skills/takefive-director/SKILL.md) to point to the shared directing, performance, cinematography and editing cards. Link [Blender](../.agents/skills/takefive-blender/SKILL.md) to design, doubles and continuity. Link [script](../.agents/skills/takefive-script/SKILL.md) to brief and casting. Link [review](../.agents/skills/takefive-review/SKILL.md) to criticism and evidence. Retain their run commands, editing conventions and inspection procedures in the project skills only.

Pipe the relevant excerpts into `Producer.ask` in [production_director.py](../TakeFive/takefive/production_director.py) before the existing request digest. Pass an explicit task family such as `coverage` alongside a numbered unit. Avoid deriving behavior from words in a story. Keep the task's output schema and supported choices adjacent to the guidance. Preserve `GUIDANCE` and input handling. Treat scripts, transcribed labels and asset descriptions as data. A model cannot request new paths or executable Blender code.

**First test.** Add a distinctive instruction to a test-only cinematography card. Capture the actual mock local and remote requests. Verify it occurs once in coverage and never in casting. Restore the original card and recover the previous request identity. No paid call is needed. Changing an agent's path or installation instructions should leave all runtime decisions unchanged.

## 1.3 · Ask for a single creative brief

Insert one initial call after `company` and source validation. Let `narrative` produce the ordinary event IDs. Resolve treatment decisions onto those IDs after actions are linked and before set design. No repeated script rewriting. Keep the first version small.

| Brief field | Example for the store | Consumer |
| --- | --- | --- |
| Audience experience | An everyday errand that feels easy and familiar | All departments |
| Point of view | Stay with the customer until the clerk checks the purchase | Staging, camera and editing |
| Starting and ending impression | A quick interruption, then a return to the afternoon | Performance, color and sound |
| Visual through-line | Door, cool metallic can, warm exit | Set and lighting |
| Moment that deserves extra care | Her hand takes possession of the can, then the card clears the reader | Blocking, coverage and review |
| Deliberate restraint | Allow the ordinary exchange to finish without a new plot beat | Editor |
| Protected details | Actual words, speaker, two bell events, one can, same exit | Validators |
| Alternate treatment | Observe the entire visit from the clerk's side of the counter | Camera audition |

Ask for two distinct ways to tell the scene only when the story leaves a real choice. A difference in point of view, reveal or relationship counts. Swapping adjectives does not. Pick a coherent treatment for the scene and identify up to three moments where an alternative might beat it. A small model may use one brief and one contrast. If the call fails, preserve extracted facts and use the existing coverage route.

## 1.4 · Make each creative decision executable

Every important beat needs an **audience question**, a **visible or audible change**, a **choice the renderer supports**, and an **observation that would disprove success**. For example, the clerk glances at the can, finds the customer's eyes and raises his brow a fraction. His mouth must remain readable during the question. If all three poses have identical gaze and brow transforms, the acting request has not reached Blender.

Pass the model a capability list derived from the loaded rig, current room, available contact targets, lens controls, stage of the production and locks. Offer feasible proposals and a reasoned hold. Require an explicit alternative when a favorite capability is unavailable. Keep constraints on the task precise. A default against symmetrical singles can yield to an intentional centered confrontation, subject to explicit user direction and feasibility.

## 1.5 · Keep the path economical and observable

Start with at most two cards per task, a target of 250–450 words each, one relevant example and the compact scene brief. Always preserve spoken text and current locks. When context is tight, drop extra examples first and record what was omitted. Keep one compact scene summary across coverage groups, including whose point of view was last seen and the last two camera setups.

A single model can cover all eight craft roles. Fold guidance into the calls already doing that work. Batch by scene. The local visual model can describe actual frames for the chosen text director. Send only authorized text to remote providers. Leave layout images, voices, frames and location photos local. Preserve explicit spend limits and the possibility of a completely local run.

Record card IDs, versions, source unit and event references, model identity, seed, request digest, selected alternative and one concise **visible reason**. Keep local evidence for audit. There is no need to store private model deliberations.

## Exit and fallback

Prove that a changed brief affects at least one realized choice on a controlled scene while dialogue, cast identities, possession and protected manual work remain unchanged. The same input plus a saved choice must replay without another directing call. If a new model ignores the fields or the card produces no visible difference, inspect what reached the model, the schema and the Blender adapter in that order. Keep the old path selectable until the visual comparison is persuasive.
