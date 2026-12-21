# 7 · Carry the selected decisions into the movie

[Plan](README.md) / [Review](06-review-and-taste.md) / [Next · Release](08-evaluation-and-release.md)

**Deliverable.** Paste a story and press **Direct this story**. The user gets a watchable draft with a traceable performance, camera, photo and motion choice. They can open any stage for a precise change. An approved setup survives the trip from Blender to H3 and back into the editor.

## 7.1 · Produce two views of the same Blender data

1. **For the filmmaker**, render the shaded voiced rehearsal with the approved camera, real silhouettes and the intended lighting. Offer optional overlays for contacts, mouth, gaze and landmark IDs in review only.
2. **For generation**, derive a clean steering image sequence from the identical evaluated rig, camera, time and geometry. Compare today's proxy, simplified shaded bodies and the more detailed rig under otherwise matching conditions. Export masks, depth and screen coordinates for inspection. Only supply inputs the selected generation workflow actually supports.
3. Use the same projection convention everywhere. Include tested conversion between Blender's normalized coordinates and image top-left coordinates. Include pixel aspect and the final 9:16 crop. Reproject an asymmetrical landmark and an actor's raised right hand at both ends. A horizontal flip should fail.
4. Save both bindings with actual frame numbers, hashes and scene times. Preserve the edited Blender file and any imported source images. Never flatten the editable rehearsal into a video-only reference.

## 7.2 · Ground the photos

Use [story_pictures.py](../TakeFive/generation/story_pictures.py) and [physical_photos.py](../TakeFive/generation/physical_photos.py) to translate the chosen camera's visible facts. Derive angle descriptions from the true pose. Include only projected people, costume, foreground side, support, landmark and prop state. Describe an intentional shoulder as the listener's shoulder, with face outside frame. A cropped hand must inherit its owner's skin and sleeve.

- Generate the opening from the correct instant. For a retrieval it is permissible to show a hovering hand. The object still rests on its support.
- Use an ending anchor when position, angle or possession changes enough to need one. For the ending of a pickup, give the model the evaluated destination and the same product identity. A source photo that overwhelms the new hand state can create a frozen pair. Preserve contact timing in the moving guide.
- Require evidence of changed state in addition to pixel difference. A changed shelf texture cannot prove the can moved into a hand. A returning tap may legitimately begin and end in the same position. Inspect its middle.
- For a talking hold, test whether an end anchor harms lip movement. Avoid unnecessary anchors inside active syllables. Verify every accepted endpoint actually appears in the final graph with the intended frame index.
- A failed auto photo can get one bounded correction focused on the demonstrated issue. Manual photos are protected. Show an incompatibility with the new lens or action and offer an explicit decision.

## 7.3 · Verify the path H3 really used

[episode_guides.py](../TakeFive/generation/episode_guides.py) conforms the guide to the shot, head, tail and model grid. [h3.py](../TakeFive/generation/h3.py) builds the actual graph. Capture requested mode, realized mode, camera/guide hashes, opening and ending indices, audio digest, source crop, model, retry reason and selected attempt. A matching name alone provides weak evidence.

| Shot | First experiment | What could invalidate it |
| --- | --- | --- |
| Shared room, hand action or travel | Guided REF2VA route using the real selected Blender sequence | The model ignores the turn, duplicates a prop, remaps an exit or invents a different room. |
| Visible speech on the staged angle | Native audio-conditioned guided shot with one visible speaker and verified stem | Mouth stays still, listener mouths the line, camera turns or voice is late. |
| Isolated dialogue fallback | Where already supported and appropriate, compare native FL2VA from the same opening and recording | This path does not consume the same moving guide. Label it distinctly. A mandatory guided shot cannot silently lose its guide. |
| Difficult two-face conversation | Test shared frame against isolated shoulder coverage with one audible source | The wrong face speaks. Choose the viable composition that preserves the line and relationship. |

Keep the audio clock continuous. Preserve dry actor stems, separate practicals and editable timing handles. Compare first and last syllables, plosives, pauses and incoming reaction frames. Check the native result before introducing any other lip treatment. Listen to the delivered mix at phone volume. A speech transcript or mouth movement correlation alone cannot certify synchronization.

## 7.4 · Promote one shot at a time

Before committing an episode-length render, test three short passages through the real pipeline on the same inputs as their controls. Use a shelf transfer, a line past a shoulder and an exit with the can. Preserve both successes and failures. Determine whether the new guide improves the final movie, only the rehearsal, or neither. Enable the winning combination by shot class only after a second setting confirms the gain.

For production, generate only the chosen angle per beat. Use existing cache, [review](../TakeFive/generation/visual_review.py), [allowances](../TakeFive/takefive/allowance.py) and take selection. Bound any extra test take. Distinguish experimental paired-render cost from the cost of one normal film.

## 7.5 · Put controls where a writer expects them

Extend [the local Studio](../TakeFive/STUDIO.md). Use the existing project, player, forecast, edit and launch paths.

| Moment | Proposed control | What it must communicate |
| --- | --- | --- |
| New story | An optional one-line style request and **Fast / Standard / Explore** | Show what exploration changes and its maximum extra cost. Leave completion automatic. |
| Set | Plan, landmarks and reverse views | Show the actual floor sketch, inferred dimensions, chosen assets and corrections. |
| Cast | Performance preview beside portrait and voice | Recast separately from the voice. Change wardrobe from a selected point. Show affected appearances. |
| Camera | **Compare angles** with linked scrubbing and incoming/outgoing context | Mark the existing, chosen, locked and fallback views in words. Offer **Use this angle** and **Open in Blender**. |
| Motion and edit | **Describe an edit**, proposed changes, clip handles and contact timeline | Show consequences before saving. A user may hold a beat without regenerating the whole film. |
| Review | **Why this shot?** | Give one visual reason, one tradeoff, an evidence frame, cost and any unresolved mismatch. |
| History | Revert choice or choose the earlier compatible take | Explain conflicts such as a longer recording. Never silently drop a pin. |

Support keyboard selection and playback, visible focus, named controls, large tap targets, reduced motion and narrow screens. Show statuses with text as well as color. A writer need never see JSON. Keep the advanced fields available to users who want them.

## 7.6 · Protect authorship and completed work

Use [project_edits.py](../TakeFive/generation/project_edits.py), [projects.py](../TakeFive/takefive/projects.py), [studio_data.py](../TakeFive/takefive/studio_data.py) and [reuse.py](../TakeFive/takefive/reuse.py). An audition reads and proposes. Selecting an angle saves a scoped edit. **Render changes** applies the saved choices. **Run director again** has exactly two destinations, new folder or overwrite this production. Inspect changed inputs again before publishing. Keep successful movies playable through failed work.

**Exit.** A writer directs a scene, chooses a different angle, reopens it in Blender, adjusts it, forecasts, renders changes and reopens the completed movie. The clip matches the last supported manual choice. A second unchanged render starts no model work. A protected shot retains its verified source or gives a specific incompatibility. All errors point to the first failed step and a recoverable action.
