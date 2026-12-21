# 3 · Create a place worth filming

[Plan](README.md) / [Camera audition](02-camera-audition.md) / [Next · Cast and acting](04-cast-and-performance.md)

**Deliverable.** A writer can supply a sentence, sketch or saved floor plan. The director builds an inhabitable, recognizable set with specific surfaces, stock, light and room to act. A change of camera reveals another side of the same place.

## 3.1 · Turn geography into a production design

1. Extract functional relationships with the director. A cashier needs a staff side, customer side, reachable purchase surface, access to the till and a view of the door. A photo shop needs a display wall, a service surface and daylight from the correct side. Do not dispatch a handcrafted shop generator when a keyword appears.
2. Preserve the existing [floor-plan interpretation](../TakeFive/takefive/floorplan.py). Label each observation as supplied, measured, inferred or selected. Convert ink to plausible depth, walkable openings and working faces. A direction arrow is an annotation. Preserve deliberate diagonals. Keep the original sketch available in the [layout view](../TakeFive/takefive/layout.html).
3. Ask for one spatial idea and one alternative in a free room. For example, a narrow path that opens at a bright counter versus a clear straight sight line broken by a low central island. Score usable routes, visibility and the story's intended feeling. With a supplied layout, explore dressing and lighting within its boundaries. Do not rotate the room to improve a reverse.
4. Retain the same room ID, origin, wall identities and landmark ownership through the scene. Use named wall relationships in model input, then resolve them to world positions. “Behind Mara at entry” labels a wall at that moment. If she crosses the room, the window stays attached to that wall.
5. Reserve actor paths, door sweep, staff working space, prop contact zones and candidate camera positions before placing decoration. Validate dimensions, shelf height, collision volumes, reachable anchor, direction of approach and support. Test access with both a shorter and a taller double.

## 3.2 · Make the existing asset library visible to the director

The inspected [catalogue](../TakeFive/assets/Blender/catalog.json) contains 100 entries, including 15 furniture items. [Catalog.candidates](../TakeFive/takefive/prop_library.py) currently excludes furniture when selecting hand props, appropriately for that use. Add a separate furnishing query. [physical_sets.py](../TakeFive/steering/physical_sets.py) already builds room features and instantiates selected props through [prop_rig.py](../TakeFive/steering/prop_rig.py). Test the join before acquiring more models.

- **Inventory.** Build a local index from the existing IDs and revisions. Add source, usage rights, scale, local axes, entry and working side, support surfaces, moving parts, open and closed bounds, materials, acceptable stretch limits and shot distance. First support a small audited set. Derive dimensions from the actual mesh after transformations.
- **Preview.** Render a front, three-quarter and top view for candidates on a neutral background with a scale reference. For manipulable props include a hand or grip diagram. Regenerate only a changed revision. Let a local vision model describe silhouette, finish, wear and likely use. A text director can choose from short descriptions and measurements. A local multimodal judge can compare the images.
- **Retrieve.** Ask the director for function, approximate size and story importance. Retrieve by physical capability and fit, then by semantic description and style. Keep explicit IDs authoritative. Return a small valid shortlist with one procedural option. Retain existing names and tags for lookup. They must not determine the story.
- **Fit.** A hotel reception desk may expose a guest ledge and lower staff surface. Select the correct surface when placing a key or keyboard. Reject a service desk too large for the floor plan. Use a modular custom counter with the appropriate dimensions when an existing item would need implausible distortion.
- **Build missing shapes.** Extend [workshop.py](../TakeFive/takefive/workshop.py) with measured assemblies using allowed parts, materials and sockets. Give the can a rolled rim, tab, distinctive band and grip. Give a scanner a trigger and forward emitter, the reader an angled screen, tap patch and status light. Start with these generic functions. A story-specific model ID must never be necessary to understand an action.
- **Verify.** Keep one object ID through unheld, grasped, carried, deposited and reclaimed states. Reserve its slot in shelf dressing so stock cannot duplicate it. Rotate the mesh and every functional anchor together. An attractive mirrored instrument with a beam leaving the handle fails.

Store additional metadata beside the existing library in a proposed `assets/Blender/design/` directory. Pin by revision and keep its update independent of successful films. Check licensing before including a third-party asset. The initial experiment can use current assets and original procedural geometry.

## 3.3 · Dress in layers

| Layer | Director's job | Solver's job | Review |
| --- | --- | --- | --- |
| Shell | Proportions, entrances, ceiling, windows, finishes | Construct full boundaries, consistent normals and openings | Four corners and an overhead plan |
| Working furniture | Select purpose, orientation and accessible edge | Resolve transform, support surfaces and clearance | Eye-height walk from entry to work area |
| Story objects | Establish one identifiable hero object and state | Anchor its geometry and motion to contact | Wide, reverse and close-up |
| Background | Pick a few identifying objects and signs of use | Instance stock with fixed seeds, preserve paths | Same landmark through overlapping views |
| Light | Decide time, motivation, contrast and the visual priority | Place practicals and sources in room coordinates | Paired reverses and a moving silhouette |

Favor particular details over generic clutter. In Pump Four, a band of cooler light can separate a silver can from dark stock. A lightly worn counter edge can lead the eye to the reader. Reserve one clear region behind each face. Keep accidental faces, duplicate hero objects and invented story text out of the dressing.

## 3.4 · Let light tell the room's story

Build a low-cost look development pass separate from flat diagnostic masks. Define a continuous world-space key, fill, practical sources, exposure, white balance and color management. Start with two looks on one room under a constant camera. In the store example let low sun enter through the door and cool the drink wall with its own strips. Assign roughness so the card and can stay distinguishable without blinding reflections. Record where the brightest patch occurs. Choose by face and prop readability at phone size.

Preserve the established light direction across reverses. A highlight can fall on the opposite screen edge when the camera turns. A light cannot jump to a new wall. Any camera-specific fill must be motivated, subtle and recorded. Test if the video model follows shaded or simplified guides more faithfully before changing guide defaults.

## 3.5 · Approve, reuse and correct

Produce a plan, four eye-height views, a short walk-through and the two most important opposing camera views. Ask a local observer where the door, working surface and major light source are. Check its descriptions against actual projected landmarks. If both directions show a window in a room with one window, inspect the real frustum, hidden-wall state, photo and video in order. A reflection may be legitimate.

Freeze the chosen set as a versioned collection with stable IDs. A hanging photograph, stock seed or shifted shelf has its own dependency. A new episode inherits the selected version. Changing weather, time or the state of a movable prop should be explicit. Bring back an earlier version without rewriting any released episode.

**Exit.** A viewer recognizes the set from two opposing angles and follows a walk without a spatial reset. No item floats, blocks the route or appears on the wrong side. Repeat in the photo shop with different proportions. Restore an edited shelf and verify the original rendering can be reused. An asset failure can substitute a dimensionally compatible stand-in with a visible warning. Missing mandatory contact blocks that beat until a feasible design exists.
