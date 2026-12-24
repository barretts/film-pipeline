# TakeFive | Direct production

Use PowerShell in `F:\film-pipeline\TakeFive`. The current example uses DeepSeek for direction through OpenRouter, Blender for staging, local Ume for FLUX 3 Image Klein, and local MiniMax H3 for picture and sound.

## Review before generating

Run this to print the proposed Blender direction request locally. It makes no paid request.

~~~powershell
.\Make-Film.cmd .\examples\floodline\the-crossing.txt
~~~

## Current production

The script and reference library share the same cast, Jeep, Allosaurus and jungle road. The original DeepSeek request includes the two-shot timeline and naming brief in addition to the screenplay. It is saved in `work\direct-guide\run-34y__zvt\request.json`. Use the saved Blender file for the exact camera animation.

The following production command uses paid DeepSeek text direction on a cache miss. It may generate new local media. Start Ume on port 8188 with the FLUX 3 models available. The saved movie can be watched without running this command.

~~~powershell
.\Make-Film.cmd .\examples\floodline\the-crossing.txt --blend .\work\direct-guide\build-dnjoeak5\guide.blend --blender 'F:\ue\Blender 5.2\blender.exe' --preview --flux3 .\examples\floodline\last-gear-flux3.json --photo-library .\work\direct-guide\last-gear-noise010-tdpcajpc --direct-sequence --env-file "$HOME\Desktop\second\openrouter.txt" --out .\work\direct-guide\the-crossing
~~~

New casts or settings need matching photographic references and a corresponding FLUX recipe. Keep the actor library in `output\actors`, the active photo library, and both runtime and generation folders in place. See the [review](../THE-CROSSING-REVIEW.md) for the actual cut and known issues.

Older examples and launchers retain their original names under `..\overflow\before-the-crossing\TakeFive`.
