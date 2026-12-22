# Pump Four

The script in [01.txt](01.txt) works by itself. [store.layout.json](store.layout.json) is an optional set choice, traced from the writer’s shop sketch. It keeps the entrance at the top, two banks of drinks to the left, a low snack island and a diagonal checkout to the right. The clerk works behind that counter. The restroom arrow is a direction off the acting area. The drawing supplied no survey dimensions. The working estimate is 7.6 × 4.75 metres.

Start in the TakeFive folder. For the writer’s set, run

```powershell
.\Make-Episode.cmd --editable .\examples\pump-four\01.txt --series pump-four-store --preview --director-model local --floor-plan .\examples\pump-four\store.layout.json
```

To interpret a different rough drawing locally, substitute its filename after `--floor-plan`. A labelled PNG with black lines on white or transparent paper works best. JPEG and WebP are accepted. For example, to make just a rehearsal with a drawing saved in the Layouts folder, run

```powershell
.\Make-Episode.cmd --editable .\examples\pump-four\01.txt --series drawn-shop --preview --director-model local --floor-plan .\Layouts\Pump-Four\sketch.png --floor-note "The red arrow on the left shows which way to the restroom. This is a tiny convenience store." --room-width 7.6 --through guides
```

## What to draw

1. Draw from above. Leave a real gap in a wall for each entrance. Show which side leads outside.
2. Draw the edge customers use on shelves and counters. Draw an outline around an island. A diagonal can matter more than a neat right angle.
3. Give each fixture a short nearby name. Use a dot and a name to mark a staff position. Keep walking space blank. Explain arrows or unusual symbols in the optional note.
4. Give the overall width in metres when you know it. The sketch’s aspect ratio determines the depth. Wobbles get straightened and fixtures get real depth. The reader estimates intent and can misread a label or reverse a side.

Open `layout.html` in the printed production folder. **Show sketch** overlays the source when available. The paths are computed from the staged performance. The clerk’s dot is the position suggested by the drawing. The actual work mark depends on arm reach.

Drag an item or select it to change its label, facing or angle. **Save layout** downloads a JSON file. Keep this with the script and use it with `--floor-plan` for new direction. A changed plan needs a fresh rehearsal to recalculate paths. Reopening an existing production and rendering its saved edits continues the existing direction.

Use `--through plan` for an early layout check, `--through guides` for a voiced rehearsal, or omit the stop to attempt the movie. The first two stop before photographic or video generation. A picture requires the local vision installation. With no vision model, use a saved layout or omit the floor plan. The image stays local. A selected cloud text director can receive transcribed labels and measurements.

## Layout file

Open the [example overlay](../../Layouts/Pump-Four/layout.html) on the original workstation. **Show sketch** reveals the drawing under the fixtures. The **Room width** control changes the scale. Select a feature and drag its two round handles to adjust its footprint. **Add fixture** can fill in an unlabelled shelf. Choose **Save layout** to download the JSON and attach it to another script. Changing the browser view leaves current movies and their stages alone.

`features` is an ordered list. Each item has a label, type, line and side. Coordinates run from 0 to 1000 across each axis, with the origin at the upper left and Y increasing downward. A line contains x1, y1, x2 and y2. For a display or counter, draw its public edge and set the visitor’s side to up, down, left or right. For an island or seat, give opposite corners. For an entrance, span the opening. For a mark or sign, repeat the point. A display or island can carry a height in metres as `height_m`. Keep the original text separate from the drawing so the director can stage the same story elsewhere.
