# TakeFive handoff for GPT-6.2 Sol

Select GPT-6.2 Sol in a fresh Codex chat opened at `F:\film-pipeline`. When ready for a paid trial, fill in the budget and paste the block below. Sol implements the software. DeepSeek directs individual scenes.

> Read AGENTS.md, docs/sol/START.md and part 1B in docs/sol/PLAN.md. I authorize one OpenRouter request for TakeFive/examples/floodline/direct-guide.txt on DeepSeek V4.1 Flash 1214, with a maximum spend of [amount in USD]. Run the prepared launcher and let it check the model and budget before submitting. Save the raw response and receipt, then stop. If the request cannot fit the cap or the model is unavailable, show me the blocker.

## Current handoff

- **Complete** — 1A. The launcher prints two JSON messages. The example matches the original writer prompt character for character. Unicode and line endings were preserved, and blank and malformed input produced local errors.
- **Implemented locally** — 1B. The launcher checks the exact model and reserves against the model's full input context plus the capped completion. Simulated success, errors and timeout verified one POST per attempt and raw body retention. The public catalog contained the pinned model. The live paid request still needs the writer's spending limit.
- **Implemented locally** — 1C. The existing Blender 5.2.2 saved and reopened a small animation with 192 frames at 24 fps. The source copy matched the input bytes. The live DeepSeek guide awaits the paid response.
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

With a writer-approved cap, add `--submit --budget-usd <USD>`. The launcher uses the `OPENROUTER_API_KEY` environment variable or the file supplied via `--env-file`. It pins `deepseek/deepseek-v4.1-flash-1214`, limits the completion to 16,000 tokens by default and disables provider fallback. A free catalog lookup checks the model and prices before the POST. The initial catalog check yielded an estimated ceiling of USD 0.045251584. Prices and availability are checked again at submission. The estimate is a local preflight and the receipt carries the actual reported charge when available.

Find the outgoing request, raw response body and receipt in the printed run folder under `TakeFive/work/direct-guide`. A successful response also produces `generated.py`. With `TAKEFIVE_WORK` configured, the run is saved under that work directory. Inference spend during 1B implementation was $0.

## Build an editable guide

After reviewing the returned source, pass the exact saved `generated.py` path to the launcher. Set `--blender` if the installed binary is outside TakeFive's usual lookup paths.

```powershell
.\TakeFive\Build-Blender-Guide.cmd '<path to generated.py>' --blender 'F:\ue\Blender 5.2\blender.exe' --expect-seconds 8
```

The printed build folder contains the unchanged source copy, `guide.blend`, the Blender logs and the reopened scene's duration and camera in `guide.json`. Open the guide in Blender to judge the result. Rendering starts only on a separate request.

## Working agreement

Use one part per request. The repository's 15-minute active-work limit applies. If a part needs longer, leave a checkpoint in the handoff and resume that part next time. Keep output short. Read individual functions and relevant log tails. Avoid whole project dumps, broad test campaigns, extra generations and speculative cleanup. Preserve user edits and prior films.

At each stop provide a short handoff containing the part, changed paths, observed result or exact error, money spent if known, and next authorized action. For subsequent chats replace the starting part in the prompt with the exact next part. A fresh chat can resume from this file and the last handoff. Keep credentials, provider responses and generated work out of Git.

For a paid step, the writer names the one run, model and maximum spend. For a render, the writer names the one output. A plan or an earlier session's approval does not authorize spending. Never launch an automatic retry. Keep the first attempt available even when incomplete.
