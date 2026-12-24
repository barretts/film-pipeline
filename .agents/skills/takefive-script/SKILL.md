---
name: takefive-script
description: Write, continue or revise TakeFive vertical drama from a premise, prose, dialogue or an existing episode. Use for numbered .txt screenplays, short-form story structure, persistent actors, voices, wardrobe, room and object IDs, line timing or episode continuity. Produces a script and checks its structure without rendering a film.
---

# Write the episode

For an editable production, start with the writer's ordinary prose and quoted dialogue. Let the local or explicitly selected text director infer the physical scene, props and cuts. Give the story to `TakeFive/Open-Studio.cmd` or `Make-Episode.cmd --editable`. A top-down drawing with a scale and notes is optional. Describe the point of an arrow in words. A sketch establishes relationships and leaves room for realistic depths. Keep intentional diagonals. Use `--continue-from` with the chosen finished folder for sequels. The numbered screenplay directions below also support the earlier structured path.

1. Locate the active show and the user's requested stopping point. Preserve approved dialogue, beats and creative constraints. For a new show choose a unique slug and use `TakeFive/scripts/<slug>/01.txt` unless the user provided a source folder. Keep existing scripts where they are. Write plain UTF-8. Give a text-only response if requested.
2. For a sequel, read the previous script and the [continuity checklist](references/writing.md). Track who knows the secret, what each person wants, where each person last moved, and who now has each object. Use the previous completed revision when available. Distinguish draft assumptions from published facts.
3. Start with an interruption or a visible contradiction. Give the characters opposing immediate goals. Let a physical clue or a reaction change the meaning of the conversation. End on a decision or reveal that makes the next episode necessary. For 9:16, keep one important action legible at a time. Aim for 1–3 minutes unless a shorter test or another length is requested.
4. Write a structured screenplay for controllable cuts. Use [Last Caller 01](assets/last-caller/01.txt) and [02](assets/last-caller/02.txt) as a linked example. Preserve recurring names, wardrobe and IDs. Give each cut a stable `[beat:name]`. Use one visible speaker per shot. Put the motion and its destination in the action, separate from the words.
5. Set the shot with the Blender camera and put `Follow Blender: yes` once in the header of each new screenplay. Carry the moving actors' actual end positions, facing and object state through the cut. A new angle changes what is visible. It never resets a walk. Use [the directing skill](../takefive-director/SKILL.md) for coverage, performance and mid-line cuts. Respect explicit exceptions on existing work and flag any that compromise matching.
6. Run the local screenplay check below for structured text. Fix errors in the source and rerun. Review the printed speakers, owners and missing guide requests. Prose goes through the local planner instead. A read-through estimates duration. Only voiced planning gives measured timings.

Run from the repository root in PowerShell, substituting the user's script paths in story order.

~~~powershell
$py = '.\TakeFive\runtime\inference-env\Scripts\python.exe'
$skill = '.\.agents\skills\takefive-script'
& $py -B "$skill\scripts\check_script.py" "$skill\assets\last-caller\01.txt" "$skill\assets\last-caller\02.txt"
~~~

For a single sequel add `--previous <path-to-continuity.json>`. This check reads the real screenplay and prop code with local rules. It does not synthesize speech, run a model, publish a revision or replace rehearsal.

Return the script path, story change, last known physical state and any unresolved assumptions. For a script-only task stop here. For a requested rehearsal pass the same file, slug, number and important beats to [TakeFive Blender](../takefive-blender/SKILL.md). Never edit generated JSON to make a script check pass.

See the [writer's guide](../../../TakeFive/WRITING.md) for the full language and the [screenplay parser](../../../TakeFive/takefive/screenplay.py) if an example disagrees with the installed version.
