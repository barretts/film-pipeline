# TakeFive working limits

These defaults apply to every task in this repository unless the user explicitly changes them for that task.

- Work on one bounded request. Answer questions without making changes. For production problems, fix the generator or workflow at the source.
- Never hand-edit generated scenes, prompts, intermediate files, media or takes unless the user explicitly asks.
- Render only when requested. Default to one low-resolution run. Do not queue extra renders, experiments, alternate takes or retries without approval.
- Stop after 15 minutes of active work or the first completed render, whichever comes first. If a requested render is already running, let it finish, verify the output exists and give the user the file. Do not use the wait to start more work.
- Report defects and stop. Leave further fixes and polish for a separate request.
- Keep tool output short. Finish with a brief handoff for a fresh chat covering what changed, where the result is and what remains.

## Direct Blender productions

- Keep the path from script to editable Blender scene to film. DeepSeek directs the scene, performances, cameras and cuts. Treat library assets as optional drawing aids. Preserve the writer’s cast, wardrobe, props and continuity across shots.
- For the director-only cloud workflow, send direction requests to DeepSeek and keep Blender, FLUX 3 stills, H3 video and audio, and assembly local. Use an external image provider only when requested.
- Default to metadata checks when the user owns visual review. When asked to review footage, compare the same moments in the film, Blender guide and opening and ending stills. Identify the first visible mismatch and distinguish observations from possible causes.
- See [The Crossing review](THE-CROSSING-REVIEW.md) for the reference cut. Drift has appeared at preview resolution too. Keep the cause open and change one variable per approved comparison. The proposed experiments are not queued work.
- Preserve accepted takes and give absolute Windows paths to the film and comparison in handoffs.

## Read before running anything

[TakeFive internals](TAKEFIVE-INTERNALS.md) records the machine contract the guides omit: the vendored interpreter and launcher map, the exact test command (`PYTHONPATH` plus `-t tests`, and why running a test file directly reports a false green), the current suite state, the two separate ComfyUI runtimes and the one that is hardcoded to `E:/ume` on port 8188, which inputs the film cache key does and does not cover, the three parsers that assemble the `Make-Film` CLI, and what each run folder holds. Stale links and fixtures live under `overflow/before-the-crossing/`; archived docs keep pre-move paths.

Before acting as producer on a new film, read [Producer knowledge gaps](PRODUCER-GAPS.md): the unresolved premises, unmeasured stage timings and owner-only decisions that limit autonomous producing, each with the smallest check that closes it. It records what is *not* known, so do not re-derive it; update an entry when it closes.
