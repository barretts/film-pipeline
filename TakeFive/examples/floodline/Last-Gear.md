# Last Gear direction

From the TakeFive directory in PowerShell, run the text stages on the original animation.

~~~powershell
./Make-Film.cmd examples/floodline/last-gear.txt --blend ../inbox/deepseek_jungle_chase/jungle_jeep_allosaurus_guide.blend --blender 'F:\ue\Blender 5.2\blender.exe' --preview --flux3 examples/floodline/last-gear-flux3.json --photo-library work/direct-guide/last-gear-noise010-tdpcajpc --direct-sequence --direction-only --env-file "$HOME/Desktop/second/openrouter.txt"
~~~

The sequence option authorizes up to three OpenRouter requests in a fresh production. Blender measures both ends of each cut without saving the scene. Only text goes to DeepSeek. FLUX uses the recipe's fixed six input slots. H3 uses its own per-shot picture numbering and the Blender video. The independent review receives both drafts, measurements, reference maps and script together.

The printed folder contains camera-measurements.json, draft-photos.json, draft-motion.json and continuity-review.json. The editable final directions are prompts.json and motion-prompts.json. Cached responses allow resuming without repeating successful calls. Use a fresh --out directory to deliberately start over.

For an authorized video run, start Ume at localhost port 8188 and omit --direction-only. Keep the other arguments identical to reuse the reviewed prompts. TakeFive writes film.mp4 and film-and-guide.mp4. The older --direct-photos option still requests only the FLUX pass. This example relies on the local Last Gear library and existing Blender file.
