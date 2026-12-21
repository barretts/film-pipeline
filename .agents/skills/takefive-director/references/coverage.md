# Cover a conversation in vertical space

## Read the action before choosing a lens

Decide what each actor wants the other to believe. Find the word or gesture that proves someone wrong. Use the picture to show the cost of hearing it. Keep the face and action legible on a narrow screen. Preserve the objective when revising a take.

Map a room in world space. Imagine a line joining the actors and choose a side for the cameras. If Cal is on screen left looking right and Tess is on the right looking left, use those opposed looks on singles until the actors establish a different relationship. A turn toward the window changes the target. A person walking behind someone can cross the line. Show the crossing in a wider view or use a neutral angle to establish the next line. Never mirror a shot to fake a matching look.

Put `Follow Blender: yes` in the header so the same projected camera guides new shots and any automated speech retry. For each beat track **start → action → end** for people, hands and props. Check the next start against that end. A walk can continue across a cut at the same stride or finish before the reverse. An actor may shift weight, turn away, change seats, retreat or follow someone. Keep that movement visible or give enough offscreen time to account for it. A new camera can change someone’s projected size and position without moving them in the room.

## Worked example

In [Last Caller](../../takefive-script/assets/last-caller/01.txt) the clerk initially expects a routine request. The visitor's denial changes the meaning of a key.

| Beat | Blender camera and actors | Evidence at the cut |
| --- | --- | --- |
| arrival | Track Cal walking in while Tess steps forward behind the desk. Show both. | Their final marks on opposite sides of the counter establish the distance. |
| message | Look past Cal's ivory shoulder toward Tess. | Brass hooks behind Tess, mouth clear, gaze just left toward Cal. |
| denial | Reverse past Tess's green shoulder toward Cal. He stops adjusting his collar. | Blue doors behind Cal, gaze just right. Cut before the weight of his last words lands. |
| doubt | Stay close on Tess as Cal finishes. | Her reaction earns the cut. Only the original voice continues. |
| slide and pickup | Two separate inserts. Track the red fob, staff cuff, receiving hand and travel direction. | The key arrives on the ledge before it leaves the surface. |
| room and answer | Medium on Cal with the key, then push toward Tess. | Maintain the same reverse walls. Spend the push on the answer. |

~~~text
[beat:denial]
Camera: shoulder over Tess, locked tripod
Cal stops straightening his collar.
Cal: I buried my sister [cut] seven years ago.

[beat:doubt]
Camera: close, locked tripod
Hold: 2.3
Tess loses her smile and looks down.
~~~

## Shot controls that the launcher understands

- `Camera: shoulder over Tess, locked tripod` names the **foreground listener**. Cal is the different, known onscreen speaker. The foreground person faces away. Preserve the shoulder's clothes, edge and scale. Keep story props out of this beat. The parser rejects a tagged prop, an unknown listener, the same person on both sides, or an empty speaking role. If the proxy hides a face the renderer may substitute an angled single. Check `camera.fallback` and the actual image.
- For a shared shot name both people in the action without an onscreen line. For a reaction name the listener alone, then use `Cal (off): ...` for a whole offscreen turn. For a visible speaker give them room to look past the lens. Reserve looking into the lens for deliberate address. A sideways look alone does not establish a partner.
- Put exactly one `[cut]` between words with spaces around it, on the final onscreen line before the next listener or insert. The outgoing speaker must leave the next picture. Do not duplicate the remaining words. Use `(bridge)` for a less specific spill across the cut. Check `cut_method`, `cut_sample` and the actual audio at the cut. `--align-words` uses installed local alignment when available. A scratch reading can estimate the boundary.
- `Camera: wide, tracking two-shot` with a scripted walk follows the walker. `Camera: medium, dolly left`, `Camera: close, slow push in` and `Camera: medium, pull back` move the camera. `locked tripod` holds that shot. Leave contradictory move instructions out. The [motion parser](../../../../TakeFive/steering/episode.py) prioritizes fixed wording, then an active walk, then a supported move. A direction such as “orbit” needs a checked editable camera if the parser cannot produce it.
- Write a physical cue just before, during or after the revealing word. Mouth apart, repeated nods and a camera push on every line do little to explain motive. A hand at a collar can drop. A hand holding a key stays occupied. A single moment of stillness can make the next movement read clearly.

## Model-directed coverage

Use the rules director for repeatable, inexpensive blocking or `--studio` for local model choices. Pin essential compositions with `Camera`. For unlocked singles with exactly two active partners, a visible line and no referenced prop, the director may propose a shoulder. For three or more eligible beats it requires at least one. An explicit shoulder is the reliable way to request a particular reverse. The [runtime instructions](../../../../TakeFive/takefive/scene-direction.md) and [choice schema](../../../../TakeFive/takefive/scene_director.py) define performance, cue and pacing options. Do not invent `Eyeline:`, `Lens:`, `Blocking:` or `Response:` screenplay fields.

## Reject an unmotivated mismatch

Compare the wide, both reverses and the next return to each person. Check the **actual wall** behind the subject, the edge occupied by the listener, and whether the projected look reaches that listener at the right height. A window visible behind both opposing faces needs a real geometric explanation. Check the same features on the generated first photo and through the moving shot. If the subject stares into empty space, trace the mismatch to the first bad stage before changing a seed.
