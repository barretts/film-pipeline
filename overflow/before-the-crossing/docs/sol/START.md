# TakeFive handoff for GPT-6.2 Sol

Select GPT-6.2 Sol in a fresh Codex chat opened at `F:\film-pipeline`. Sol implements the software. DeepSeek directs individual scenes.

> Read AGENTS.md, docs/sol/START.md and part 4A in docs/sol/PLAN.md. Resume when I ask for dialogue on the new Blender-first path. Use the saved motion timeline for timing and preserve the verified Jeep movie.

## Current handoff

- **Complete** — 1A. The launcher prints two JSON messages. The example matches the original writer prompt character for character. Unicode and line endings were preserved, and blank and malformed input produced local errors.
- **Complete** — 1B. The first request finished with `length` after 16,000 reasoning tokens, with a USD 0.0016033 charge. The second request used default reasoning and provider completion sizing under the writer's uncapped authorization. Relace returned final Python with finish reason `stop`, 73,678 completion tokens including 59,377 reasoning tokens, and a USD 0.0073711 charge. Both raw responses, receipts and consumed authorizations are under `TakeFive/work/direct-guide`. The second run is `run-s4swovh0`.
- **Complete** — 1C. Blender 5.2.2 saved and reopened the untouched DeepSeek guide at 192 frames and 24 fps. It is 1280 × 720 with cuts at frames 1, 49, 97 and 145. Each camera moves during its shot. The build folder is `TakeFive/work/direct-guide/build-y5n6xgsm`. The writer can now play the guide and decide whether to proceed. [Editable guide](../../TakeFive/work/direct-guide/build-y5n6xgsm/guide.blend)
- **Authoring cutover** — The CLI and Studio send new and revised scripts to the same Blender director. Fresh prose no longer enters the room and fixed-action planners or the direct-to-video fallback. Saved cuts stay accessible.
- **Film verified** — The normal launcher read all four cameras from the saved Jeep guide, exported guide clips and endpoint frames, realized both endpoints with FLUX and rendered one H3 take per cut. The assembled movie is 640 × 352, 192 frames and eight seconds. Each take used its matching Blender guide and was cut back to its 48-frame edit. A repeat reused the byte-identical MP4. [Movie](../../TakeFive/work/direct-guide/film-74e84114783b370c/film.mp4) · [Cut manifest](../../TakeFive/work/direct-guide/film-74e84114783b370c/guide-export.json)
- **Goal** — Give a writer a direct path from prose to an editable animated Blender scene, then to a rough vertical film. Preserve creative decisions across edits.
- **First deliverable** — A working direct request path. The first creative milestone ends at an unrendered eight-second Blender file.
- **Local reference** — [DeepSeek project](../../inbox/deepseek_jungle_chase/) and [movie](../../inbox/deepseek_jungle_chase/deepseek_jeep_chase.mp4). The owner supplied these locally. If missing, report the gap. Never send them to an API by default.
- **Implementation sequence** — [Plan](PLAN.md). This supersedes the earlier camera-audition-first proposal for this work.

## Preview the request

From the repository root in PowerShell:

```powershell
.\TakeFive\Make-Blender-Guide.cmd .\TakeFive\examples\floodline\direct-guide.txt
```

Part 1A added the launcher, [request preparation](../../TakeFive/generation/direct_guide.py) and [the original prompt](../../TakeFive/examples/floodline/direct-guide.txt). The preview loads only the prompt file and prints the proposed messages. Inference spend for part 1A was $0.

## Submit one request

With a writer-approved cap, add `--submit --budget-usd <USD>`. The launcher sizes the completion limit from the available budget and current prices. With explicit authorization to spend without a cap, use `--submit --uncapped`. That leaves the completion limit to the provider. The launcher uses `OPENROUTER_API_KEY` or the file supplied via `--env-file`. It pins `deepseek/deepseek-v4.1-flash-1214`, preserves its default reasoning and disables provider fallback. The receipt records the actual charge when available.

Find the outgoing request, raw response body and receipt in the printed run folder under `TakeFive/work/direct-guide`. With `TAKEFIVE_WORK` configured, the run is saved under that work directory. A response with final Python content can produce `generated.py`. The provider's actual reasoning usage will be visible in the receipt when reported.

## Build an editable guide

After reviewing the returned source, pass the exact saved `generated.py` path to the launcher. Set `--blender` if the installed binary is outside TakeFive's usual lookup paths.

```powershell
.\TakeFive\Build-Blender-Guide.cmd '<path to generated.py>' --blender 'F:\ue\Blender 5.2\blender.exe' --expect-seconds 8
```

The build command saves the unchanged source copy, `guide.blend`, the Blender logs and the reopened scene's duration and camera in `guide.json`. Open the guide in Blender to judge the result.

## Render the verified Jeep guide

```powershell
.\TakeFive\Make-Episode.cmd .\TakeFive\examples\floodline\direct-guide.txt --blend '.\TakeFive\work\direct-guide\build-y5n6xgsm\guide.blend' --blender 'F:\ue\Blender 5.2\blender.exe' --preview
```

This reuses the saved DeepSeek direction. The verified local render took about eight minutes and 38 seconds with zero API charges. The first output has a silent soundtrack and visible continuity drift, including an extra dinosaur in some frames. Automatic dialogue and recurring cast integration for fresh Blender files remain open.

## Working agreement

Use one part per request. The repository's 15-minute active-work limit applies. If a part needs longer, leave a checkpoint in the handoff and resume that part next time. Keep output short. Read individual functions and relevant log tails. Avoid whole project dumps, broad test campaigns, extra generations and speculative cleanup. Preserve user edits and prior films.

At each stop provide a short handoff containing the part, changed paths, observed result or exact error, money spent if known, and next authorized action. For subsequent chats replace the starting part in the prompt with the exact next part. A fresh chat can resume from this file and the last handoff. Keep credentials, provider responses and generated work out of Git.

For a paid step, the writer names the one run, model and maximum spend. For a render, the writer names the one output. A plan or an earlier session's approval does not authorize spending. Never launch an automatic retry. Keep the first attempt available even when incomplete.
