# TakeFive handoff for GPT-6.2 Sol

Select GPT-6.2 Sol in a fresh Codex chat opened at `F:\film-pipeline`. Paste the block below. Sol implements the software. DeepSeek directs individual scenes.

> Read AGENTS.md, docs/sol/START.md and only the relevant part of docs/sol/PLAN.md. Implement part 1A only. Preserve the writer's exact prompt. Show the proposed request locally with secrets excluded. Stop before any paid request, Blender execution or rendering. Give me the changed files, the result and a short prompt to continue with 1B. Do not expand scope or start the next part.

## Current handoff

- **Ready** — 1A. This documentation is the starting point. Implementation has yet to begin.
- **Goal** — Give a writer a direct path from prose to an editable animated Blender scene, then to a rough vertical film. Preserve creative decisions across edits.
- **First deliverable** — A working direct request path. The first creative milestone ends at an unrendered eight-second Blender file.
- **Local reference** — [DeepSeek project](../../inbox/deepseek_jungle_chase/) and [movie](../../inbox/deepseek_jungle_chase/deepseek_jeep_chase.mp4). The owner supplied these locally. If missing, report the gap. Never send them to an API by default.
- **Implementation sequence** — [Plan](PLAN.md). This supersedes the earlier camera-audition-first proposal for this work.

## Working agreement

Use one part per request. The repository's 15-minute active-work limit applies. If a part needs longer, leave a checkpoint in the handoff and resume that part next time. Keep output short. Read individual functions and relevant log tails. Avoid whole project dumps, broad test campaigns, extra generations and speculative cleanup. Preserve user edits and prior films.

At each stop provide a short handoff containing the part, changed paths, observed result or exact error, money spent if known, and next authorized action. For subsequent chats replace the starting part in the prompt with the exact next part. A fresh chat can resume from this file and the last handoff. Keep credentials, provider responses and generated work out of Git.

For a paid step, the writer names the one run, model and maximum spend. For a render, the writer names the one output. A plan or an earlier session's approval does not authorize spending. Never launch an automatic retry. Keep the first attempt available even when incomplete.
