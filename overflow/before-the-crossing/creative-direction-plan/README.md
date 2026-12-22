# TakeFive · A director with choices

**Implementation plan • 21 December 2026 • Proposed work**

Give TakeFive a story. It should give you a watchable vertical film, an editable Blender performance and the ability to change your mind. The director should have a reason for each important choice that you can see on screen. The writer can leave every technical choice to the system.

**Start by proving one better shot.** Give the same performance to several cameras. Show the director what each camera really sees. Let it pick the version that best tells this part of the story, then compare that choice with the existing cut without revealing which is which. Do this before rebuilding the entire cast or spending a night on video generation.

[Open the illustrated reader](START-HERE.html) · [First implementation steps](00-baseline.md) · [All work packages](work-packages.md) · [Worked film treatments](examples/treatments.md)

## What gives the director taste?

A language model can describe a beautiful shot and still select an ordinary one. Give it a specific audience experience to aim for, tools capable of producing real alternatives, images to judge, and a reason to keep the alternative that works. Make evidence of the result matter more than the eloquence of the pitch.

| Give it | What changes on screen | How we find out |
| --- | --- | --- |
| A point of view | A scene belongs to someone. We know when to leave a speaking face for a listener. | Ask a viewer whose reaction changed the scene and when. |
| Better material | A recognizably different body reaches around a credible counter, picks up an object and carries its weight. | Inspect silhouettes, hands, eyelines and motion in a silent Blender playblast. |
| Freedom within the room | A low view along a shelf, a two-shot and an opposing shoulder can all cover the same performance. | Compare their actual frames with identical world transforms and sound. |
| An incentive to explore | It must try genuinely different ways to convey an important beat, including the existing solution. | Save the candidates, the principal visible difference and the reason one wins. |
| Permission to exercise restraint | A still camera and a long hold can win when they reveal the most. | Include a scene where an extra cut spoils the reveal. |
| Memory of your taste | Choosing a restrained reaction can influence future suggestions if you ask for that. | Try the same brief with and without the saved preference. Confirm it can be removed. |

## Build order

| Phase | Deliverable | Demonstration |
| --- | --- | --- |
| [0 · Baseline](00-baseline.md) | Pinned controls, paired viewing protocol and a trace of today's director | Follow one decision from script to pixels. |
| [1 · Creative brief and skills](01-director-and-skills.md) | Shared craft guidance, intent, authority and budgets | See the actual instructions each model receives. |
| [2 · First visual choice](02-camera-audition.md) | One inexpensive camera audition on a frozen stage | Change the lens and position without moving a hand or retiming a word. |
| [3 · Production design](03-production-design.md) | Walkable, dressed and lit sets with visual asset selection | Recognize one tiny shop from opposing angles. |
| [4 · Cast and acting](04-cast-and-performance.md) | Rigged doubles, wardrobe, motion clips, gestures and physical contact | Two bodies perform the same action at different heights. |
| [5 · Cinematography and editing](05-cinematography-and-editing.md) | Camera paths, scene-wide coverage, live reactions and cuts across speech | Compare a sustained master with a revealing cut on the same clock. |
| [6 · Review and revision](06-review-and-taste.md) | Local visual criticism, bounded corrections and an optional taste record | Catch an occluded action and preserve a beautiful quiet hold. |
| [7 · Film and Studio](07-film-and-studio.md) | Matched guides, photographic endpoints, native speech and selective editing | Watch the final MP4, then revise only one camera. |
| [8 · Evaluation and release](08-evaluation-and-release.md) | Blind comparisons, generalization, partner exercise, cost and recovery | Repeat unaided on a fresh room and a connected series. |

Phases 3 and 4 can proceed independently once the first camera experiment works. Phase 5 first runs on today's assets. Phase 6 adds richer criticism to the basic comparison from phase 2. Integrate each proven improvement behind the same normal launcher. Keep the smallest useful version at every step.

## Working references

- [Eight craft briefs](craft-briefs.md) give the future runtime and project skills a common vocabulary.
- [Data, source files and reuse](engineering.md) identifies the integration points, execution order and proposed records. [Example decision](examples/decision.json) is illustrative data.
- [Treatments](examples/treatments.md) cover the store and a dialogue scene. [Audience review card](templates/viewing-card.md) and [run ledger](templates/run-ledger.md) record results.
- [Work packages](work-packages.md) give a developer a commit-sized sequence and stopping points.

## What stays fixed

Use [the project's six promises](../docs/editable-production-plan.md#objective) and [existing acceptance checks](../docs/editable-production-checks.md) throughout. Preserve plain-language writing, exact dialogue, editable choices, one continuing world, bounded spend and independent use by either partner. Aim for 9:16 episodes of one to three minutes. A ten-second story can end after ten seconds.

Treat this folder as design documentation. All additions, scores, proposed names, estimates and examples are specifications for future work. Existing commands are explicitly identified. No production defaults change by opening these files. A convincing animatic is an intermediate test. The release decision belongs to the actual finished film.
