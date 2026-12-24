# TakeFive prop library

[Browse the pictures offline](Blender/index.html) · [Open the Blender library](Blender/TakeFive.blend) · [Read the catalog data](Blender/catalog.json)

**100 original objects in eight catalogs.** The models are editable Blender meshes in real-world units. Each one carries its own materials, preview, search tags and stable ID. The Blender file has no linked libraries, external textures, executable scripts or required add-ons.

## Use the library

1. Open `Blender/index.html` in a web browser. Search by name, ID or keyword. Select an item to see its measurements, matching pieces and available placement points.
2. For regular use, in Blender go to **Edit → Preferences → File Paths → Asset Libraries**. Add the **folder** `TakeFive/assets/Blender` and give it a name such as TakeFive. Keep `TakeFive.blend` and `blender_assets.cats.txt` together.
3. Switch an editor to **Asset Browser**, select that library and choose **Append** for editable copies. Drag a model into your scene. Save the scene in your own project.

For a single piece without changing preferences, choose **File → Append → TakeFive.blend → Object** and select the model by name. When opening the library itself, browse **Current File** in the Asset Browser. The file stores the objects as reusable assets. Its scene is empty by design.

Each object is one mesh with separate parts you can select in Edit Mode. For example, hover over a book cover and press **L** to select that connected piece. Materials may be shared between objects. Make a material single-user before changing just one copy.

## What's inside

| Catalog | Count | Examples |
| --- | ---: | --- |
| Electronics | 17 | Radio and dock, telephone and base, laptop, camera, microphone, USB drive |
| Furniture | 15 | Reception counter, kitchen island, bookcase, desk, seating, bed |
| Personal effects | 14 | Luggage, glasses, wallet, cosmetics, medicine bottle, teddy bear |
| Keepsakes | 12 | Hotel key, room card, rings and cases, wristwatch, locket |
| Set dressing | 12 | Bell, framed photograph, clock, bedside lamp, serving tray, flowers |
| Kitchen and bakery | 10 | Whole and cut cake, loose slice, pastries, chopping board, coffee pot |
| Paper and desk | 10 | Sealed and opened invitation, letter, journal, folder, ticket, clipboard |
| Tableware | 10 | Mug, tea and saucer, teapot, plate, bottles and glasses |

## Place a prop

The origin is the centre of the model's bounding box in X and Y, at its lowest point in Z. The front faces local −Y and up is +Z. Drop the object with no tilt to use that resting plane. A hand prop such as the umbrella still needs support in a physical scene.

For example, place the **Writing desk** at floor level. Its top is 75 cm high. The **Room service tray** can rest at Z = 0.75 m. The tray's inside surface is another 1.749 cm up, so a cup in that tray starts at Z = 0.76749 m. Use the index's **Find pieces that fit on** menu to narrow the choices.

The fit check compares the full bounding box with an available rectangle, accounts for recorded headroom and allows a 90° turn. The two docks are reserved for their matching handsets. A wide lamp shade can exclude a lamp even if the foot alone fits. Inspect the final pose for overhang, stability and nearby objects.

### Matched states

| To change the shot | Use these models | Align these points |
| --- | --- | --- |
| Open a letter | `invitation` and `open_invitation` | `base` on the body of the envelope |
| Reveal a ring | `ring_box` and `open_ring_box` | `base` under the case. The open case includes a ring. |
| Open a notebook | `journal` and `open_journal` | `base` under the spine |
| Shut a laptop | `laptop` and `laptop_closed` | `base` beneath the keyboard |
| Turn a phone over | `phone_up` and `phone_down` | `base` at the centre of the phone |
| Serve dessert | `cake` and `cut_cake` | `base` beneath the platter. Match `cake_slice` at `slice` before moving it away. |
| Pick up or replace a handset | `radio` with `radio_dock`, or `handset` with `phone_base` | `dock` on both objects |

The anchors are reference coordinates. They do not add snapping, physical constraints, moving hinges, light sources or actor animation.

## Data and handoff

The catalog and index report **centimetres**. Blender custom properties use **local metres**. Each asset has a stable `tf_id`, independent of Blender's numbered copy names. For future placement tools, use the host's world transform to convert local coordinates to world space.

| Object property | Catalog field | Meaning |
| --- | --- | --- |
| `tf_id` | `id` | Stable model identifier |
| Mesh dimensions | `size_cm` | Width, depth and height |
| `anchor_<name>` | `anchors_cm` | X, Y, Z for a grip, dock, hinge, seat or other reference point |
| `surface_<name>` | `surfaces_cm` | Centre X, Y, Z followed by usable width and depth |
| `clearance_<name>` | `clearance_cm` | Maximum usable height where there is a limit |

## Use the library in an episode

Declare a `Prop` and write its `@id` in an action. TakeFive selects a model, places it in the named room and appends editable copies to the Blender rehearsal. The [writer's guide](../WRITING.md#give-a-prop-a-continuing-role) explains optional controls for the model, surface, size, holder and state. The [No Vacancy scripts](../examples/no-vacancy/) follow one hotel key between two rooms.

The launcher reads the local folder directly. No Blender preference changes are needed. The [desk example](source/showcase.py) also demonstrates placement outside the launcher. Keep `catalog.json`, `revisions.json` and `TakeFive.blend` together. Rebuild them together after changing a model. The library checksum guards against mismatched files, while each model has its own revision for reuse.

## Verify or rebuild

The ready-to-use folder was built with Blender 5.2.2 LTS. To check it again from the repository root in PowerShell, use the local Blender executable or substitute your installation path.

```powershell
$blender = 'F:\ue\Blender 5.2\blender.exe'
& $blender --background --factory-startup --disable-autoexec -noaudio --python-exit-code 1 --python .\TakeFive\assets\source\verify.py -- .\TakeFive\assets\Blender
```

The verifier reopens the file, checks for external dependencies and appends every marked object into a clean scene. It checks catalogs, IDs, thumbnails, materials, mesh geometry, dimensions, base origins, placement properties, support heights and both docks. Each surface is sampled at 81 points.

To check real camera framing, surface contacts, grips and hinges across the example scripts, run this separate CPU check from the repository root.

```powershell
.\TakeFive\runtime\inference-env\Scripts\python.exe -B .\TakeFive\tests\check_prop_stage.py
```

To make a separate copy from source, choose a new or empty destination. This command leaves the published folder alone.

```powershell
$copy = '.\TakeFive\work\props-' + (Get-Date -Format 'yyyyMMdd-HHmmss')
& $blender --background --factory-startup --disable-autoexec -noaudio --python-exit-code 1 --python .\TakeFive\assets\source\build.py -- $copy --cache .\TakeFive\work\prop-previews
```

The builder uses Blender's bundled Python and CPU Cycles. It renders thumbnails, embeds them, runs verification, checks a 17-object arrangement for contact and collisions, and renders the image for the offline index. The optional cache reuses unchanged thumbnails. No network access or paid inference is needed.
