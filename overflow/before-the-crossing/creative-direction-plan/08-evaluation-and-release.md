# 8 · Decide whether the upgrade earns its place

[Plan](README.md) / [Film and Studio](07-film-and-studio.md) / [Work packages](work-packages.md)

**Decision.** Would the writer and an unfamiliar viewer choose these films, can each partner make and edit one independently, and did it reduce the work needed to get there? An impressive render, a test count and a high self-rating answer different questions.

## 8.1 · Use a ladder of comparisons

Run the smallest comparison that can disprove the claimed improvement. Reuse verified results. Always label which variables changed.

| ID | Change | Hold fixed | Evidence to keep |
| --- | --- | --- | --- |
| A | Shared craft card on versus off | Story, provider, schema, seed, capability list | Exact model input, decision that changed and realized control |
| B | Original camera versus audition winner | Actor transforms, sound, lighting, time | Same-time stills, two moving edits, blind results |
| C | Plain versus dressed room | Layout, camera, actor, world timing | Landmark overlap, reachability, viewer recognition, competing distractions |
| D | Proxy versus skinned body | Same pose targets, scale, action, lens, light | Silhouette, joint shape, hand readability and cost |
| E | Existing versus directed acting | Same upgraded rig, recording and coverage | Gaze lead, listener response, weight, contact and effect on a viewer |
| F | Speaker hold versus reaction cut | Identical audio samples, acting and available coverage | Recognition time, correct listener, no clipped word |
| G | Baseline versus richer conditioning | Accepted angle, actors, prompt intent, model, seed, duration and sound | Actual graph inputs and film result. Record any unavoidable change. |
| H | Existing automatic path versus whole feature | Input, target duration and agreed resource envelope | First untouched movies and independent review, including failures |

A short isolated test can use one seed. For a decision to change a default, repeat stochastic comparisons with at least three predeclared seeds across at least two settings when budget allows. Report the count actually completed. Use identical model versions. If more than one factor changed, describe the combined result and avoid causal claims.

## 8.2 · Try to break it

- **Camera.** Put a foreground shoulder across the lips, aim the reverse at the wrong landmark, leave a shelf across a traveling path and mirror a known hand. Include a legitimate occlusion before a reveal and a purposeful stationary hold.
- **Motion.** Use a stationary object with a moving background, a correct returning tap, an impossible reach, a moving carrier seen through an insert, a very short seated actor and a tall partner. Check contact in the evaluated Blender rig and then on screen.
- **Sound.** Slip a cue, clip a final consonant, let a listener mouth someone else's line and deliberately move a cut beyond retained footage. Keep a clean control with a pause. Report the first frame of each problem.
- **Judgment.** Reverse candidate order, show duplicate views with different descriptions, include an attention-grabbing composition that loses the story, and simulate an uncertain response. Only visible evidence can decide the tie.
- **Recovery.** Remove a test asset, turn off vision, return an invalid candidate ID, exhaust a small allowance and interrupt after a completed take. Repeat identical choices. Never alter the user's only copy to simulate a failure.
- **Edits.** Move a shelf back, replace one line, pin and unpin a take, import a new portrait, change one camera in Blender, then change only the export mix. Check the [dependency table](engineering.md) against actual jobs.

## 8.3 · Measure the creative result

Randomize which film plays first. Preserve the mapping privately until notes are recorded. Match loudness, duration where relevant and playback size. Do not announce the enhanced variant or show the script before the first viewing. Use [one card per viewer](templates/viewing-card.md).

1. Play once at normal speed with sound. Ask for a retelling, a moment they remember and a moment that confused them. Record spontaneous answers first.
2. Play the other version. Ask which they would keep and why. Permit a tie. Ask whose behavior looked most alive and what they actually did.
3. Watch the relevant sequence muted. Test readable hand action, attention and intention. Separately inspect with sound for exact words, voice, lip movement, bridges, effects and natural pauses.
4. Compare matched frames at the timestamp of each problem. Identify the earliest wrong stage. Keep automation and human judgments separate.

**Proposed pilot decision.** Start with six pairs spanning action, dialogue and restraint, seen by two people independently. Report per-scene wins, losses and ties plus per-viewer counts. Look for a majority preference on at least four pairs, no loss of essential story comprehension, no new hard continuity failure, and no repeated preference for the control in a single shot class. Count disagreement separately. Twelve opinions from two people are exploratory evidence. If the result is mixed, ship the comparison tool as optional and keep the reliable baseline for that class.

## 8.4 · Satisfy existing promises

| [Release check](../docs/editable-production-checks.md#release-tests) | Required run |
| --- | --- |
| R1 | [Pump Four](../TakeFive/examples/pump-four/01.txt) and [its paraphrase](../TakeFive/examples/alternate-stop/01.txt) from prose. Also test raw sketch and saved geometry as separate variants. Keep the first failures. |
| R2 | Get an unfamiliar location and task after freezing code and prompts. No bespoke assets or advance coaching. The library and the photo shop are known examples and cannot be this test. |
| R3 | Produce two connected 20–30 second shorts, then two connected 60–180 second episodes with at least one 120–180 seconds. Follow the selected predecessor, same actors, voices, environment and an identifiable object. Check the full film and each join. |
| R4 | Execute [F1–F4 and E1–E12](../docs/editable-production-checks.md#folder-tests), including release-safe new folders and overwrite on a disposable branch. Both partners independently complete a new cut and the essential edits with the normal documentation. |
| R5 | Interrupt after a verified take. Resume with that take's exact checksum. Replay the finished folder with no generation calls. Reconcile all attempts against budget and spend. |

Report human assistance honestly. Task-specific coaching, changing an intermediate JSON, manually rescuing a weak shot or preparing special input invalidates a hands-off claim for that attempt. Keep the repaired version as a separate editing case. Scope release claims to completed tests.

## 8.5 · Measure effort and know when to stop

Record untouched first-cut yield, number of required human repairs, optional creative changes, active user minutes, camera candidates, actual model attempts, GPU inference seconds, Blender CPU seconds, provider receipts, elapsed time and cache hits. Normalize per finished minute alongside raw counts. Separate queue time, first-run asset preparation and paired research renders. Report GPU board Wh only where measured. Missing data stays unknown. Never infer an electricity bill.

Proposed rollout order is report-only, opt-in rehearsal, opt-in full film, then defaults by proven shot class. Each transition needs a stable replay, a better or equal first cut within the agreed allowance, no lost user edits and documented limitations. Pause promotion after any repeatable identity swap, lost story object, dialogue corruption, overwritten choice, unexpected remote request or runaway expense.

A downgrade selects the recorded earlier policy for future work. Keep new selections viewable and immutable, preserve current releases, and leave old projects on their original behavior until the user chooses to refresh them. Document the smallest failing example, its first bad layer and the next test in the run ledger.
