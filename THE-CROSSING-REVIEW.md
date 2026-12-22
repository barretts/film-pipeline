# The Crossing | First-cut review

**7/10 for the automated workflow · 5/10 for the finished film**

The chase reads immediately. Lena and Finn hit the ford, spray hides the pursuing Allosaurus, and it bursts back into view. The strongest moment is the white water climbing past the wheels. The biggest distraction is how much the riders and Jeep change while the camera follows them. I’d keep this cut as a production reference and hold it back from publication.

## Watch the exact cut

[Screenplay](TakeFive/examples/floodline/the-crossing.txt) · [Film](TakeFive/work/direct-guide/the-crossing/film-89d805222379dd22/film.mp4) · [Film above Blender guide](TakeFive/work/direct-guide/the-crossing/film-89d805222379dd22/film-and-guide.mp4)

The media and editable scene live on the production PC. Open these paths directly if your Markdown viewer blocks local video links.

~~~text
F:\film-pipeline\TakeFive\work\direct-guide\the-crossing\film-89d805222379dd22\film.mp4
F:\film-pipeline\TakeFive\work\direct-guide\the-crossing\film-89d805222379dd22\film-and-guide.mp4
F:\film-pipeline\TakeFive\work\direct-guide\build-dnjoeak5\guide.blend
~~~

DeepSeek directed the Blender scene, stills, motion and continuity review through OpenRouter. Those four calls cost **$0.01816** combined. TakeFive ran Blender EEVEE, FLUX 3 Image Klein, MiniMax H3 video and sound, and assembly locally. The production reused Last Gear’s photographic references. No manual corrections were made to this cut.

The film runs six seconds at 24 fps, with 144 frames and AAC audio. Each shot lasts three seconds. The EEVEE guide was exported at 1280 × 704. The preview is 640 × 352 and the stacked comparison is 640 × 704. This landscape action short exercises staging and motion. It leaves vertical dialogue, lip sync and episode continuity untested.

## What shows up on screen

**0–3 seconds · Entering the ford.** Golden light, wet ruts and dense palms sell the location. H3 turns simple Blender splash shapes into a convincing burst of water. The dinosaur briefly disappears, which gives the chase a clear rhythm. As the spray clears, the occupants change posture and seem to merge with the roll cage. The framing shifts back toward the supplied closing pose in the last few frames.

**3–6 seconds · The pursuit resumes.** The bellow, open jaws and running stride give the animal energy. The camera crosses to the other side of the Jeep, reversing screen direction. Both views track from ahead, so there is little visual information to explain the change of bank. Some foreground plants look faceted, the spare tire and cabin change shape, and the animal’s build and markings vary.

**Sound.** The engine, splashes and animal calls carry the action without dialogue. The effects feel repetitive and the ambience changes abruptly at the cut. I’d address character and vehicle continuity before spending time on a separate sound pass.

## Where the problems first appear

I compared sampled frames from the film and synchronized guide, inspected the frames approaching both shot endings, checked the four FLUX stills in the run’s `looks` folder and listened to the soundtrack.

| Observation | Evidence and interpretation |
|---|---|
| Lena and Finn lose their identities and seated positions | The FLUX stills already disagree about clothing, posture and the riders’ relationship to the cabin. H3 inherits those conflicting cues. |
| Jeep and dinosaur proportions change | The endpoint images differ, and the shapes continue to shift during motion. Check both stages before blaming the video model. |
| Framing drifts, then corrects | The Blender framing is steadier. Competition between motion guidance and the ending image is plausible. The cause remains open. Drift was also reported on smaller Last Gear renders. |
| The ford is hard to place | The guide changes camera sides and the generated wet road makes the river boundary difficult to distinguish. |
| Some foliage resembles Blender geometry | The similarity is visible. The photographs and motion guide both carry spatial information, so this run cannot isolate which input caused it. |

## What I’d try next, in order

1. Compare one moving shot with and without its closing photograph. Keep the seed, opening, guide, prompt, padding and sampler fixed. Check the rider positions and final half-second against Blender. The earlier Nano Banana start-only result makes this worth trying.
2. Carry an approved first photograph into later stills alongside the cast and prop references. Check the wheel, occupants, spare tire and markings before starting H3.
3. Ask DeepSeek for a wheel-level splash insert or a passenger reaction that establishes the crossing and motivates the camera change.
4. Compare projected boxes alone with boxes plus the Blender image for FLUX. Watch for loss of orientation as well as improvements in foliage and materials.
5. If the riders still change identity, compare another local image model using the same references and camera measurements.

These are proposals for separate comparisons. The reviewed cut remains unchanged.
