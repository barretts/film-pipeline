# Development sequence and handoff

[Plan](README.md) / [Implementation map](engineering.md) / [Release tests](08-evaluation-and-release.md)

Each row is a proposed independently reviewable change. Use short, verified commits. Keep study renders in the local work area. Keep ordinary controls playable. Pass a phase by showing the saved evidence. A finished checklist by itself is insufficient.

## First five changes

| ID | Change and source | Check before the next change |
| --- | --- | --- |
| 00a | Capture [baseline controls](00-baseline.md), resolve the actual beat and save a [ledger](templates/run-ledger.md) for each. Trace a chosen angle to its real camera and motion request. | Unchanged replay reuses the film. No references to an unpinned latest folder in comparisons. |
| 01a | Add a small approved-card loader and just two cards, director and cinematographer. Integrate at `Producer.ask` with an explicit task family. | Test marker appears once in actual local and mocked remote coverage requests. No change in casting requests. Turning the feature off restores baseline behavior. |
| 01b | Add a compact scene brief and one audience question per pivotal event. Bind immutable quotes and IDs. Keep the original shot list and timing. | A repeated quote resolves to the right occurrence. Different treatments preserve the same spoken text, body marks and holders. |
| 02a | Build an offline camera comparison over the selected rehearsal. Render original, near shoulder and off-axis alternatives on the same frozen frames. | Inspect the sheet. Camera pixels vary. Actor, prop, recording and published film hashes stay put. Exclude duplicate views. |
| 02b | Filter by actual visibility, ask for local observations, select a legal ID and record the decision. Print the losing reason and display the winner in motion. | One deliberately blocked option fails. One superior hold wins. Repeat in a different order. Human review identifies what improved or why it did not. |

**First checkpoint.** Stop expanding capability long enough to compare the films. If every candidate looks alike, inspect camera binding, sensor and viewpoint diversity. If the human sees a difference but the critic does not, improve the evidence and comparison. If the shot works but the performance feels empty, prioritize rig and acting next. Avoid buying or building a large asset pack to solve an unevaluated problem.

## From a demonstration to an editable production

| ID | Depends on | Scope | Visible proof and fallback |
| --- | --- | --- | --- |
| 02c | 02b | Promote the selected camera into a test project via [saved edits](../TakeFive/generation/project_edits.py). Guard source revision, stage hash and lock status. | Reopen, render the guide and compare to the winning frames. Discard the trial if bindings diverge. |
| 02d | 02c | Add the resumable planning identity and frozen selection in [episodes.py](../TakeFive/generation/episodes.py). Keep current launcher stops. | Kill a trial after selection. Resume with no extra inference. Old projects still render. |
| 03a | 01b | Generate the visual index for a small audited furniture and prop subset. Add a furniture query and fitting rules to [the catalogue](../TakeFive/takefive/prop_library.py). | A service desk and a hand tool have different admissible choices. Restore a pinned older revision. |
| 03b | 03a | Join chosen assemblies, measured footprints, functional anchors and stock exclusions in [physical_sets.py](../TakeFive/steering/physical_sets.py). | The sketch's angled surface, door and display survive opposite views. Use a procedural item if no valid asset fits. |
| 03c | 03b, 02a | Compare two dressing and lighting passes. Separate shaded output from diagnostic passes. | Choose one room version. All views share it. A restored shelf recovers the previous view. |
| 04a | 01b | Define the body descriptor, rig adapter and two original or permitted actor doubles. Use the existing motion sampler. | Compare body shape on identical poses. One actor can fall back independently. |
| 04b | 04a | Add a small retargeted movement library, gait transitions, eye targets, gesture envelopes, finger and hand constraints. | Side view shows planted feet. A lift remains in one hand through a cut. A seated listener reacts silently. |
| 04c | 04b, 03b | Add body-relative reach, hand availability, contact evidence and asset-specific simple grip poses. | Slips, floating and handedness errors are caught in the actual evaluated scene. Test a tall and a short performer. |
| 05a | 02c | Add measured eye/aim controls, explicit cameras and path keys to [production_blender.py](../TakeFive/steering/production_blender.py). | Match a manual lens and evaluate the complete move. Keep a verified static option. |
| 05b | 05a | Add stable view spans first as a one-to-one adapter, then split one event, then merge two. Update sound, guide and editing consumers together. | A walking actor and hand-held item do not reset. An unchanged schedule has identical audio and cut boundaries. |
| 05c | 05b | Compare sequences with real sound, reaction windows and handles. Fit the chosen edit to the actual recording. | Compare holding a speaker versus showing the listener. No repeated words. No dependence on a fixed beat count. |
| 06a | 02b, 05c | Implement the [comparison rubric](06-review-and-taste.md), order tests, local observations and explicit uncertainty on the complete sequence. | Shuffle labels, hide a hand, test a deliberate hold and a missing observer. Fall back to the viable original. |
| 06b | 06a, 02d | Bound one repair at the earliest failed stage. Persist counters, failed attempts and best feasible selection. | A duplicate proposal consumes no generation. A stopped attempt can resume. A manual camera never silently moves. |
| 07a | 02d, 05a | Bind the selected projection, endpoint and H3 request. Check actual selected attempts including retries. | One matched store insert, shoulder and exit on the real renderer. An unguided fallback is labeled accurately. |
| 07b | 03c, 04c, 06b, 07a | Compare upgraded guide types against current conditioning. Integrate only proven combinations. | Final phone-size playback, speech and joins pass in two settings. Keep independent fallback by shot class. |
| 07c | 02c, 06a | Add optional angle comparison and review evidence to Studio. Save the selected choice as an ordinary edit, with forecast and undo. | Writer edits a saved camera, reopens it, changes a single angle and agrees with forecast. |
| 07d | 07c | Add explicit scoped preferences and a list of what the system remembered. | Apply once, use in a later episode, forget and repeat without influencing prior approved films. |
| 08a | 07b, 07c | Execute paired controls, first-run and held-out stories, connected episodes and manual edit checks. | Record limitations, first failures and costs. Keep the blind votes and missing observations. |
| 08b | 08a | Run the independent partner and recovery exercises. Test a policy rollback on a disposable production before changing defaults. | Both people can locate and revise a film. Reopening an older release works after rollback. Record which shot classes earned promotion. |

## Tests by work area

Existing Python checks can run without a generation pass. Example commands from `TakeFive` follow. These are suggested future verification commands. Do not infer a test result from their inclusion.

~~~powershell
$py = '.\runtime\inference-env\Scripts\python.exe'
& $py -B -m unittest discover -s tests -p 'test_production_direction.py' -v
& $py -B -m unittest discover -s tests -p 'test_physical_stage.py' -v
& $py -B -m unittest discover -s tests -p 'test_follow_blender.py' -v
& $py -B -m unittest discover -s tests -p 'test_*.py'
~~~

| Proposed tests | Include this failure and this positive case |
| --- | --- |
| `test_craft.py`, `test_intent.py` | A skill edit missing from the real request versus the relevant card appearing once. A story instruction cannot choose a file. |
| `test_audition.py` and a headless Blender fixture | Marker overrides the trial camera versus evaluated projections matching the selected view. Confirm the control is unmodified. |
| `test_design.py` and `test_rig_binding.py` | Scaled object with unscaled grips, missing rig joint, moving wall, then a verified transfer across two views. |
| `test_view_spans.py` and `test_sequence_choice.py` | Repeated reach after split, duplicated voice, bad transition and a coherent continuous hold. |
| `test_direction_review.py` | Unknown candidate, order bias, uncertain observation, exhausted limit, stale stage token and a clear reason to keep the original. |
| `test_direction_replay.py` | Changed preferences on an old project, interrupted audition, refreshed camera, no-op replay and alternate episode lineage. |

## Suggested order of investment

**One small trial.** Finish 00a–02b before considering larger model downloads or a studio redesign. Use the existing rig. This can show whether camera choice or performance is the first visible bottleneck.

**One complete scene.** Complete 02c–02d, 05a and 07a. In parallel design terms, 03a and 04a are independent. On a single GPU serialize inference, keep Blender tests inexpensive and time the slow steps before increasing candidate counts.

**One reusable production path.** Continue 03b–04c, 05b–06b and 07b–07c. Validate one working story at each significant merge. Add 07d only after repeated writer choices justify it. Run 08a and 08b before changing defaults.

### Handoff at every milestone

Record the exact source revision and test command, what a viewer saw, retained file locations, failed and successful alternatives, spend, reused inputs and the earliest remaining uncertainty. Compare with the last safe implementation. A change that makes thumbnails prettier but makes the film harder to understand stays experimental.
