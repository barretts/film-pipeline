# 6 · Reward visible storytelling

[Plan](README.md) / [Cinematography](05-cinematography-and-editing.md) / [Next · Film and Studio](07-film-and-studio.md)

**Goal.** Make the director responsible for the filmed result. Give it an audience question, a way to try a different answer and a concrete reason to choose the stronger one. “Cinematic” is a poor success criterion. “We see him recognize the envelope before she notices his reaction” is testable.

## 6.1 · Separate feasibility from taste

**Nonnegotiable checks** protect authored facts, exact dialogue, actor identity, object count and ownership, real anchors, reachable motion, active camera bindings, status of imported and kept media, and the necessary view at a required moment. Reject a demonstrated contradiction. Some shots intentionally withhold information. Apply visibility checks during the reveal window specified by the brief. Record failures with frame, object, expected state, measured state and control that could fix it.

**Creative comparison** begins only among feasible shots. A physically valid camera can still make the moment feel dead. A conspicuous angle can still spoil a surprise. Compare what each option does for the beat and its neighbors.

## 6.2 · Use a local observer and an editor

1. Generate a strip or short clip at matched times. Give the local observer anonymous IDs, actual images and a temporal order. Avoid supplying the desired outcome during the first pass.
2. Ask it to identify the subject, direction of attention, hand state, competing element and one change over time. Permit “cannot tell”. Require a frame reference or region for anything used to justify a decision.
3. Combine its observations with evaluated geometry, projected visibility and timed dialogue. Compare against the protected facts. A model reporting two cans where one hero and a background stock row are visible needs a closer inspection. Avoid acting on one weak identification.
4. Give the editor the audience question, neighboring context, stable scene brief, observations and legal candidate IDs. Ask which holds up through the cut and why. Withhold the generating model's pitch during comparison. For close comparisons reverse the order once and include a hold.
5. Recheck the voiced result. Recognition, rhythm, gaze changes and interruptions need time. An attractive still can lose when a walk stutters or the listener turns early.

Use [visual_review.py](../TakeFive/generation/visual_review.py) as the starting point for local image reading. Its cast and action judgments have a different purpose. Keep the new comparative rubric separately versioned. A text-only director may receive compact observation summaries if that provider and the text are authorized. Keep the images local.

## 6.3 · Start with an explicit, modest scoring rule

Use scores to organize comparisons and expose tradeoffs. They are proposed engineering defaults. They do not establish film quality.

| Criterion | Weight | A low score means | A strong score means |
| --- | ---: | --- | --- |
| Story or feeling | 30 | The viewer misses the reason for the shot. | The intended thought lands at the right time. |
| Visible action and composition | 25 | The eye goes to the wrong place. | Foreground, contrast and motion lead to the event. |
| Acting and relationship | 20 | The response is generic, early or robotic. | A target, reaction or weight change makes the relationship legible. |
| Flow through adjacent cuts | 15 | Repetition, confused geography or interrupted motion | The cut adds information or a held view lets it develop. |
| Specificity to this place and treatment | 10 | The scene could be anywhere. | One memorable detail supports the chosen viewpoint. |

Use 0 for contradicted, 1 for weak, 2 for clear, 3 for expressive and 4 for unusually effective. Record a one-line observation per scored criterion. Use `sum(weight × score / 4)` for a total out of 100. Where acting is truly absent, choose a different weight profile **before** rendering and normalize to 100. Record an unreadable image as unknown and withhold the total.

Example from [the illustrative decision](examples/decision.json). The current angle earns 2, 3, 2, 3, 1 for **57.5**. The shoulder earns 3, 3, 3, 3, 2 for **72.5**. A striking third angle covers the mouth and cannot win. Require the improvement to be visible in a named frame and the moving edit. The numerical gain by itself does not authorize a change.

Start with a five-point margin for replacing a saved automatic control. With a narrower difference, inconsistent order trials or low confidence, keep the valid incumbent or choose the clearer simpler feasible view. A writer can choose any permissible alternative. Tune the margin on documented comparisons. Do not promote the rule if it rewards oversaturated lighting, large gestures, shallow focus, constant camera movement or mandatory cutting.

## 6.4 · Spend exploration where it matters

| Trial setting | Automatic exploration | Stop rule |
| --- | --- | --- |
| Fast | Existing angle and one challenger on one pivotal beat | One comparison. Keep the best feasible result. |
| Standard pilot | Original plus two alternatives on up to three beats per scene | One targeted revision per selected beat, at most two revisions per scene. |
| Explore | Up to six total views on a requested beat and at most two moving finalists | Two targeted revisions on that beat only, within the remaining global cap. |

Start with three time samples per option, adding an event frame where necessary. Three choices × three beats × three frames is 27 stills for the initial standard pass. Render a short moving preview for finalists using one staged scene. Reuse identical views. Use fewer options when the existing composition already works. Keep the existing valid angle when no plausible improvement is available.

Apply a whole-production cap as well. Start with at most 12 auditioned beats and six optional creative revisions per episode, shared across scenes. Select those beats by dramatic importance, uncertainty and risk of losing an action. A hard fault in another beat still gets its existing technical check. Respect the smallest remaining limit across local inference time, optional audition wall time, provider authorization, correction count and protected inputs. Log CPU Blender time separately. A long episode must not multiply a per-scene allowance indefinitely.

## 6.5 · Correct the earliest cause

| Evidence | Permitted next attempt | Preserve |
| --- | --- | --- |
| Layout blocks a mandatory path | Adjust one unprotected placement or route before freezing | Locked features and story order |
| Geometry is valid but the hand is hidden | Change camera position, height or timing | Actual movement and object history |
| Good pose but flat acting | Change one actor's attention or action release, rebake the affected range | Partner track, dialogue and contacts unless actually dependent |
| Strong guide but wrong photographed state | Restage the affected opening or endpoint using the evaluated view | Approved cast cards and other shots |
| Accurate endpoints but video loses grip or turns away | Try one compatible motion variant if the allowance permits | Matched endpoints, voice and guide |
| An effective moment dies in the cut | Try a slip inside available handles | Existing takes and uninterrupted soundtrack |

Keep both candidates. Try a correction only with a specific hypothesis, measurable expected difference and permitted scope. Reject a duplicate input hash. Stop on success, exhaustion, repetition, no visual gain or conflict with a lock. Revert to the best valid result. Preserve the last good release if a mandatory event still fails. Show the problem and precise suggested remedy in Studio. Optional taste work never strands an otherwise valid first cut.

## 6.6 · Let the filmmaker teach it

Offer **Use this once**, **Prefer this in this series** and **Forget preference**. Keep a local, inspectable record with the two compared candidate IDs, reason in the writer's words, applicability, timestamp and version. “Hold on the listener when a secret lands” is useful for a reveal. “Use close-ups everywhere” is seldom a valid inference. Store the latter only if the writer explicitly says so.

Begin with explicit choices and a few examples retrieved by situation. Do not train a model, infer consent from playback, or make previous taste binding. Use new preferences only on a requested re-evaluation or a fresh director run. A camera override is still a camera override.

**Exit.** On blinded held-out pairs, measure agreement with reviewers, ties, order flips, missed hard faults and unnecessary replacements. Keep disagreement visible. If the critic cannot distinguish deliberately better and worse examples, retain the audition sheet and human selection while improving automatic ranking.
