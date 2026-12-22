# Scene direction pilot results

Use the [PowerShell commands](../TakeFive/README.md#direct-a-conversation) from TakeFive. Run through film by omitting `--through guides`. No API key is required to replay the checked-in choices. The application loads the [director instructions](../TakeFive/takefive/scene-direction.md) for new paid scenes. Local fallback uses deterministic coverage rules. It never sends the second script to a service.

| Film | Location in TakeFive | Frames at 24 fps | Notes |
| --- | --- | ---: | --- |
| The Guest | Watch/Director-review/The-Guest.mp4 | 481 at 576×1024 | DeepSeek Flash. June greets Eli, the camera looks over her shoulder as his hand falls, then returns to her on “my hand.” |
| Last Train | Watch/Director-review/Last-Train.mp4 | 180 at 360×640 | Local rules. Shared view, shoulder, sealed envelope, close-up, reaction. |

The project folders under output/series are `spare-key-directed/e01/19bb2df5b0e77209` and `last-train/e01/186670371596edce`. Each contains input.txt, director.json, direction.md, blocking/preview.mp4, blocking/stage.blend, blocking/timeline.json, dialogue.json, take-selection.json, film.mp4 and run.json. Keep the previous revisions. Their costs.jsonl files record generation work that a cache replay excludes.

## Evidence

- 112 tests passed. Both finished exports decoded fully. Their viewing copies match the run receipts. No selected shot was flagged for freezing, black frames or unexpected cuts. Inspect the video to assess subtle defects.
- Eli’s line starts at 9.152 seconds. The picture changes at frame 229 while the recording continues for 0.562 seconds. June’s face stays still through his words. Her reply starts after a pause. The [cut] marker is an estimated acoustic boundary, checked by listening. It is excluded from the actor’s speech and stored text.
- The spelling alias Ee-lie corrected the greeting. Seven edit clips matched the prior version byte for byte. The final Last Train replay matched its original finished film byte for byte.
- A separate script edit changed Eli’s reference to two years into three. With `--reuse-unchanged`, only shots 3–5 received new local decisions. Both unchanged scripts then replayed from 13 cached takes. Both films were byte-identical to the viewing copies.
- The blue envelope and wax seal read clearly at 2.54 seconds. A closer take corrected Tess’s profile at 5.17 seconds, though she looks closer to the lens than intended. The hotel key reaches Eli’s fingers before the cut. June’s complete release is not visible. Her reaction at 9.54 seconds includes a pronounced push-in. Generated architecture can still vary between angles.
- The mouth aperture versus voice energy check peaked within two frames on most lines. Two exceptions were Eli challenging June around 14.42 seconds and Ben’s first question around 1.33 seconds, both four frames from zero. This is a screening measure. It cannot establish exact phoneme alignment.

## Performance comparisons

All paths below are relative to output/series. The first three tests used the same frontal camera, recording and 74-frame duration. For the acting-only test the opening, ending, audio, seed and model matched. Only the motion prompt changed. The final shoulder shot also changed timing, guide and composition, so its improvements cannot be attributed to one variable.

| Eli take | Mouth opening range during speech | Zero-offset correlation | Revision |
| --- | ---: | ---: | --- |
| Frontal control | 0.342 | 0.155 | spare-key-desk/e01/fbdf23a1f5e06c38 |
| 10 lead and 8 release frames | 0.169 | 0.209 | spare-key-desk/e01/d195369bc5024f3e |
| Acting prompt only | 0.160 | 0.145 | spare-key-desk/e01/0b242751ae4a15df |
| Shoulder, directed release, word cut | 0.343 | 0.645 | spare-key-directed/e01/9aa7946c154724c1 |
| Same shoulder take, Realism Slider at 0.6 | 0.319 | 0.688 | spare-key-directed/e01/c8a43e3244e8344e |

The frontal prompt increased brow movement but still left Eli’s head nearly stationary. In the shoulder version his hand drops and his head moves with the line. The Realism Slider made a small visual difference. Both shoulder samples peaked at a one-frame lead. Keep extra timing handles and the adapter optional. The adapter comparison used the identical Eli shot from the preceding hotel export, before the unrelated greeting change. The sample ends during speech by design.

## Costs and release decision

Summed local stage receipts for the directed hotel experiments, Last Train and the two isolated control variants recorded 3,716.92 seconds and 90.99 Wh of GPU board energy. This includes the LoRA sample. It excludes the pre-existing control film, separate CPU work, idle time and whole-system overhead. The six distinct hotel text receipts through this pilot totaled USD 0.003665 including the earlier camera pass and two length-limited calls. No local electricity tariff was assumed.

Keep the feature opt-in. Two independent viewers should compare Watch/Director-review/Two-reads.mp4 without reading order.json, mark the recognition moment, choose the more convincing performance and note any clipped or late words. On a phone, watch each final film with sound and muted, checking screen direction, hand contact, facial performance and prop state. Record any issue by timestamp. This viewer review has not been supplied. The comparison uses the same shots as the final hotel exchange and excludes the greeting.
