# DeepSeek as TakeFive’s scene director

This earlier plan covers the first direction pilot. The [editable production plan](editable-production-plan.md#build-order) extends the director's role to interpreting the script, designing the set and staging action before choosing cameras. Evaluate that work against the [core goal](editable-production-plan.md#objective).

## Objective

Turn a screenplay into an editable 9:16 scene where actors listen, react and speak naturally. Start with the front desk in The Spare Key. Preserve the writer’s words, names, cast, voices, wardrobe, set, prop ownership and explicit choices. Keep the normal one-command path and selective retakes. This is a proposed implementation plan.

The current camera_notes in TakeFive/generation/episodes.py chooses a lens and an ending description for each existing cut. The writer has already decided most of the coverage. Give DeepSeek responsibility for deciding whose reaction matters, what changes on screen and when to cut. TakeFive owns geometry, timing, validation and rendering.

## Procedure

### 1. Build one portable director skill

Ship a short, versioned set of text instructions and two worked examples alongside the application. Load it into the existing OpenRouter request so either partner can use it without a coding assistant. A Codex SKILL.md alone would not reach DeepSeek. Start with one scene request and three sections.

- **Performance.** Identify the change in what each character believes. Give the speaker one playable action and the listener a response. Allow stillness. Avoid repeated nods and decorative gestures.
- **Coverage.** Choose who the audience should watch on each line. Establish geography, favor offset eyelines, reserve a close-up for a change in understanding. Explain each cut in a few words for the editable plan.
- **Continuity and editing.** Track facing, gaze, occupied hands and prop state across cuts. Distinguish private render padding from a dramatic pause that belongs in the edit. Specify when dialogue continues over a reaction.

Prior art worth adapting

- [DirectorSKILL](https://github.com/wuwangzhang1216/DirectorSKILL) provides an MIT-licensed [directing skill](https://github.com/wuwangzhang1216/DirectorSKILL/blob/main/SKILL.md). Study its beat breakdown, blocking, coverage and repair checklists. Write a small TakeFive-specific version. Pin the revision and retain the license if incorporating upstream material.
- [The Virtual Cinematographer](https://www.microsoft.com/en-us/research/publication/the-virtual-cinematographer-a-paradigm-for-automatic-real-time-camera-control-and-directing/) shows how reusable camera rules can handle recurring situations. Implement a two-person conversation as Blender camera choices with tested fallbacks.
- [FilmAgent](https://filmagent.github.io/) connects script actions, actor staging and camera selection in a virtual set. Borrow the shared scene description. A single model can fill it for this pilot.

### 2. Make direction editable before rendering

In generation/episodes.py and takefive/screenplay.py add opt-in scene direction alongside the existing lens-only mode. Start with existing shot boundaries. Then allow automatic coverage of unmarked passages between writer-locked shots. Never invent dialogue, move a reveal earlier or silently replace an explicit camera instruction. For the pilot make a separate copy of examples/spare-key/01-front-desk.txt with the conversation camera instructions and tight delivery marks relaxed. Preserve the reference script.

Send only approved text, stable line and actor IDs, current marks, continuity facts and supported action choices. Use the existing cheap DeepSeek Flash configuration, cached requests and price limits. Keep media local. Scope the existing $1 authorization to the hotel scene, include previous spend, and check remaining allowance before each request. No paid fallback. Keep local/manual operation available.

Save the validated choices in a versioned director.json with a readable shot list. Example proposed beat before timing

```json
{
  "beat": "eli_disbelief",
  "lines": ["eli_rose"],
  "speaker": "Eli",
  "focus": "Eli",
  "coverage": "over_shoulder",
  "foreground": "June",
  "axis_side": "established",
  "actions": [
    {"actor":"Eli","cue":"before_line","action":"stop_adjusting_tie"},
    {"actor":"Eli","cue":"line_start","action":"lower_hand"},
    {"actor":"June","cue":"line_end","action":"hold_gaze"}
  ],
  "end_mode": "free",
  "reason": "Let us see Eli realize June knows who Rose was."
}
```

These are proposed fields. Advertise an action only after its Blender pose exists. If a hand starts at the tie, establish that position in the opening pose. Otherwise choose a supported reaction such as a gaze shift. Reject unsupported choices, broken prop transitions, duplicate or missing lines, and conflicting locks before GPU work. Save the source IDs, skill version, model and input hashes. Reuse unchanged beats by ID and dependencies. Recheck adjacent eyelines and carried poses after an edit.

### 3. Test performance timing before changing coverage

In takefive/story_audio.py and generation/h3.py derive frame cues locally from the actual voice recordings. Keep the same recording, seed, camera, opening image and endpoint mode for each comparison. Start with Eli’s first reply.

1. Use the existing tight take as control. It begins speech about two frames in.
2. Render one variant with 10 frames before and 8 after speech at 24 fps. Feed the padded recording to native H3 sync and offset the motion guide and prompt timestamps together. Trim picture and audio on the same clock. Preserve the first and last syllables. Compare the same spoken interval at normal speed and frame by frame.
3. Keep the better timing and add only the physical reaction. Hold a brief breath before “You held my hand” if it makes the line land. Keep that intentional pause in the edit.

If the buffer does not improve sync, inspect the actual speech onset, mouth movement and final trim before changing defaults. Keep LoRAs fixed throughout. Later test one compatible LoRA at a time against the chosen take.

### 4. Build coverage on one Blender set

In steering/episode.py and steering/blender_film.py use fixed floor marks, desk and window geometry. Compute the conversation axis from actor marks. Offer a shared wide, angled medium single, shoulder reverse, two-shot and insert. Project faces, foreground shoulder and key into portrait frame at start, middle and end. Check screen direction, headroom, occlusion and desk clearance. Fall back to an angled single if a shoulder hides the speaker.

In generation/story_pictures.py translate the chosen camera and poses into photographic references. Remove wall-only framing for shoulder views. Keep a foreground listener turned away with only one speaking face until multi-face sync is proven. Use Blender steering on supported REF2VA shots. FL2VA needs its own opening and performance prompt under the current graph. Use free endings for natural speech and hand contact, with matched ending images available for deliberate landings. Inspect the rendered preview before spending on full motion.

### 5. Pilot the cut and then generalize

| Story beat | Proposed coverage and performance |
| --- | --- |
| Arrival | Keep the stable wide. Eli walks to June. The counter stays fixed. |
| Recognition | Look past Eli’s shoulder. June recognizes him before she greets him. |
| Check-in | Three-quarter view of June looking down. Keyboard audible below frame. Cut to Eli as the revelation lands. |
| Rose | Over June’s shoulder. Eli’s hand stops and drops. He looks at June before answering. |
| You held my hand | Stay on Eli until the accusation, then let June absorb the end of his line. Keep her mouth still until her reply. |
| Room nine and payment | Brief shared view if both faces read clearly. Cut to the key moving from June toward Eli. Preserve sleeve colors and key state. |
| Challenge and reveal | Eli glances from the key to June. Reserve the tightest June framing for the final revelation. |

Implement reaction cuts only after a continuous audio track can span two shots without duplicating a line. Test one dialogue overlap first. Keep one uninterrupted speaker shot as fallback. Assemble the complete scene, then run a fresh two-person scene with different actors and an object to check that the skill generalizes.

## Stopping Conditions

- One initial planning call and at most one correction with concrete validation errors per scene, within the approved budget. On failure retain the last valid plan and show the unresolved beat. Never silently charge for a new provider.
- Allow one automatic camera fallback per failed composition and one targeted motion retry per failed shot with a changed input. Preserve accepted takes. Flag unresolved shots for review and stop further spending on them.
- Advance from preview to production only when geometry, dialogue coverage and continuity pass. Promote the mode to a default only after both scenes pass viewing review.

## Procedure Risks

A plausible direction can exceed rig capabilities. Restrict choices to supported poses. Two visible faces can confuse speech assignment. Keep a silent listener in profile or use a reaction cut. End photographs previously produced abrupt jumps on three hotel shots. Check within-shot changes separately from deliberate cuts. Cached poses can go stale when object ownership or a preceding gesture changes. Include those dependencies in reuse checks.

## Evaluation

Keep output/series/spare-key-desk/e01/fbdf23a1f5e06c38/film.mp4 under TakeFive as the baseline. The earlier comparison established that dropping three forced endpoints removed visible jumps. It did not establish that speech padding improves sync.

- Test the schema, exact line order and coverage, writer locks, cross-shot audio, prop transfers, camera fallback, cache reuse and spending limits.
- Compare the original and revised Eli clips without labels. Ask both viewers when he understands the news, whether his reaction feels motivated and whether any words look late or clipped. Review lip closures and releases against the recording. Mouth motion alone does not prove sync.
- Watch the final exports on a phone with sound, then muted. Require readable reactions, consistent eyelines, no unexplained jumps, no wrong speaker, stable room landmarks and a legible handoff. Record failures by timestamp.
- Save the script, plan, preview, final video, selected takes, actual model charges, GPU time and retake count. The first implementation milestone is the Eli timing comparison and a locally validated scene plan. No new render or model call was made for this design.
