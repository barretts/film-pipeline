# Write and continue a TakeFive show

## Continuity before the first line

Use the existing folder and show slug. The drop launcher takes the number from `01.txt`, `02.txt` and so on and the series from the parent folder unless overridden. A fresh slug prevents an unrelated cast from being inherited. Avoid a second file for the same episode in a batch.

For episode N, find `TakeFive/output/series/<slug>/eNN/current.json` for **N minus one**. Resolve its `version` under that same directory. Read the revision's `input.txt`, `continuity.json`, and final beats in `director.json`. Review the end of the approved movie if available. Check the following.

- `people` holds appearance, voice, wardrobe and saved portrait views. `places` carries the set, kit and views. `props` records owner and, when available, physical asset, holder, hand or support and state.
- `history` records previous words and actions. Preserve knowledge separately for each character. Someone absent from the reveal may still believe the lie.
- Check the final projection in `blocking/timeline.json` for the actors' actual positions. When continuing seconds later, describe where they now stand and what they are doing. A sequel can inherit a room without automatically inheriting every pose.
- If there is no completed revision, use earlier drafts in order with `check_script.py`. Call the result provisional. Finish a preview or production movie before a normal numbered sequel run. Revisit sequels in order after a material change. Never manufacture a pointer.

## Screenplay vocabulary

Use [the two linked templates](../assets/last-caller/) and [a longer produced example](../../../../TakeFive/examples/second-slice/01.txt). Older examples may deliberately turn off motion guidance. Follow the active project's camera preference on new work.

| Place in the text | What to write |
| --- | --- |
| Header | `Title: Last Caller - Wake Up`. For new roles use `Cast Tess (Kristin): ...` and `Wardrobe Tess: ...`. Keep the show name stable across folders. Separate enduring features from clothes. Use distinctive silhouettes or colors that read on a shoulder and cuff. |
| Returning performers | In a sequel inherit the role. In a new story replace Cast with `Actor Tess: saved-id@version` copied from a real review. The optional version is 16 hex characters. `.\TakeFive\Make-Film.cmd --list-actors` lists saved IDs. Add a fresh wardrobe. |
| Appearance and voice | `Portraits: all` or `Portraits: Tess, Cal` requests extra portrait angles when missing. Use Piper Kristin and Ryan for a lightweight rehearsal, or installed Kokoro voices such as `af_bella` and `am_fenrir`. Keep the voice with the role. `Pronounce Name: phonetic spelling` changes speech. |
| Shared set | Declare `Location Lobby: ...` once, then `Kit Lobby: reception`. Start `INT. Lobby` or `EXT. Street`. Put `View Tess: Wall only. Brass hooks on green plaster.` and `View Cal: Wall only. Reverse angle toward blue glass doors.` **after** the heading. Describe walls visible from the camera behind each subject. |
| Objects | Declare `Prop token: A brass key on a red leather fob.` before use. Signify each required appearance with `@token` in the action. Never put an ID in dialogue. Give separate physical copies distinct IDs. See [physical staging](../../takefive-blender/references/staging.md). |
| Shot | Leave a blank line between shots. Lead with a unique `[beat:offer]`, using a short lowercase letter/digit slug with optional hyphens or underscores, up to 48 characters. Avoid `shot001` names. Keep names stable when inserting new beats. |
| Acting | Give an actor an observable action, a target and an end state. Put `Tess: I saw her upstairs.` on its own line without quotes. Another onscreen speaker starts a new shot. Put two visible people in a silent two-shot. Use `Tess (off): ...` over a visible listener or insert. |
| Timing | `Hold: 2.5` is a minimum in seconds, allowed from 0.75 to 12. Speech can extend it. `(beat)` hesitates, `(tight)` reduces padding, `(slow)` or `(quick)` affects reading. Never combine tight with beat, bridge or `[cut]`. Split long speeches at a change of thought. |
| Sound | Choose one `Cue:` per shot from `footsteps`, `typing`, `knock`, `door`, `bell`, `click`, `rain`, `wind`, `static` or `none`. Describe a down-glance and hidden hands for offscreen typing. Avoid introducing an unwanted visible keyboard. |
| Production | Use `Follow Blender: yes` once in the header. Give the camera a size and optional move. Leave `Camera` open when relying on automatic coverage. Use [the director's examples](../../takefive-director/references/coverage.md) for bridges and reverses. |

Choose at most one major action per beat. A short test can be a two-shot, exchange, reaction, insert and sting. For a minute or more build several changes of advantage with a payoff between them. Do not fill time with repeated pauses. Measure after recording. Keep captions optional and outside the source dialogue.

## Prose and diagnostics

If prose is requested, give an opening location, cast and clothes, then one paragraph per shot with at most one attributed quoted turn. Place prop declarations and placement notes above the story. Keep exact `@id` references. See [the sealed envelope](../../../../TakeFive/examples/sealed-prose.txt). For strict camera or word-cut control, convert the approved prose into the structured format. The local prose planner can choose different framing.

The draft checker resolves saved performers, parses text and stages props using local rules. It chains state in memory. A clean report leaves timing, image identity, the eventual director's choices and visual continuity untested. Correct unknown roles, missing IDs, impossible placements and invalid cuts in the source. If the user only requested writing, provide the corrected script and mark any unmeasured length as an estimate.
