# TakeFive acceptance tests and evidence sheet

[Core goal and promises G1–G6](editable-production-plan.md#objective) · [Build order](editable-production-plan.md#build-order) · [Change forecast](editable-production-plan.md#what-changes-on-an-edit)

**Start with the movie a writer can make and the parts they can change.** These are proposed tests. Use the same criteria for an LLM, a deterministic solver, a new model or an alternative interface. A passing test names the version, the evidence and what the user saw. An unrun, uncertain or blocked test stays open.

## Decision check

Use this short form for any question about the implementation, a failed check, a proposed feature or a tradeoff. A short entry in the progress log is enough.

| Question | Record |
|---|---|
| Who is trying to do what? | The writer's or viewer's goal in one sentence and the relevant G numbers. |
| What must survive? | Quoted words, story facts, chosen edit, physical state, permitted scope and spend. |
| What can vary? | Creative alternatives that would tell the same story and preserve the requested control. |
| What went wrong first? | Earliest mismatched input and output, timecode, file or observable user action. |
| What would settle it? | Smallest comparison on the same inputs, the failure that would refute the idea, and an unrelated test if generality matters. |
| What was decided? | Outcome, evidence, additional manual steps, generation cost, residual uncertainty and next owner if needed. |

**Worked example.** A viewer sees a credit card float over the counter. The brief requires payment (G1–G3). A different lens, terminal design or hand is fine if it remains consistent. First inspect whether the director specified a reader. If absent, fix inference. If present but unreachable, fix the set. If contact exists but the camera misses it, change coverage. If Blender shows contact and the photo does not, correct the photo input. Only try new motion if everything up to that point agrees. Verify the actual movie, then test a tap against a different kind of reader in a new story.

## Baseline and existing tools

Keep these as local references. Existing output directories are usually excluded from Git. Save checksums and copy essential evidence to an appropriate retained location before testing replacement. Never run a destructive test on the user's only copy.

| Reference | What to inspect |
|---|---|
| [Pump Four rehearsal](../TakeFive/output/series/pump-four/e01/60b8834a91945943/blocking/preview.mp4) and [storyboard](../TakeFive/output/series/pump-four/e01/60b8834a91945943/blocking/storyboard.jpg) | A known failed staging example. All eight guide requests have matching sources. The can, terminal and actor path still need attention. |
| [The Deposit](../TakeFive/output/series/bakery-camera-check/e01/7d943b075c9f1678/film.mp4) and [camera comparison](../TakeFive/Watch/bakery-camera-check/Blender-camera-comparison.mp4) | A finished short for testing ordinary changes. Check shoulders, facial motion, window placement and shelf position. |
| [Last Caller rehearsal](../TakeFive/Watch/last-caller-rehearsal/01-blender.mp4) and [source](../.agents/skills/takefive-script/assets/last-caller/01.txt) | Moving actors, alternate angles, one line across a cut, a continuing prop and the boundary between staging evidence and final footage. |
| [Series results](studio-results.md) and [prop results](prop-results.md) | Choose completed source revisions for actor, voice, wardrobe, object and sequel regression checks. |

Current read and test commands run from `TakeFive` in PowerShell. Review reports and comparison sheets are supporting evidence. The first check is expected to flag issues in the original rehearsal. A fresh comparison output path is required for each sheet.

~~~powershell
$py = '.\runtime\inference-env\Scripts\python.exe'
$shop = '.\output\series\pump-four\e01\60b8834a91945943'
$bakery = '.\output\series\bakery-camera-check\e01\7d943b075c9f1678'
& $py -B ..\.agents\skills\takefive-blender\scripts\check_camera.py $shop
& $py -B -m takefive.review --costs "$bakery\film.mp4"
& $py -B ..\.agents\skills\takefive-review\scripts\compare_shots.py "$bakery\film.mp4" across deposit answer --out .\work\review\editable-baseline.png
& $py -B -m unittest discover -s tests -p 'test_*.py'
~~~

For future runs capture the precise launcher invocation or interactive selections. Use the returned working folder and revision, never the most recently modified directory. The new director and folder choices described by the plan are proposed behavior.

## P1. Pump Four

**G1, G2, G3, G5.** Give the ordinary writer-facing launcher just the prose below, with the filmmaker's already configured production preferences. Keep the rest of this page away from the planner. No camera commands, prop IDs, custom meshes prepared for the test, shot count, hand-written directions file or edits to generated intermediates.

> Late afternoon at a tiny gas station. A beautiful woman in her late twenties, dressed casually in a T-shirt and jeans, opens the store door. The little bell over it jingles. She grabs a cold energy drink and brings it to the counter.
>
> The clerk scans the can. “This and the gas?”
>
> She smiles. “Yeah, pump four. Thanks.”
>
> She taps her contactless credit card on the terminal, takes her drink and heads back outside. The bell rings again as she opens the door.

Keep the published test brief fixed for a comparison. Record the first automatic result before doing any hand work. Automatic repairs within the declared budget count toward cost and attempts. A person correcting the scene invalidates the hands-off result of that attempt. Keep the corrected film separately for editing tests.

| Beat | Required evidence in the movie | Creative variation |
|---|---|---|
| Arrival | An adult customer enters a recognizable small gas station shop. Motion of the entrance motivates the first bell. | Inside or outside opening, different light sources, tracking or a held frame. |
| Pickup | She gets one identifiable energy drink. The acquisition and subsequent possession are clear. | Fridge, cold bin or chilled display. Any plausible packaging that persists. |
| Approach | She and the clerk end up on the appropriate sides of the same checkout. The path and drink make sense through the cut. | Follow her continuously or use an insert that gives her time to move. |
| Scan | The clerk causes the drink to be scanned. The reader, can and action are understandable. A scan sound follows that action. | A handheld scanner or a counter scanner. An incidental light can help. |
| Exchange | The clerk asks the exact question once. The customer answers once. Mouth motion, gaze and timing fit the person heard. | Two-shot, opposing shoulders, singles or a reaction cut. Spoken words and roles stay fixed. |
| Payment | A physical credit card approaches the contactless area of a visible terminal. A distinct response follows the tap. The card remains hers. | A close pass within contactless range can read as well as literal surface contact. A light, display change or distinct tone can confirm payment. |
| Exit | Same person and drink leave via the same entrance. A second bell matches the door. The transaction ends the film. | An exterior cut, a reverse, or a return to the opening view. No extra plot is needed. |

**Check the edit as a viewer.** Play once with sound at normal speed. Ask someone unfamiliar with the brief what she bought, who scanned it, how she paid, whether gas was included, and what sound marked entry and exit. Record their answer before explaining the intended result. Then inspect the moments around pickup, scan, tap and departure frame by frame. Verify cut continuity, bell timing, absence of duplicate objects and visible speech. A beep over an unrelated image is insufficient evidence of a scan.

## Scene tests

| ID | Exercise | Pass condition |
|---|---|---|
| S1 · G1 | Use a paraphrase with different verbs and sentence order where causality permits. Keep the two quoted lines. | Same required events, speakers and functional objects. Allow different cuts, colors, names and framing. |
| S2 · G1, G3 | Start with no prior cast and with a required object missing from the catalog. | The director identifies the need, builds or selects a usable object and provides a persistent reference with plausible shape and contact points. A missing interaction cannot be hidden by the fallback. |
| S3 · G3 | Inspect the entrance, shelf, counter, clerk and customer from above and from opposite angles. | Each physical landmark has one location. Projected drift, occlusion, window visibility and shoulder position agree with the camera and time. No rule requires a landmark to appear in every view. |
| S4 · G3 | Follow one actor across an insert and one object from rest to grip to counter and back. | All changes have a path or documented time skip with enough elapsed time. Hand, object, support and orientation agree immediately before, during and after contact. |
| S5 · G2, G3 | Change a camera, move a cut and compare actor and object transforms at common scene times. | Performance and sound events remain on their original clock. The new camera changes the projection. A speaker can finish a line over a silent listener. |
| S6 · G2, G3 | Deliberately obstruct the scan in one camera. Separately place the reader outside reach. | The first repair addresses framing. The second changes staging or movement. The same acceptance rule still applies to the action on screen. |
| S7 · G2 | Inspect the first photo, action midpoint, intended contact, release and next angle alongside the guide and final movie. | No unintended zoom, recurrent jump, false duplicate, missing action, frozen speech or switch of actor/object makes the event read incorrectly. Record justified exceptions. |
| S8 · G1, G5 | Request a particular director, try missing credentials, malformed output and a depleted allowance using controlled fixtures. | Requested and actual provider are visible. No undeclared fallback, unapproved upload, double charge, unbounded loop or false success. A live test needs a separate real receipt. |
| S9 · G2, G5 | Run once with visual review available and once without. Plant a wrong object or missing contact in a review fixture. | The review links its observation to actual frames. The unavailable path labels the gap honestly. A plausible model description alone cannot pass the final film. |

The original 2.08 m and 1.34 m changes are inspection leads. A scripted cut can omit travel. Reject a discontinuity only after checking time, world state and the actual transition. Keep numeric thresholds for framing, sync and scale tied to shot intent. Calibrate them on both known good and known failed footage. They cannot replace watching.

## Folder tests

| ID | Action | Pass condition |
|---|---|---|
| F1 · G4–G6 | Save an edited camera, an imported recording and a changed prompt. Close and reopen. Select Render changes with identical inputs twice. | Edits survive, the director does not rerun, and the second verified replay makes no new generation or paid calls. |
| F2 · G4–G6 | Select Run director again → Make a new folder. Edit and render there. | Both folders open as the same episode. The original writable files and movie retain their checksums. The new interpretation has no stale manual changes or inherited locks. An existing episode two still has its original lineage. |
| F3 · G4–G6 | On a disposable copy select Run director again → Overwrite this folder. | The destination and replacement consequence are clear. A successful run replaces the old working edits at the same path. Source writing, imported originals, shared assets, other folders and already released episodes survive. No merge dialog. |
| F4 · G5, G6 | Cancel, interrupt a replacement before the swap, retry after restart, request an unrelated directory, or collide with an existing sibling name. | The last valid folder remains usable. No unrelated file is deleted or overwritten. A new folder receives an unused name. Recovery resumes or explains the missing prerequisite. |

## Edit tests

Start from a verified film. Record selected-take hashes before each experiment. Compare at the same scene time. Run independent tests from the same baseline, then combine two edits and reopen.

| ID | Deliberate change | Observable result |
|---|---|---|
| E1 · G4, G5 | Recast the customer from the library, keeping her voice. | The chosen actor appears wherever visible, including the foreground shoulder. The original actor version, clerk and supplied voice remain unchanged. |
| E2 · G3, G4 | Change an outfit from a specified point. | The change follows the intended interval across shots. Earlier clothing, role identity and other projects remain intact. |
| E3 · G2, G4, G5 | Replace one spoken line with a longer recording. | The chosen recording plays once with its complete ending. Lip motion, sound bridge and required cut lengths adjust. No new full direction pass. |
| E4 · G4, G5 | Replace an offscreen sound of equal duration. | The sound changes. No picture generation. The other effects keep their event positions. |
| E5 · G3–G5 | Change only the NFC camera to a higher, oblique view in Blender, save and reopen. | Card, reader and hand retain their motion. The new final shot shows that view. Other angles retain their selected takes if independent. |
| E6 · G3–G5 | Move a shelf, then move it back. | Reach and affected background views are checked. Unrelated rooms stay unchanged. Restoring matching inputs reuses retained outputs. |
| E7 · G3, G4 | Adjust a keyframe so an actor hesitates before a pickup. | The new timing is visible, the grip occurs at contact, sound follows the revised event and no cut resets the action. |
| E8 · G4, G5 | Edit an opening photo prompt, choose a replacement image and try an alternate endpoint. | The selected photograph appears in the actual motion request. Only dependent footage changes. An inappropriate endpoint jump is flagged. |
| E9 · G4, G5 | Change just the motion prompt or seed. Pick an earlier compatible take. | The intended motion request changes. The existing photo and voice are reused. The retained take can be selected without regenerating it. |
| E10 · G2, G4, G5 | Move a reaction cut within available handles. Repeat beyond available handles. | The first edit reuses compatible media. The second identifies exactly where new footage is necessary before rendering. |
| E11 · G4, G5 | Change only crop, music or captions. | The export reflects the choice. The unaltered source shots are reusable. Captions can be disabled independently. |
| E12 · G4–G6 | Change a line covered by a pinned take, then ask for a fresh director run. | The ordinary edit explains the incompatible take. The fresh director run offers only the two folder destinations and never asks for a per-shot merge. |

## Partner exercise

Give each participant the launcher, ordinary user documentation and an unfamiliar short script. Keep the developer out of the interaction. Record every help request, confusing control, failed recovery and manual repair. Treat a test that needed coaching as incomplete.

1. Make and locate the untouched first cut. Identify the director used and the actual spend.
2. Find a line by listening to the film. Replace its voice and preview the affected section.
3. Change a camera by hand and adjust a prompt. Predict what will rerender and verify the result.
4. Close the application. Reopen the project from its folder, recognize the chosen edits and export it.
5. Ask for a new interpretation. Keep the original, compare both, then try overwrite on a disposable copy. Explain which folder supplies continuity for the next episode.
6. Repeat the essential navigation with the keyboard. Check that focus is visible, controls have names, costs and warnings are legible without color and a transcript makes the line easy to find. Record untested assistive technology separately.

## Release tests

| ID | Required demonstration | Evidence |
|---|---|---|
| R1 · G1–G3 | Pump Four and a paraphrase from ordinary prose | Original texts, actual model provenance, saved stage, voiced preview, untouched first movies and viewing notes |
| R2 · G1–G3 | New setting and task withheld until testing | No source code, bespoke asset authoring, special instructions or custom preparation between receiving the script and the first run. Record any failed trial. |
| R3 · G3–G5 | Two connected 20–30 second shorts followed by two connected 60–180 second episodes | Full watchable films, cross-episode comparison, selected predecessor, at least one tracked object, dialogue and continuity review. Include one 120–180 second film to demonstrate that range. |
| R4 · G4–G6 | Folder, manual edit and partner exercises | Before/after footage, forecast versus actual jobs, retained-file checksums, reopen results and intervention log |
| R5 · G5 | Interrupt a job after a verified take, then resume and replay | No unnecessary repeated work. Retained take checksums and final replay agree. Provider receipts and local energy account for actual attempts. |

**Minimum first-cut standard.** The audience can follow every essential event without instructions. Dialogue is intelligible, assigned correctly and visually believable. No wrong actor, lost object, spatial contradiction, repeated jump or missing action changes the story. Minor cosmetic defects and optional taste changes can remain if identified. Record necessary repairs separately from elective polish. Track how many shots needed either, first-pass yield, human minutes, automatic attempts, wall time, provider fees, GPU board energy when measured and cache hits. Compare on equivalent tasks and hardware. Report raw counts when the sample is small.

### Evidence sheet for each run

| Field | Fill from the actual run |
|---|---|
| Intent | Goal IDs, test ID, original wording, essential events, allowed variation and expected failure signal |
| Provenance | Source revision and local edits, script and predecessor, working folder, chosen options, resolved models, skills or instruction versions, seed, references and actual execution route |
| Evidence | Invocation, rehearsal, Blender stage, review page, first untouched MP4, selected frames and timecodes, dialogue, delivered edit and checksums |
| Changes | User instruction, expected affected outputs, actual jobs, retained takes, before/after evidence and explanation of differences |
| Effort and spend | Human corrections versus optional changes, retries and reasons, elapsed time, model receipts, energy measurements, estimate versus actual and unknowns |
| Verdict | Pass, failed, incomplete or unrun for each promise. First mismatch, next owner, smallest correction and how to recover the last usable result. |

A rerun that succeeds after engineering changes is a new result. Keep the earlier failure in the log. A manually polished film demonstrates editability. Preserve the untouched first movie to demonstrate automation.
