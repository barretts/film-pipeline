# Block a continuous Blender scene

## Sets, cameras and actors

- Reuse one `Location` and one `Kit` for each real room. Give the wide a recognizable plan with a shared floor, fixed doors, windows, furniture and a visual landmark on each of two opposing walls. Describe what is behind each subject with `View Name` after the heading. View text guides the photographs. It cannot build arbitrary geometry. Inspect the actual kit before promising a particular wall.
- Establish both actors with distinct clothes. Give each person's movement its own sentence with their name. In a reception scene, `Cal walks up to the front desk. Tess takes one step forward behind the desk and smiles.` drives different paths. Name the clerk first in the cast header for the staff-side mark when beginning on a reverse. Check actual marks in the rehearsal.
- Put the camera where the conversation can be seen. Match the previous end position, movement direction, hand and eyeline in the next shot. A change of angle changes parallax and the visible wall. Screen-left is a picture direction, not a permanent world coordinate. Check [camera and coverage examples](../../takefive-director/references/coverage.md).
- A kitchen or cafe can seat two people. Write `Ada sits at the table. Ben sits opposite Ada.` Let subsequent shots inherit the seats. `Ada stands up.` frees hers. A bag left on the seat reserves it. Check [the apartment test](../../../../TakeFive/tests/apartment.txt).
- For a more complex path, split the action at a motivated cut or edit a copy of the blocking or camera. Verify the new projection. Arbitrary words do not guarantee new animation primitives.

## Choose a model and support

Inspect the [illustrated catalog](../../../../TakeFive/assets/Blender/index.html) or query [catalog.json](../../../../TakeFive/assets/Blender/catalog.json) from the repository root.

~~~powershell
$db = Get-Content -Raw .\TakeFive\assets\Blender\catalog.json | ConvertFrom-Json
$db.assets | Where-Object { $_.id -match 'key|ring|tray' } | Format-List id,name,category,*cm
~~~

Use an object's story ID through the whole series. `Asset` picks the library mesh independently. The rules matcher or optional director can select from candidates. Inspect `director.json` for decisions, warnings and the source. Resolve an unsuitable fallback shape for a hero object before judging its motion.

| Kit | Example support names |
| --- | --- |
| reception | `reception.ledge` for guests, `reception.staff` behind the ledge, `console.top` |
| kitchen, cafe | `island.top` and `dining_table.top` in a kitchen, `cafe_table.top` in a cafe |
| bedroom | `nightstand.top`, `bed.duvet` |
| office | `desk.top`, `bookcase.shelf_1` through `bookcase.shelf_5` |
| living | `coffee_table.top`, `coffee_table.shelf`, `sofa.seat_1` |
| counter, corridor, street, neutral | `island.top`, `console.top`, `bench.seat`, `desk.top` respectively |

Check [furniture](../../../../TakeFive/steering/furniture.py) and the library's local surfaces before inventing a support. Use `Place token: reception.ledge center` or `Holder token: Tess` before the affected beat. Choose one. A room name as Holder means the room owns it. A written landing spot constrains a set-down. Left, right, front, back and center belong to the furniture's coordinate system. On a reverse the same physical side may appear on the opposite edge of the image. Use `Size token: 5 x 12 x 1 cm` only when the story requires width, depth and height different from the defaults. Keep the size stable.

For stacking, declare both props, then place the base first.

~~~text
Prop service: A room service tray.
Prop tea: A turquoise mug.
Place service: desk.top left
Place tea: service.inside
~~~

Use the supporting **story ID** for stacked props. Check footprint, edge clearance, shelf height, collisions, grips and the lines of sight. Use compatible telephone or radio bases and dock anchors. Keep a slide lane open. An impossible exact placement needs a new valid surface or more room.

## Give one physical action to each beat

| Action | Expected outcome |
| --- | --- |
| `Tess slides @token across the counter toward Cal.` | The key stays on the surface. Cal still needs to pick it up. |
| `Cal picks up @token.` | The key leaves its landing spot and goes to Cal's hand. |
| `Cal hands @token to Tess.` | Start with Cal holding it. End with Tess holding it. |
| `Tess sets @token on the counter.` | Specify `Place token` before the action for an exact landing. |
| `Tess opens @promise.` | Use the same case ID and inspect the hinge. `State promise: open_ring_box` sets the state explicitly. |
| `Tess flips @mobile.` | Check the facing surface. A second flip restores the original orientation. |

Use `Camera: insert, locked tripod` at a clear oblique angle for contact. In Studio try **detail** or **high-angle** to keep both the top and side visible. The physical action drives the transfer. Speech alone cannot transfer a prop. Verify `objects[id].start` and `end` in `blocking.json`, then inspect the fingers, cuff, support, orientation and destination in the images. Physical moves can request endpoint photographs automatically. `End frame: same` is for a static, face-free insert. For a specific pose, describe the visible end in plain words. `End frame: free` omits the ending photo. It does not cancel a requested motion guide.

## Add or change library content only when asked

Use [the library guide](../../../../TakeFive/assets/README.md) and [source builder](../../../../TakeFive/assets/source/build.py). Keep stable IDs, metric dimensions, base origins, materials, surfaces, clearance, anchors and any state pairs together. Build and verify a fresh copy under `TakeFive/work` first. Use the published `verify.py` command from the library guide and the CPU `TakeFive/tests/check_prop_stage.py` for framing and grips. Check thumbnails and an actual contact shot. Keep the verified blend, catalog, revisions, catalog definitions and index together. For ordinary staging the launcher appends assets directly. No preference change or rebuild is necessary.
