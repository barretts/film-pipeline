# Directing TakeFive with DeepSeek

[Start a Sol session](START.md) · [Working limits](../../AGENTS.md) · [Reference movie](../../inbox/deepseek_jungle_chase/deepseek_jeep_chase.mp4) · [Reference Blender scene](../../inbox/deepseek_jungle_chase/jungle_jeep_allosaurus_guide.blend)

## Objective

A writer supplies prose. DeepSeek authors an editable Blender animation. The saved Blender scene owns space, timing, camera moves and cuts. TakeFive reads those decisions to produce a rough film. The writer can revise any stage and reuse the rest. The long-term target is connected vertical episodes lasting one to three minutes.

Sol owns implementation. DeepSeek owns direction. The writer owns acceptance and spending. Run one numbered part per request and stop at its stated output. Work from the repository root. Source paths below are relative to TakeFive unless otherwise stated. Part names describe proposed work.

## Phase 1 — Get the writer's actual prompt to DeepSeek

### 1A · Local request preview

Add one small direct-guide command that reads a UTF-8 text file. Start with the owner's exact input below. The existing Floodline example includes extra creative direction and changes the experiment.

> Make an 8 second blender animation blend file (not rendered) that I'll use as a guide for a video generator. i want an open top jeep driving through lush jungle being chased by an allosaurus. be creative. girl and guy in the jeep. daytime.

Keep the user message intact. Separate technical instructions should ask for self-contained Blender Python that constructs the scene, animation and active cameras. The local runner handles saving. Leave shot count, choreography, lenses and art direction open. Skip room classification, lists of permitted actions and compulsory skill text. Show the proposed messages locally and stop.

### 1B · One paid request with a useful receipt

Reuse the existing OpenRouter credential lookup. Verify the exact provider identifier for the owner's DeepSeek V4.1 Flash 1214 against the available catalog before spending. Stop if unavailable or ambiguous. Record the selected ID, settings and spend ceiling. Limit output against the approved budget, account for input and disable retries and model substitutions. Never print credentials.

Save the response body before parsing, HTTP status, request ID, finish reason, reported usage and cost in a private local run folder. Keep the original output and extract the Python into a separate file. On failure report the actual error or empty response details. Unknown cost stays unknown. Stop with the script or the precise failure. A previous wrapper discarded the evidence on empty content.

### 1C · Build the first editable file

Treat generated Python as untrusted code. Inspect it before execution. Use Blender in an isolated environment with no network, credentials or writable project access beyond a disposable output folder. Factory startup and disabled auto-execution alone do not isolate explicit Python. If safe execution is unavailable, stop with the source and explain the blocker.

Use the installed Blender version, save a new .blend and retain stdout and stderr. Confirm the file opens and its frame range divided by playback rate gives eight seconds. Deliver it to the writer for playback. Stop before rendering. Compare by eye with the local reference only if requested. A first result that misses the chase is a finding to report.

## Phase 2 — Use Blender's timeline directly

### 2A · Read a saved scene

Use the supplied reference .blend as a read-only input. Inspect the active camera, camera-bound timeline markers, frame range, frame rate and aspect. Each bound marker starts a shot. An ordinary event marker stays inside its shot. A scene with one active camera needs no markers. Save a small derived shot list beside the project. The reference builder specifies frames 1–60, 61–126 and 127–192, with a jaw snap at 186. Compare with the actual file and report discrepancies. [Builder](../../inbox/deepseek_jungle_chase/build_scene.py)

### 2B · Extract the guide on request

Evaluate the active Blender camera on every frame including animated lens, height, constraints and tracking. Preserve the continuous world clock. Extract each shot's first and last images and guide clip from the same frame sequence. Respect the author's aspect ratio. For new vertical films request 9:16 up front. A guide-only build remains available without rendered frames. Stop after one authorized low-resolution preview.

### 2C · Preserve hand edits

Allow an existing .blend as the starting point. Refresh its shot list after a saved camera or timing edit. Keep original direction, generated Python and edited Blender files separate. Reopening a project reads the chosen file. Explicit redirection creates a new numbered folder by default. Stop with a working reopen path.

## Phase 3 — Connect the film pipeline

### 3A · Replace the mandatory staging path

Trace generation/editable.py and generation/episodes.py through takefive/production_plan.py, takefive/production_director.py and steering/production_blender.py. Route new productions to the direct guide command. Replace downstream dependencies on mandatory room, fixture, action and camera classifications with the Blender timeline and exported frames. A car or creature can be animated directly. Keep cast, prop libraries and useful rigs as optional resources. Stop when the normal entry point can open the resulting scene.

### 3B · Produce one guided video

Use the existing photo and H3 workflow with one explicitly authorized short shot. Feed it the matching camera view, endpoint frames, timing, guide and available identity references. Preserve native sync. Save the selected workflow, seed and actual input references for replay. Surface unsupported combinations before submitting. Stop at the first clip and report any deviation from Blender.

### 3C · Assemble a scene

Use the original timeline to trim model padding and assemble the approved shots at their exact cuts. Keep sound on a continuous clock. Deliver one rough cut when explicitly requested. Compare movement across one cut and report visible drift. Do not repair individual shots automatically.

## Phase 4 — Bring back the storytelling tools

### 4A · Characters, voice and dialogue

For dialogue, resolve persistent actor and wardrobe IDs and voice choices before direction. Use takefive/story_audio.py to obtain actual line durations and provide them to DeepSeek along with the untouched dialogue. Keep speaker timing independent of camera changes so a line can continue over a listener reaction. Silent action skips this work.

### 4B · Continuity across episodes

Pass only relevant cast, location and object references, the last accepted state and optional writer sketch. A recurring set can reuse an approved Blender scene. DeepSeek may create new geometry freely. Preserve user-assigned IDs through handoffs and save the ending state alongside the accepted cut. Stop at the first connected scene.

### 4C · Studio and selective changes

Expose direction, open Blender, refresh from saved file, preview and render through generation/studio.py. Show which shots and costs an edit affects before submitting work. Reuse matching footage and sound. A moving camera can affect a whole shot, and changes to shared geometry may affect multiple shots. Preserve the earlier revision. Stop after one writer-selected edit.

## Phase 5 — Remove the displaced machinery

### 5A · Remove old creative restrictions

Once direct production works, remove the former director entry points and their exclusive schemas, fixed action validators, mandatory room fitting, compulsory camera rescue and automatic creative repair loops. Remove obsolete tests tied solely to those rules. Check callers first because some modules also contain reusable helpers. Keep the previous implementation in Git history. Preserve existing media and user projects. Report any old project that can only be opened as saved media or Blender files.

### 5B · Give the workflow to the writer

Replace stale launcher instructions with the shortest working path from script to .blend, edited scene and finished rough cut. Show how to stop before chargeable stages. Have a writer try an ordinary conversational scene when they choose. Record where they needed help. End there.

## Stopping conditions and risks

The aim is to see the first result quickly. A failed part ends with its saved evidence and one proposed change. No extra paid calls, alternate takes, manual fixes, broad regression suite or video run are bundled into the plan. Model availability, isolated Python execution, unstable output and downstream dependence on old staging data are the main unknowns. A single prompt in a tool-enabled app may involve several internal actions. The inbox includes camera tuning and verification scripts. One chat completion may produce a different result.

## Evaluation and planning estimate

The first decision is whether the writer likes the untouched Blender animation. Spend further effort on extraction only after that decision. The second decision is whether a guided H3 shot follows the moving camera. The last is whether the writer can change a shot and continue the story without assistance.

Rough active engineering estimates assuming usable local Blender isolation and reusable media interfaces are 1–3 hours for phase 1, 2–4 for phase 2, 4–8 for phase 3, 4–8 for phase 4 and 2–4 for phase 5. Re-estimate after the first file and first guided shot. These figures exclude inference waits and new isolation infrastructure. Each part can span several bounded Sol sessions.
