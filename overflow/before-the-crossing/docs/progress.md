# TakeFive production handoff

[Start with a text file](../TakeFive/WRITING.md) · [Exact commands](../TakeFive/README.md#produce-a-vertical-series) · [Render costs and checks](production.md) · [Original plan](implementation-plan.md)

## December 21, 2026 · Editable production

**Current authoring route.** New and revised scripts use DeepSeek, Blender and H3. The normal launcher read four camera cuts from the editable Jeep guide and rendered an eight-second local film. Each H3 clip used its Blender guide and preserved the cut length. The new path needs dialogue and continuity work. Studio continues to open saved cuts. [Movie](../TakeFive/work/direct-guide/film-74e84114783b370c/film.mp4) · [Sol handoff](sol/START.md)

The results below document the earlier editable-film pipeline and its saved movies.

| Production check | Current evidence |
|---|---|
| Write and direct | [Pump Four](editable-production-results.md#prose-only) and [Something Borrowed](editable-production-results.md#new-locations-and-actions) went from prose to vertical video. Dialogue, prop handling and camera cuts are present. The [sketch version](../TakeFive/Watch/pump-four-store/01-preview.mp4) keeps the drink upright in her right hand. Check the door push, apparent size and backgrounds. |
| Return to the same story | [Afterimage](editable-production-results.md#afterimage) has [two](../TakeFive/Watch/afterimage/01-preview.mp4) [shorts](../TakeFive/Watch/afterimage/02-preview.mp4), a [63.54 s third film](../TakeFive/Projects/afterimage/e03/cut-02/film.mp4) and a [135.38 s fourth film](../TakeFive/Projects/afterimage/e04/cut-01/film.mp4). Follow the [red envelope](../TakeFive/Watch/afterimage/afterimage-parents.jpg) across all four. Check its size and the hands at each cut. |
| Change one shot | [Moving a payment camera](../TakeFive/Projects/terminal-alt/e01/cut-01/film.mp4) changed only shot 7. [Editing and recovery](editable-production-results.md#editing-and-recovery) covers voice, cuts, footage reuse and interrupted jobs. |
| Verification | 385 tests passed. Local vision is advisory. Independent partner use and live paid direction still need separate evidence. |

[First-run guide](../TakeFive/STUDIO.md) · [Commands, films and costs](editable-production-results.md) · [Goal](editable-production-plan.md#objective) · [Acceptance checks](editable-production-checks.md)

<details>
<summary>Implementation log and earlier attempts</summary>

- **0 · Baseline.** At `4763533`, 219 tests passed with the earlier uncommitted practical sound cues in the working tree. The [reference film](../TakeFive/output/series/bakery-camera-check/e01/7d943b075c9f1678/film.mp4) passed review (143 frames, two lines, SHA-256 starts `7418f507`). The saved Pump Four rehearsal still flags two mark gaps and two prop framing issues. [Local measurements](../TakeFive/work/editable/baseline/) include the original hashes, test log, review and matching frames. Use [this unannotated input](../TakeFive/examples/pump-four/01.txt) for the new run. The separate structured draft under `scripts` is historical.

- **1 · Working folders.** Nine local tests covered creation, verified replay, isolated new folders, deliberate replacement, interruption before and between swaps, foreign files, saved imports, concurrent edits and predecessor protection. Imported The Deposit into `Projects/bakery-camera-check/e01/cut-01`. Reopening returned the exact original film without starting generation. A completed movie and editable Blender copy live in the working folder. The selected renderer revisions under `output` supply the original direction and take evidence.

- **G2, G4 · Sound events.** Voice stems now exclude timed practicals. Each sound has an event ID and sample offset. Three focused tests cover timing, a replacement WAV with a second event in the same shot, and rejection of invalid events. The shop bell, scanner and confirmation sounds are selectable assets. They do not interpret story text.

- **2 · G4, G5 · Editing The Deposit.** On `7d943b075c9f1678`, E9 performance direction regenerated only shot 2 (`b47d6cc760d8f3cc`). A saved Blender lens edit from 42 to 36 mm regenerated only shot 1 (`821b4edfbeb05162`). E3 replacing Cal’s recording extended the finished cut by 11 frames and changed only shot 3 (`9324a1a9bc822393`). Inspected matched frames and heard the entire replacement. Cal briefly glances past his partner. E4/E11 chime and crop (`29c2b41f954c5eb2`) selected all three existing takes. Each forecast agreed with the selected clips. Reopened cut 03 with zero generation. All 237 tests passed. [Local evidence](../TakeFive/work/editable/) includes contact sheets, audio and logs. The four independent copies are under `Projects/bakery-camera-check/e01`. The original revision is unchanged.

- **3 · G1–G3 · Production direction.** The compact Qwen run assigned both lines to the wrong person and lost physical operations. Local Gemma 4 26B A4B produced a complete inventory and chronological actions from both [original](../TakeFive/examples/pump-four/01.txt) and [paraphrase](../TakeFive/examples/alternate-stop/01.txt) after source paragraphs, sound options and legal movement operations were included in the actual model input. The director received no acceptance checklist. The original timed at 635 frames, the second version at 588. The latter needed one automatic retry on a place name. The original dry dialogue and effects were auditioned. [First plan](../TakeFive/output/series/pumps-at-sunset/e01/43c68b07e3dfcc4e/production.json) · [Second plan](../TakeFive/output/series/last-stop-test/e01/892853b2a9707785/production.json) · [Local model evidence](../TakeFive/work/production-direction/sessions/). Seven focused tests passed, including path clearance, property ownership and authorization failures. USD 0. Neither plan alone establishes a watchable film.

- **4–5 · G3, G4 · Physical rehearsal.** The [nine-shot rehearsal](../TakeFive/output/series/pumps-at-sunset/e01/9fcad17dcb8eaa1c/blocking/preview.mp4) binds armatures, objects, grip targets, furniture, door and cameras in [one editable stage](../TakeFive/output/series/pumps-at-sunset/e01/9fcad17dcb8eaa1c/blocking/stage.blend). First pass exposed a floor-relative reader height and a hard-to-see card. Fixed both at generation. [Contact report](../TakeFive/output/series/pumps-at-sunset/e01/9fcad17dcb8eaa1c/contacts.json) measures 8 mm clearance at frame 451. Visually checked the active reader and both hands using the Blender frames. Six physical checks and all 250 unit tests passed. Arm extension on the entry handle still deserves review. First full film started without hand changes to any generated file.

- **6 · Camera and speaker checks.** The first unassisted Pump Four run, `pumps-at-sunset/e01/9fcad17dcb8eaa1c`, completed in 1,277 s (26.46 s film, 33.318 measured GPU Wh). It fails the viewing test. The customer turns into a different performer for her line, a scanner points backwards and the exit is ambiguous. Preserve this cut. Local Qwen vision comparing the cast cards caught the wrong subject in shot 6 and accepted the clerk in shot 5. A shared, bounded photo retry now uses that evidence. Silhouettes, offscreen dialogue prompts, shoulder placement and reach limits follow the staged actor. In the separate writer-supplied shop, a counter-relative lens cleared the occluded payment seen in `c93b54f289643559`. Verified the approach, green light and release in `40288eb491d4459f`'s Blender rehearsal. All 250 existing tests and four new visual tests passed. Final picture review remains separate.

- **Writer’s set · optional sketch.** `--floor-plan` accepts a measured layout or a sketch with `--floor-note` and `--room-width`. The transparent PNG supplied in conversation is kept outside Git. [The worked example](../TakeFive/examples/pump-four/README.md) records the 7.6 × 4.75 m interpretation, the estimated scale, and the difference between estimated and reviewed layouts. The director maps prose to measured stations. Navigation respects diagonal footprints. The standalone HTML overlay includes the sketch switch, staged route and a downloadable layout. A 602-frame Blender rehearsal verified access, speech angles and card contact. The first automatic picture reading mixed up a jamb and stock, so label transcription, geometry and stage assignment are now separate. Full suite passed 260 tests. Keep the unassisted prose and the supplied-layout experiments distinct.

- **Editable rehearsal, local limits and review** · The hand-interpreted store layout reached a [25.08 s cut](../TakeFive/Projects/pump-four-store/e01/cut-03/film.mp4) in 1,168 s with 30.35 board Wh and native H3 speech. The reader, two voices and NFC tap are legible. The can and background drift during travel and the film is a trial, separate from P1. [Another rehearsal](../TakeFive/Projects/pump-four-store/e01/cut-02/rehearsal.mp4) moved a shelf, retimed contact, changed costume and voice from a beat, and looked down on the card. A real PNG test assigned the diagonal counter before dressing the store and kept the restroom arrow separate. Added per-attempt inference and correction receipts, frame evidence and advisory checks, a renderer refresh and protection for stage and script changes during replacement. 271 local tests passed.

- **Sketch layer and physical carry** · [Edit Pump Four](../TakeFive/Layouts/Pump-Four/layout.html) or [place the transparent 1152 × 720 overlay](../TakeFive/Layouts/Pump-Four/layer.png) over the drawing. A hidden Chrome session exported the RGBA layer, moved a shelf by keyboard and downloaded the edited JSON. Script-only photography now names the location, labels stock racks and follows the projected turn. The exit faces along the outbound path, verified in the paraphrase rehearsal. 272 local tests passed.

- **Physical continuity and shot clearance** · The automatic [sketch rehearsal](../TakeFive/Projects/pump-four-drawing/e01/cut-02/rehearsal.mp4) clears shelves in shots 1, 3 and 9 by bringing the camera forward with a wider lens. The room, cast and timing stay fixed and an explicit lens edit wins. The first photo-shop script exposed a duplicated action between groups and an envelope starting on a surface before a placement. Updated the group boundaries and initial support from the physical operations. All 281 tests passed. The earlier [second prose cut](../TakeFive/Projects/pumps-at-sunset/e01/cut-03/film.mp4) keeps the speakers but loses the shop during travel. Its appearance and exit remain comparison failures.

- **7 · Local Studio** · [Open Studio](../TakeFive/Open-Studio.cmd) and [writer guide](../TakeFive/STUDIO.md). A browser test loaded the real PNG and story to a new production, opened the linked set, played a 25.08 s movie, auditioned 1.43 s of alternate speech and saved a voice, lens and motion direction on a separate copy. All eight editing sections, a forecast, explicit overwrite destination and a 390 px viewport checked. The older renderer correctly shows a possible recheck of all nine shots. Independent partner usability remains untested.

- **Episode handoff** · On an immediate continuation, keep the final marks in the saved room, retain set dressing and held objects, and let the director resolve new descriptions against named props. A later scene can reset marks. On a walk, use the destination Blender view as image one and describe only the final position for that photograph. The earlier shot 1 repeated the door instead of showing the shelf. Four focused checks and the entire 285-test suite passed. Film verification in progress.

- **Continuity in production** · The [first raw sketch movie](../TakeFive/Projects/pump-four-drawing/e01/cut-03/film.mp4) runs 25.08 s. It took 1,238 s and 30.872 GPU Wh. Local Whisper recovered both lines, the minimum AAC match was 0.9994 and measured mouth offsets were +1 and −2 frames. The camera correction reached a shelf instead of reproducing the entrance in the end photo. The scanner light and payment read clearly, but the two pickups are weak. Use the same destination-first reference order for prop transfers. Later action groups now see earlier operations, and first contact follows the last known set-down. A stationary reaction cannot introduce a phantom worktop.

- **Editing actual handles** · [The Deposit, revised angle change](../TakeFive/Projects/bakery-slip/e01/cut-01/film.mp4) moved the first cut from frame 48 to 53 with the same three H3 takes and an unchanged mix (SHA-256 starts `655fbb0f`). All three clips came from cache. The +12 forecast stopped before generation, reporting the four missing frames beyond the eight available. New H3 speech generation can retain a second, untrimmed copy of the decoded batch. Stored recordings and the voiced rehearsal keep their own timing. All 292 tests passed. The corrected [entrance and exit](../TakeFive/Projects/pump-four-drawing/e01/cut-04/film.mp4) kept five of nine clips, 16.811 Wh, 0.9994 minimum audio match. The take at the shelf needs improvement.

- **Describe an edit** · The local director turns a note about one shot into proposed edits. A real browser trial asked for a warmer reaction and half a second longer on the clerk. It proposed an acting change plus 12 frames and waited for Save. Navigation stays on the selected cut. Tests for scope, unrecognized changes and invalid proposals are part of the 295 passing checks.

- **Screen direction and moving props** · In Afterimage the director originally placed a window behind the photographer. Asking which wall was behind each named performer produced the [intended rehearsal](../TakeFive/Projects/afterimage/e01/cut-03/rehearsal.mp4). A first film test revealed copied end poses during lifts and releases, although the Blender envelope moved 53% of the image width. Endpoints now use the destination guide and product. One alternative is allowed when projected travel is at least 0.12 and less than 5% of the photo changes substantially. All four known near-copy pairs trigger the check, including the 4.37% shelf example. Protected photos remain untouched. All 300 tests passed. Actual re-render under review.

- **Pinned original in a renamed production** · The test copy `folder-trial/e01/cut-01` lost access to its pinned entrance because the renderer searched only the destination series. Permit the exact verified import as well as revisions in this episode. Forecast now keeps shot 1 with a new recording, acting prompt and lens on shot 6. Seven edit tests passed, including a refusal to use an unrelated path.

- **Measured sketch editing** · [Set plan](../TakeFive/Layouts/Pump-Four/layout.html) now includes two-point resizing, room scale, height, adding and removing features and undo. In Chrome the editor exported the 1152 × 720 transparent layer and a test copy at 8.32 × 5.20 m. All nine fixture centers, footprints and orientations agreed with the set builder within 2 mm. [Blender rehearsal](../TakeFive/Projects/measured-store/e01/cut-01/rehearsal.mp4) used the saved 1.548 × 0.712 × 1.07 m island. The writer’s original estimate remains 7.6 × 4.75 m. Independent fresh direction in `folder-trial/e01/cut-02` started with no edits, and all ten files in cut 01 retained their original checksums.

- **Oblique cameras and object scale** · Both [store](../TakeFive/output/series/pump-four-store/e01/d0a0e5c1bb11fda4/blocking/preview.mp4) and [alternate](../TakeFive/output/series/folder-trial/e01/97bde052b27e2ef2/blocking/preview.mp4) rehearsals have 9 angled shots. In the store, measured pitch spans 5.14°–41.41°. Dialogue opens 34° and 21° off the actors’ faces, the scanner view tilts 30°, and the 13 cm can occupies 6–8% of frame height at the shelf. A camera obscured the final grip in the first rehearsal. Moved it to the reaching side. Both rehearsals now clear the ray checks. Photo prompts carry measured size and orientation and use shelf neighbors for scale. Generated shots still need inspection. All 306 tests passed.

- **R5 · Interrupt, resume and replay** · A two-minute allowance stopped [The Deposit](../TakeFive/Projects/resume-trial/e01/cut-01/film.mp4) before submitting shot 3. Raising it to 20 minutes submitted only shot 3. Shot 2 retained SHA-256 prefix `52a57df6` and the final film replayed with zero jobs and unchanged `e6824734`. Studio and `review --costs` report 5.2679 Wh for the five measured stages, including the interruption, and 2.619 Wh on the final run. The activity log now announces generation only after budget approval. Verified all editor sections, mobile width, voice preview and 307 tests.

- **Angled retakes and contact** · The old portrait retry still asked for a frontal face. It now keeps the guide side and camera tilt. Rebuilt legacy handoff and insert cameras also look diagonally down. The first [library trial](../TakeFive/examples/overdue/01.txt) received the right action, but a tool operated by pressing inherited an aiming grip. The [new rehearsal](../TakeFive/Projects/overdue-check/e01/cut-01/rehearsal.mp4) derives the working face from the directed action. The tool reaches over the book, travels 116 mm vertically and lands at a measured gap of 0 mm. The NFC test retains its 8 mm clearance. All 309 tests passed.

- **Conversation eyelines and folder replacement** · Maya’s projected gaze crossed the lens in the [paraphrase](../TakeFive/output/series/last-stop-test/e01/20b81234bf90951e/blocking/preview.mp4) as the actor reset to the counter at the cut. [Head turns now track the actual partner](../TakeFive/output/series/last-stop-test/e01/5e09d05dde9a56e9/blocking/preview.mp4). Her measured angles are 14.0°, 14.1° and 14.0° at the start, middle and end. Leo stays near −41° with the same marks. All 310 tests passed. Overwriting the disposable alternate folder cleared its edits and left the ten original files unchanged. [Trial evidence and commands](editable-production-results.md).

- **Handoffs and protected edits** · A fresh [dressing room script](../TakeFive/examples/last-curtain/01.txt) stopped in Blender when a key snapped to the actor’s hip. The [rehearsal](../TakeFive/Projects/last-curtain/e01/cut-01/rehearsal.mp4) now measures both hands at the same point 1.27 m above the floor on frame 87. Closing the fingers on an already held prop keeps ownership. The library trial rejected a dialogue edit against shot 2 and explained how to release it. Its original movie stayed intact and a fresh director folder had no edits. In the store, moving a shelf 8 cm shifted the pickup mark and hand 8 cm too. Reverting recovered the original frame and mix checksums. All 313 tests passed.

- **E8 · Imported photos.** Checked a deliberately incompatible pair in `photo-trial/e01`. Forecast warned about the locked view in `ea44c2d9ed4e9942` before video. A pair taken from the same library shot cleared it in `63fc84ff9aaaa717` with both file hashes intact. The warning compares broad pixel changes and can also fire on a large lighting change. It never replaces the selected images. All 315 tests and the Studio JavaScript syntax check passed. Verification against the actual motion request follows separately.

- **R4 · Keyboard.** Fixed the skip link losing the project on reload, kept focus through voice edits, named each Save and Revert action and loaded the line duration. A [keyboard pass](editable-production-results.md#editing-and-recovery) through a separate copy in Chrome found the intended line, changed and reverted the setting and reopened the project. Four Studio tests passed.

- **R3 · Afterimage 1.** The [first short](../TakeFive/Projects/afterimage/e01/cut-06/film.mp4) runs 24.33 s. Five dialogue shots show mouth motion and the final line from Mara crosses to Theo mid-sentence. The envelope is visible through the pickup and her next speech. Two automatic motion retries. GPU stages measured 35.84 Wh. [Inspection notes and residual issues](editable-production-results.md#afterimage) cover timing, fabric and countertop variation.

- **G3 · Items beside the action.** Blender now checks actual visibility for inserts as well as faces. The payment view used to drop the design once another object was the subject. [Before, guide, after, scan](../TakeFive/work/editable/can-during-payment.jpg) shows a standing silver and teal can beside the reader in `24f31af1b60a7dbe`. The extra screen in the background remains unexplained by the guide. All nine shot pitches measured 5.14°–41.41°. Seven targeted tests and all 316 tests passed.

- **G3 · Foreground.** A low counter in a close shot was disappearing from the description even though its top projected into frame. Dialogue now gets the visible fixture’s finish from the same room, with coverage limited by the projection. The [next rehearsal](../TakeFive/Projects/afterimage/e02/cut-01/rehearsal.mp4) retained the exact room, both marks, the envelope with Mara and six reference hashes. The camera sees the cream surface in five of the six speech views. All 317 tests passed. Actual photography remains a separate check.

- **G2, G5 · Sound timing.** Movie review checks the two shop bells, scan and payment tones at their scheduled samples in the decoded soundtrack. In the drawing trial all four matches were above 0.99. Extensions now retain earlier cues and shift new cues by the exact retained frame count. All 318 tests passed, including a quarter-second timing error and an encoded extension.

- **G2, G3 · Visible hands.** In the [angled store film](../TakeFive/Projects/pump-four-store/e01/cut-04/film.mp4) the upright can changed hands on exit. The new moving camera checks the carrying side against furniture along the route. The free hand reaches the door at frame 566 instead of opening it from a distance. In Afterimage 2, [Mara's hand](../TakeFive/work/editable/after02-grip-rehearsal.jpg) now brings the envelope inside the lens. Only camera 1 changed. All 321 tests passed.

- **G5 · Forecast checks.** Studio now verifies unchanged clips before claiming reuse and explains missing footage. The store rehearsal alone showed nine checks, the completed cut three changed recipes and the protected camera edit just shot 7. Confirmed a corrupted clip loses its reuse prediction. All 322 tests passed.

- **G2 · Speech timing.** A wide mouth in silence together with inverse voice alignment flagged one of 208 distinct speaking takes. The [bridge into Theo’s reaction](../TakeFive/work/editable/af2-bridge-onset.jpg) starts early. Strong disagreement now triggers a second native H3 take under the normal retry limit. A lag estimate alone does not. All 324 tests passed in the working tree.

- **Wardrobe at both ends of the shot.** The local cast plan now records sleeve length per costume and generates a reference showing both forearms. The Blender arms and photography use that same choice. 324 tests passed. [Lot Nine](../TakeFive/examples/lot-nine/01.txt) first failed twice on a paragraph for a room name. A bounded name in the model schema recovered the unchanged script. [Rehearsal](../TakeFive/Projects/lot-nine/e01/cut-01/rehearsal.mp4) confirms the two sleeve lengths and also exposes two failures, a false sitting action and an immobile case. No motion inference spent on that attempt.

- **Measured store and two shorts.** [Results and commands](editable-production-results.md) now include the 25.08 s angled store film, 576 × 1024 dialogue and contact samples, and the two 24 s Afterimage films. The cash register insert keeps the drink upright. Six shots carried forward into the revised store cut. The exit grip still needs review. Episode 2 preserves the red envelope, room, cast and voices. Its extra performance comparison kept the same movie hash with an early mouth opening on line 3. Verified 49 local evidence links.

- **Operated props and glances.** 331 tests passed. [Lot Nine rehearsal](../TakeFive/Projects/lot-nine/e01/cut-02/rehearsal.mp4) from the unchanged prose dropped both false sits. [The actor's right hand follows the catch](../TakeFive/work/editable/lot2-hinge.jpg) along a 12.07 cm arc. In Blender 5.2 the saved cover reached 102° and stayed there through frame 250, with zero base shift. [The two glances](../TakeFive/work/editable/lot2-looking.jpg) use the prop's actual position. A run launched before the gaze function was added needed a restart due to a stale Python import. Reopening reused local direction. Only build-mode cases, boxes and books support this new operation. Contents other than the empty lining or page block remain photographic direction.

- **Preflight tabletop framing.** The first prose camera overlapped the projected drink and payment device by 3.88 pixels at guide scale. [The same staging with an adjusted camera](../TakeFive/work/editable/measure-table-angle.jpg) has 9.67 pixels of clear counter. The original high angles in the sketch and paraphrase already cleared 4 pixels and stayed unchanged. Selection checks physical footprints, projected height and camera pose. 333 tests passed including the travelling grip checks.

- **Review the selected performance.** Studio and `takefive.review --costs` now retain camera and timing concerns from the selected performance when neither automatic attempt resolves them. [Browser check](../TakeFive/work/editable/afterimage-review-ui.png) verified direct navigation to the motion tab at frame 257 in Afterimage episode 2, then navigation back to a retained uncertain visual observation. 334 tests passed. Estimated lip offsets measure correlations and need a viewer's judgment.

- **Review the guide in sync.** Studio's [Compare view](../TakeFive/work/editable/compare-studio.png) plays the Blender rehearsal muted alongside the movie. Both reached frame 428 on Contact and matched times on pause after looping. A sampled moving frame differed by 0.24 frames in Chrome at 1450 px and 0.43 at 390 px. Switching to the rehearsal unloads the second video. A simulated three-frame cut shift hid the comparison. [Studio instructions](../TakeFive/STUDIO.md).

- **Rear views can inherit a filmed grip.** A checkout walk looked right from the front but put the drink beside a disconnected arm on departure. Where the guide shows the right hand carrying and the left opening the door, the closing photograph now references the original grip and the new Blender pose. A more frontal shot keeps its portrait reference. Verified both choices in the 334-test suite. The new exit is under visual review.

- **Camera instructions agree across workflows.** In both complete screenplay examples in the writing guide, `locked tripod, angled down from one side` produced a stationary Blender insert and a tilted, oblique motion prompt. The prose workflow already asks for offset, pitched views. An intentional top-down sketch still defines the floor plan.

- **Hinge direction now follows the lens.** Lot Nine opened cleanly but the catalog image influenced the front edge and added a white cuff. Blender now measures the actual hinge and opposite edge in each camera, including edited angles. For a case on furniture each photo gets its own guide, the measured screen directions, size and empty foreground. A case held in a palm keeps its grip. The forecast changed just shot 1 of 5, projecting the rear at 57.2% across and the front at 41.6%. All 335 tests passed. Checking the rendered result separately.

- **Afterimage episode 3 runs 63.54 seconds in rehearsal.** The first recording timed at 56.21 s. Three lines in the source now connect the date on the wedding order to the funeral. The local director corrected an incomplete gesture request once. Episode 2’s closing actor marks, room, wardrobe, voices and Theo’s grip carry into the opening. Two lines end on listener reactions. Across 80 shots from nine guide revisions, all 240 start, middle and end samples had camera pitch between 4.37° and 47.41°. The smallest spoken face angle was 14.02°. These measurements cover the guides.

- **Action and cut checks have separate evidence.** In the checkout test the local vision model described a correct tap but rejected it with a previous reaction in context. It now judges the current shot by itself, then records the adjacent frames and their own continuity receipt. The production checker accepted the real tap, flagged a smiling reaction and an unrelated shelf pickup substituted for the tap, and reported unavailable with vision disabled. Some descriptions still mistake the scanner or drink for another object. All 338 tests passed. The result remains a draft for viewing.

- **Signed speaker direction.** The previous face check discarded the side of the nose. For a steady Blender eyeline, the opening now gets one shared correction for a clear reversal or a lens-facing speaker. Pins, imported images and staged turns are protected. Direction of the retained footage is recorded separately. On six earlier films the one reversed speaker in 20 matched visual inspection, including all 58 frames of her reply. Forecast found only shot 6 of 9 in Pump Four. All 339 tests passed.

- **Untouched new scene.** [Something Borrowed](../TakeFive/Projects/something-borrowed/e01/cut-01/film.mp4) took its [plain script](../TakeFive/examples/something-borrowed/01.txt) through local direction and the normal film command in 603 recorded stage seconds and 13.490 Wh. Four shots, three lines, no manual repair. The case closes with a natural extra bracing hand. The woman in navy has the least certain sync. See [tests and film links](editable-production-results.md).

- **Edited the payment camera in Blender.** The new saved view of the card terminal changed shot 7 only, with an 11° orbit and 6° additional tilt. Forecast identified that take, the eight other checksums and all contact and audio cues matched, and the edit used 3.474 Wh. [Before and after](../TakeFive/work/editable/terminal-angles-real.jpg).

- **Keep scale when attention shifts.** Blender now measures the height of a resting object that stays in view during another action. In the cast-edit checkout test the drink still measures 7.9% of frame height beside the card reader. Both opening and closing instructions retain its 13 × 7.5 cm size, projected position and upright stance. Verified in a fresh Blender build and all 339 tests. The image model can still change apparent scale.

- **Episode 4 timing.** The customer has a reason to ask about the second photograph. Mara challenges Theo about Chicago and he describes the last frame on Daniel’s roll. Local voice profiling timed the 35 lines at 104.67 seconds, or 129.88 with standard speech handles. This is a writing check. The final running time will include the actual edit.

- **Stage the moment before a pickup.** A shelf-to-till paraphrase produced a first picture with a hand already holding the drink. The rehearsal put the wrist 31 cm away. The photo and video directions now use the actual wrist, side, projected gap and scheduled contact. A close grip, regrip or overlapping projection keeps its original instructions. In the recast store rehearsal the measured gaps are 310, 1 and 0 mm from opening through lift. All 340 tests passed.

- **Prop finish.** In Last Stop, “slim silver aluminum cylinder with teal branding” became “keep the can teal” on the last photo of the scan. Preserve the full material and accent description in the closing picture and during dialogue. The regression failed before this change. 341 tests pass. [Original scan](../TakeFive/work/editable/p2-view-scan.jpg) and [approved tap](../TakeFive/work/editable/p2-view-tap.jpg).

- **Check the exact gesture.** Blender now traces rays at the action marker as well as start, middle and end. It recognizes renamed parts of a fixture. A one-frame sign over the drink triggered a camera change with 0 m prop drift. Moving the payment machine out of reach instead produced a staging error. Rechecked 24 real inserts across ten stages. 342 tests passed.

- **Store shots.** [Prose cut 07](../TakeFive/Projects/pumps-at-sunset/e01/cut-07/film.mp4) corrected one reversed reply and retained the other eight takes. In the alternate story the door changed material. Reuse the first view of the same entrance when it is in frame, and preserve grip direction when only the middle image obscures the hand. The [earlier cut](../TakeFive/Projects/last-stop-test/e01/cut-05/film.mp4) remains available. The new forecast keeps six takes. 343 tests passed.

- **Export for phone.** A saved editable cut used to ignore `--score` on replay. [Studio](../TakeFive/STUDIO.md#save-or-share-a-finished-cut) and the launcher now produce a stereo MP4 from the current finished cut and refuse stale edits. Captions stay optional. Imported music and zero music level suppress the extra score. Tested real Chrome downloads of both Afterimage shorts, a captioned copy, a 390 px viewport, an edit waiting to render and stereo levels. 345 tests passed.

- **Mid-line direction.** The first [Theo take](../TakeFive/work/editable/a3-turn-resolve.jpg) faced the correct side at both ends, yet moved toward the lens for 34 frames starting at frame 51. The [revised check](../TakeFive/work/editable/a3-held-first.json) caught that stretch alone in the first five takes. Apply a single guided retry to a sustained turn in a steady, unpinned shot with automatic direction. The head measurement is an estimate of attention. 347 tests passed.

- **Dialogue angles.** Eight of the thirteen automatic photo retries in Afterimage 3 made the profile more pronounced. New close and medium singles now aim 24° and 30° off the conversation axis. I rebuilt the Blender motion at the beginning, middle and end of 31 singles across ten productions. All 93 projections kept their intended screen side, all marks stayed fixed and none lost framing. Measured head angles were 24.00–30.25° and pitch was 4.33–5.35°. The test uses the current actor eyelines. Merely changing the camera in two older Blender files left a forward-facing actor just 4.13° off axis.

- **Pick the stronger opening.** A retry can improve a face or costume, or make it worse. Keep the photo with the clearer actor, eyeline and mouth. Restore its matching receipt and local cast observation and retain both attempts for review. A replay of the 13 actual pairs from Afterimage 3 picked eight originals and five alternatives. Average normalized profile displacement fell from 0.718 for automatic replacement to 0.645 for selection. A smaller number here describes a shallower profile. The film in progress still uses its original photos. All 349 tests passed.

- **Flat object scale and position.** The original height measure saw only the 5 mm thickness of a letter lying on the counter. Blender now projects the eight corners of each prop in an insert. For a flin the hand or placement, each photo gets its own width, height, hand side and background from the actual camera. Compared 48 start and end projections from six films with an independent measurement of the saved scenes. All edges matched to within 0.10 pixel at 1080 × 1920. The first photo trial of Afterimage 3 enlarged the letter 2.43× at pickup and 2.78× on release. Film compliance still needs a separate test. All 350 tests passed.

- **Listen before the first word.** Of 43 shots checked locally, seven of twenty with a wide mouth in the opening photo measured over four frames of possible lag in either direction. None of the six with a relaxed mouth did. These measurements suggest a test and do not establish the cause. New dialogue photos ask for relaxed lips if a speaker has at least three quiet frames. A line already in progress keeps its own pose. The actual speech stem and H3 timing are unchanged. All 351 tests passed.

- **Afterimage 3.** The first complete cut runs 1,525 frames at 24 fps and used 88.377 Wh. Both actors, both voices, the set and the red envelope match the prior episode. The handoff, [listener reactions](../TakeFive/work/editable/a3-listener-bridges.jpg) and current timing issues are in [the trial record](editable-production-results.md#afterimage). In shot 18 the camera could see neither wrist. The generated film showed Mara empty-handed after the pickup. New shots preserve that crop if both hands and the held object stay outside it. The [second forecast](../TakeFive/output/series/afterimage/e03/2c183c1f4df33a5c/forecast.json) limits work to five shots. All 352 tests passed.

- **Keep the first word audible.** Whisper dropped the first “I” of “I stood” and “I sent” in the first long film. The same problem occurred in isolated synthesis on two English voices. Changing the case in the input to Kokoro alone restored the vowel and all five tested phrases including “I watched” and “I thought.” The [complete lines](../TakeFive/work/editable/pronounce-full-lines.log) and [onset checks](../TakeFive/work/editable/speech-study.log) were run locally. Scripts, captions and uploaded recordings remain unchanged. Studio auditions and final reads use the same pronunciation and cache. All 353 tests passed.

- **Keep a selected prop recognizable.** The first dressing-room cut turned a flat key into a brass tube because the prose product photo ignored the chosen mesh. The director now sees library names, tags and dimensions. The photo stage uses the exact model revision and scale. The [actual key reference](../TakeFive/output/series/last-curtain/e01/7deb8b890ab7bf2a/looks/model_7dd7c595be1d0f251e.png) shows the key, split ring and red fob. The [forecast](../TakeFive/output/series/last-curtain/e01/7deb8b890ab7bf2a/forecast.json) isolates the two action shots. 355 tests passed.

- **Reuse Blender pictures for a sound edit.** An exit bell replacement rebuilt an unchanged store in 152 seconds. TakeFive now matches the full stage, source versions, acting levels and manual edits, verifies prior pictures and repacks the current sound. The [same edit](../TakeFive/work/editable/bell-picture-reuse.log) took 4 seconds, with [both embedded mixes verified](../TakeFive/work/editable/bell-packed-check.log). [Full camera check](editable-production-results.md#camera-angles-through-the-motion) covers 8,346 saved guide frames and 3,285 frames from speaking shots in ten movies. 356 tests passed.

- **Direction at the end of a pickup.** In the [June wardrobe trial](../TakeFive/work/editable/june-recast.jpg), the actor was 16.66° off the lens after lifting the drink. The old prompt told her to turn away, and the last photo put the drink behind her. Derive the visible front of the torso, grip side and forward reach from the camera projection, and supply the adjusted grip time to H3. Twenty visual continuity tests passed. Movie verification is separate.

- **Control the size of thin props.** Measured positions and starting from a scaled Blender image brought a released envelope from 2.20× its staged width to 1.15× in the [photo comparison](../TakeFive/work/editable/guide-depth/choices.jpg). Its held corner still folded. The production route now uses that starting image for eligible pickup and release inserts and asks for a flat outline. A long local rehearsal stopped when a code change split two photo modules. They now load together. Episode 4 restarted from the script. 358 tests and 142 local links checked.

- **Checked the selected first short, sound edit and recast pickup.** All 56 words in the 24.5 s Afterimage opener match the local transcription. The new bell kept every image and all audio outside its cue. June now takes the drink in her right hand in front of her body. The grip still comes early. [Films and edit evidence](editable-production-results.md#editing-and-recovery).

- **Replaying a corrected shot.** In [Lot Nine](editable-production-results.md#new-locations-and-actions) only the hinge shot needed new footage. Rechecking an existing speaker and pose had consumed two additional correction slots. With both engines disabled, the revised budget check now reuses all five takes under a zero correction limit. [Replay evidence](editable-production-results.md#editing-and-recovery) includes nine store shots and a separate double render from Studio’s saved controls. GPU waits now name the shared GPU. All 361 tests passed.

- **Local direction and GPU queue.** Reusing a corrected local answer or an existing endpoint costs no correction slot. A CPU text pass blocked the GPU during Afterimage 4 even though no sketch was submitted. The [short rehearsal](../TakeFive/work/editable/queue-cpu-guides.log) now directs on the CPU alongside that job. Raster sketches still wait for local GPU vision where required. With a three-second allowance the new layout request stopped before inference. All 363 tests passed.

- **Camera consistency across launchers.** The older reverse-view prompt asked for a level view aimed squarely at a wall. Newly planned reverse backgrounds now match the angled, slightly tilted actor shot. Saved and authored plates remain unchanged. The 29 episode tests passed. [Key continuity evidence](editable-production-results.md#new-locations-and-actions) identifies a remaining color and duplicate problem.

- **Keep an in-flight review compatible.** A queued library edit loaded a newer local vision caller after an older allowance module was already running. Its stills were saved before the error. Load the two together and keep the original call for ordinary reviews. All 364 tests passed. [Pump Four and Lot Nine](editable-production-results.md#camera-angles-through-the-motion) now have synchronized comparison movies checked against the original frames and audio.

- **Preserve separate materials and match each hand to its owner.** A single global swatch made a two-color prop monochrome. Using the original design for the surface, with the mesh controlling shape and a single visible owner in each hand insert, recovered one brass key with a red tag in the three trial photos. [See both experiments](editable-production-results.md#new-locations-and-actions). All 12 transfer tests passed. The moving image needs a separate check.

- **Physical props and reach.** A built envelope now has a paper body, two seams and a short-edge grip. The first test placed the far grip 82 cm from Theo’s shoulder. [The revised stage](../TakeFive/work/editable/paper-guide.jpg) passes contact checks at both sides of the counter. The earlier episode stays available. The 20 shots kept a side angle and 4.33°–40.60° of tilt at 60 samples. The same check passed at 111 positions in [episode 4](../TakeFive/output/series/afterimage/e04/cd646df612b1bb69/blocking/preview.mp4).

- **Camera and performance checks.** Two saved Blender pairs kept every actor transform across the camera and cut edits. A 5,355-frame replay of fixed dialogue angles found one additional unintended turn. The selector now prefers the shorter sustained deviation if both takes miss an eyeline and other checks tie. [Results and limitations](editable-production-results.md#afterimage) include the second 63.83 s film and the [red-tagged key](../TakeFive/work/editable/curtain-tag-compare.jpg).

- **Photographic framing.** [Three close-ups](../TakeFive/work/editable/portrait-hold-study.jpg) reproduced the same empty-hands mistake. Describing the visible crop kept both hands off screen in all three photographs. 20 focused tests passed. [The Filling Station](../TakeFive/Watch/last-stop-test/01-preview.mp4) is verified at 24.5 s after three forecast changes. The scanner, hand and carried can now match across the final inserts. The visible door push and camera drift remain review points.

- **Keep the crop on a retry.** The second portrait request now respects deliberate upper-chest framing. 367 tests passed. All five [phone checks](editable-production-results.md#phone-copies) matched their local source edits. The seven rehearsal versions checked so far have [7,770 camera frames](../TakeFive/work/editable/phone-angles.json), all off-axis with zero roll.

- **G1–G5 · R2, R3.** The fourth local [Afterimage movie](editable-production-results.md#afterimage) is 135.38 s, with 35 lines and three mid-sentence cuts. The 358 words match after number normalization. The three predecessor checks retained eight shared references each. A [second story](../TakeFive/work/editable/curtain-angle-5.jpg) verified that the portrait crop corrects an empty-handed reaction while reusing five of six shots. Earlier releases and the first movies remain available.

- **G2–G5 · S4, S7, R2.** [Prop scale checks](editable-production-results.md#afterimage) now flag abnormally large patches before animation. The check raised six warnings on ten measurable photos from 18 inserts and skipped unclear colors. Locked pictures stay intact. [Overdue](editable-production-results.md#new-locations-and-actions) verified a red stamp on a blue book. The action improved while the first line still needs sync review.

- **G2–G5 · E7–E8.** [Delayed reach and picture edits](editable-production-results.md#editing-and-recovery). One extra opening pose at the start of a delayed reach moved the can lift to within two frames of the Blender transfer in the test take. A changed Blender guide or supplied ending takes precedence. A separate library edit replaced both photos of shot 1, preserving all four other clips, the soundtrack and the original folder. 373 tests passed before the speech retry change.

- **G2 · G5.** Let H3 hold the opening pose into an existing quiet lead when the only warning is early speech. Keep the original seed and dry voice. [The Overdue Book](../TakeFive/Projects/overdue-check/e01/cut-02/film.mp4) selected the measured one-frame lead over the eight-frame lead. Forecast and actual edit both picked shot 2. Locked shots stay out. All 3,249 frames of [Afterimage 4](../TakeFive/Watch/afterimage/04-preview.mp4) passed delivery checks.

- **G4–G5 · Locked voices.** A pronunciation upgrade had shifted two lines in a saved episode. Kept takes now retain the dry voice by beat and validate saved voice checksums. [Reopening episode 2](editable-production-results.md#afterimage) reproduced all 17 audio files and records, including the mix. [Episode 3](../TakeFive/Watch/afterimage/03-preview.mp4) now shows the envelope in shot 18. All 1,532 frames and the stereo export were checked.

- **G2 · Native speech timing.** The new comparison flagged one extra line among 125 distinct performances. [Episode 2](../TakeFive/Watch/afterimage/02-preview.mp4) now selects a two-frame lead over six in shot 4. Seven other shots match and all 576 exported frames passed. [Seven exports](../TakeFive/work/editable/release-angles.json) span 7,770 camera frames. The smallest tilt measured 4.33° and every horizon was level.

- **Resting objects.** Before motion, compare a single alternate photo against Blender when a flat object looks much too large or doubled. Skip held items and protect user choices. A replay caught both envelopes in the earlier pickup and recovered [one item at the expected scale](../TakeFive/work/editable/a2-rest-checked.jpg) without image inference. The two motion shots are still under review.

</details>

## December 20, 2026 · Editable production plan

The [new plan](editable-production-plan.md#objective) and [acceptance tests](editable-production-checks.md) describe the next build. The writer should get a complete first cut from natural prose and then edit it at any stage. Rendering saved changes and running the director again are distinct operations. A fresh director pass offers a new folder or explicit overwrite. Implementation is pending.

Start with [the baseline and folder tests](editable-production-plan.md#build-order). Keep the local [Pump Four rehearsal](../TakeFive/output/series/pump-four/e01/60b8834a91945943/blocking/preview.mp4) as a failing example. Eight guide sources match, but the prop framing, actor marks and reader contact need work. Use the [plain-language brief](editable-production-checks.md#p1-pump-four) for the new directing test. No finished Pump Four movie was produced.

## December 20, 2026 · Camera continuity and project skills

Use [the four project skills](../README.md#use-the-project-skills-in-codex) or add `Follow Blender: yes` to the [screenplay header](../TakeFive/WRITING.md#make-each-camera-follow-blender). [Last Caller](../.agents/skills/takefive-script/assets/last-caller/) demonstrates a moving pair, opposing shoulder shots, a mid-line reaction and a continuing key. The [20.17-second rehearsal](../TakeFive/Watch/last-caller-rehearsal/01-blender.mp4) matched all eight guide sources. The sequel was checked as a draft.

[The Deposit](../TakeFive/output/series/bakery-camera-check/e01/7d943b075c9f1678/film.mp4) · [Blender, initial test and final test together](../TakeFive/Watch/bakery-camera-check/Blender-camera-comparison.mp4) · [Frame comparison](../TakeFive/work/skill-check/bakery-anchored.png)

This separate six-second test reuses the two Second Slice actors. In the [original episode](../TakeFive/work/skill-check/bakery-review.png) the opening photo relocated the window, and the foreground shoulder disappeared during a guided shot. The new test uses the projected camera view as its layout. I revised one opening photo for an awkward arm before comparing motion settings. The [first test](../TakeFive/output/series/bakery-camera-check/e01/593d3bbd1781ae51/film.mp4) still zoomed. The second test added the same opening photo at the end of each locked shot and reused the speech, guides and seeds. The wide shot's measured peak scale fell from 1.608× to 1.000×. Mara's shoulder shot went from 1.593× to 1.001×. All three stayed within 0.7% of their initial scale in the new cut. The window stays on Mara's side, shelves appear behind Cal and both foreground shoulders stay in frame.

Reproduce locally in `TakeFive` using the saved actor versions. Append `--through guides` or `--through frames` for earlier stops.

~~~powershell
.\Make-Film.cmd .\tests\bakery-camera.txt --series bakery-camera-check --episode 1 --seed 4101 --preview --follow-blender --lip-sync native --speech-handles all --cast Mara=second-slice-mara@884abce0ee4e3170 --cast Cal=second-slice-cal@06008d674bcafc5f
~~~

All 219 tests passed. The revised cut used first takes for all three shots. Its receipt records 282 seconds of motion rendering and 7.7 Wh of GPU board energy with cached photos. The initial run used 382 seconds for motion and 10.1 Wh including a second take. The revised film replayed from cache with an identical checksum. Both lines were audible and mouths moved. The automatic lag estimates were two and three frames in magnitude. The model can still change gestures and details. Check the actual movie before approving a take.

## December 20, 2026 · Library staging

**No Vacancy** · [A Late Arrival](../TakeFive/Watch/no-vacancy/01-preview.mp4)
and [The Wrong Ring](../TakeFive/Watch/no-vacancy/02-preview.mp4) run 26.88
and 25.75 seconds. The same [hotel key](../TakeFive/Watch/no-vacancy/key.jpg)
passes from the front desk to the suite. The [ring case](../TakeFive/Watch/no-vacancy/ring.jpg)
opens on camera. The script, local director and Blender now share the
100-model library. The final fixes retained 5 of 8 and 7 of 8 shots.

The [writing guide](../TakeFive/WRITING.md#give-a-prop-a-continuing-role)
and [production report](prop-results.md) cover choices, commands, costs and
remaining hand and set drift. Both exports passed review, along with
209 tests, 29 studio checks and five Blender staging checks.

## December 20, 2026 · Local studio upgrade

**Second Slice** · [Saturday at Four](../TakeFive/Watch/second-slice/01.mp4)
and [The Other Order](../TakeFive/Watch/second-slice/02.mp4) run 63.75 and
66.54 seconds. Mara and Cal keep their faces, voices, wardrobe and bakery.
Compare the [sealed invitation](../TakeFive/Watch/second-slice/invitation.jpg)
in both cuts. Watch the cut to Cal at 47.50 seconds in the sequel while Mara
finishes her sentence.

The [studio report](studio-results.md) links all four films, rehearsals,
reviews, commands and costs. The [short prose test](../TakeFive/Watch/bakery-prose/01-preview.mp4)
casts the same performers in a separate project. The [text](../TakeFive/examples/bakery-prose.txt)
alone drives the five shots. The studio recovered Mara's first line on its
second native take. All 176 tests and 28 studio checks passed.
The four episodes total 56 shots and 4,391 frames. Rendering stages used
0.551 kWh on the GPU across all four episode folders including earlier trials.
There were no paid API calls.

The [implementation diff](gemini-implementation-diff.md) lists the eight Blender layouts,
which props have distinct shapes and where the staging still fails.
See the [Gemini evaluation and measured trials](gemini-evaluation.md).
[The Night Clerk](../TakeFive/Watch/spare-key/05-preview.mp4)
and [So Am I](../TakeFive/Watch/spare-key/06-preview.mp4) continue the native
H3 version of Six Minutes. They preserve June, Eli, Rose and their voices,
the lobby, suite, corridor, [key](../TakeFive/Watch/spare-key/key.jpg)
and [hospital bands](../TakeFive/Watch/spare-key/bands.jpg). All 92 words
were recovered from the two scores. Review Rose's two timing flags in
[So Am I](../TakeFive/Watch/spare-key/06-preview.html). The separate
[Guest pilot](../TakeFive/Watch/guest-studio/01-preview.mp4) demonstrates
reusing takes from two revisions.

- Drop a script on Make-Episode.cmd and choose 5 for a locally directed
  Blender rehearsal. Use 4 for an AI preview or 6 for production.
  Press R to review the shots or open the HTML file beside the MP4 in Watch.
  The launcher verifies the export and viewing copy before the next episode
  can pick up the revised story.
- Write `Camera: shoulder over Cal` to position a foreground listener.
  Keep the ending in ordinary language. See the [writing guide](../TakeFive/WRITING.md)
  for a sample exchange and `--compare` in the [verification guide](../TakeFive/README.md#verify-or-resume)
  for comparing two cuts or two episodes.
- Keep an earlier take with `--keep beat@revision`. Edit the source script or
  change a seed for the rest. The review page includes the command for each
  beat. Never overwrite files in a finished revision.
- Add `Portraits: all` for new faces. In a completed movie's review, expand
  **Cast someone in a new show** and copy an Actor line to the next script.
  The saved actor brings a face and voice. The new role gets its own wardrobe.
- Check-Studio.cmd checks local models and tools. Studio mode uses the
  installed word model when present and falls back to reference readings
  when absent. GPU offload depends on a compatible llama.cpp build.

## Scene director pilot

The [hotel script](../TakeFive/examples/spare-key/01-directed.txt) and [saved DeepSeek decisions](../TakeFive/examples/spare-key/01-direction.json) replay offline. The final film cuts to June at 9.54 seconds on “my hand.” Last Train uses the same workflow with local decisions and a new cast and prop. Both exports passed decode and cut checks. Use `--reuse-unchanged` with saved scene decisions to replan only affected beats locally. The director remains opt-in pending phone and two-viewer review. See [pilot results](director-results.md) and [commands](../TakeFive/README.md#direct-a-conversation).

## Earlier releases from December 15

| Series and film | Source | Duration | Phone export | Shots | Lines |
| --- | --- | ---: | ---: | ---: | ---: |
| The Spare Key 1 · [The Guest](../TakeFive/films/spare-key/01-the-guest.mp4) | [01.txt](../TakeFive/examples/spare-key/01.txt) | 21.04 s | 720 × 1280 | 5 | 6 |
| The Spare Key 2 · [Something Borrowed](../TakeFive/films/spare-key/02-something-borrowed.mp4) | [02.txt](../TakeFive/examples/spare-key/02.txt) | 22.04 s | 720 × 1280 | 5 | 10 |
| The Spare Key 3 · [The Last Page](../TakeFive/films/spare-key/03-the-last-page.mp4) | [03.txt](../TakeFive/examples/spare-key/03.txt) | 67.50 s | 1080 × 1920 | 17 | 25 |
| The Spare Key 4 · [Six Minutes](../TakeFive/films/spare-key/04-six-minutes.mp4) | [04.txt](../TakeFive/examples/spare-key/04.txt) | 81.38 s | 1080 × 1920 | 21 | 29 |
| Night Desk 1 · [Midnight Liar](../TakeFive/films/night-desk/01-midnight-liar.mp4) | [01.txt](../TakeFive/examples/night-desk/01.txt) | 20.00 s | 720 × 1280 | 4 | 4 |
| Night Desk 2 · [The Will](../TakeFive/films/night-desk/02-the-will.mp4) | [02.txt](../TakeFive/examples/night-desk/02.txt) | 20.00 s | 720 × 1280 | 4 | 4 |

All six releases use native H3 speech, music and a clean picture. The four main Spare Key filenames now open the current cuts. The [launcher commands](production.md#launch-and-replay) reproduced the same six movies under `Watch`. The [previous MuseTalk versions](../TakeFive/films/spare-key/earlier-musetalk/) are saved separately. Compare the [key across four episodes](../TakeFive/films/spare-key/key-continuity.jpg) and the [envelope changing hands](../TakeFive/films/night-desk/envelope-continuity.jpg).

## Earlier production checks

- Drop numbered text files onto [Make-Episode.cmd](../TakeFive/Make-Episode.cmd) or double-click it. Enter makes a quick movie, **2** a voiced Blender rehearsal, **3** a production movie. Watch the result under `TakeFive\Watch`. Revise the text and run it again. Matching footage is reused.
- The text supplies dialogue and story facts. The local Qwen 2.5 3B planner directs prose. Screenplays give the writer exact control over turns, pauses, camera moves and offscreen lines. An 85-second CPU rehearsal kept all 16 quotes and a key handoff across two planning calls. It used 17 shots and an editable Blender stage.
- The series carries forward faces, voices, clothing, sets, camera views and props. In [The Guest](../TakeFive/examples/spare-key/01.txt), `View Eli:` puts Eli by the stairs and June by the desk. Night Desk uses the automatic reverse angle, with the lift behind Nora and a telephone behind Leon. [Its first command](../TakeFive/README.md#reproduce-night-desk) recasts June and Eli and selects the original walking guide.
- H3 uses the recording directly. Static singles use FL2VA here. Selected moves use REF2VA with the Blender guide. In a [controlled test](../TakeFive/films/review/h3-voice-delay.mp4), shifting the audio by 36 frames moved the mouth response 35–37 frames. [Method and limitations](../TakeFive/generation/SPEECH.md#does-the-recording-control-the-mouth)
- A writer can declare a prop once and tag each visible appearance, such as `@envelope`. The [continuity tests](production.md#continuity-and-selective-edits) also cover adding a scene, changing a single line and changing one costume. Changing one camera lens in a Blender test altered that one H3 job. The other guides and audio stayed unchanged.
- Planning was committed first in `dd85893`. All 90 automated tests passed. All 5,567 frames decoded. Checks covered 78 dialogue lines, 46 speaking shots, the actual soundtrack and sampled images. The [measurements](production.md#current-native-h3-releases) include known weak spots. Night Desk 2 uses one selected alternate for Nora’s line about the seal. The command reproduces that choice.

## When you return

1. **Review the current cuts.** Focus on the dialogue that carries across a change of camera, the listening actor and the recurring props. The shot review links each cut to its source.
2. **Continue a series.** The next free filenames are `examples\spare-key\07.txt` and `examples\second-slice\03.txt` in TakeFive. Keep the existing location and character names and prop IDs. Complete the preceding movie before making the sequel. For a new show start a fresh folder with `01.txt`.
3. **Revise from text.** Try option **5** for the rehearsal, **4** for a quick movie and **6** for production. Change only the weak beats. See [the writer's guide](../TakeFive/WRITING.md#first-cut-to-revision) for actor, guide and seed controls.

## Later, if work resumes

First test the full workflow with a partner writing a fresh episode unaided. Improve dialogue timing, short pauses, eyelines and physical handoffs where that test exposes friction. Once those are repeatable, extend the same cut-based workflow to two or three minutes and check continuity across a longer run. The one-minute productions used screenplays. Longer Qwen prose has reached the voiced rehearsal stage. A three-minute finished episode remains untested.

Keep `TakeFive\output`, `work` and `runtime` together on this machine. They contain editable projects, cache entries and local models needed to continue or regenerate selected shots.
