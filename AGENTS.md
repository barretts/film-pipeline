# TakeFive working limits

These defaults apply to every task in this repository unless the user explicitly changes them for that task.

- Work on one bounded request. Answer questions without making changes. For production problems, fix the generator or workflow at the source.
- Never hand-edit generated scenes, prompts, intermediate files, media or takes unless the user explicitly asks.
- Render only when requested. Default to one low-resolution run. Do not queue extra renders, experiments, alternate takes or retries without approval.
- Stop after 15 minutes of active work or the first completed render, whichever comes first. If a requested render is already running, let it finish, verify the output exists and give the user the file. Do not use the wait to start more work.
- Report defects and stop. Leave further fixes and polish for a separate request.
- Keep tool output short. Finish with a brief handoff for a fresh chat covering what changed, where the result is and what remains.
