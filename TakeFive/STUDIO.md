# Make and edit a film in TakeFive

Double-click [Open-Studio.cmd](Open-Studio.cmd). It opens a private local page for this session. Leave the small launcher window open. Close the page and press Ctrl+C in the window when you are finished. Open the launcher again to find saved productions. To go directly to one, drop its folder or `TakeFive.json` onto Open-Studio.cmd.

## First cut

1. Choose **New story**. Give the series a name and paste your writing or load a text file. Put spoken words in quotation marks. Use a name where it might be unclear who speaks. Mention the distinctive color or shape of an important object once. The director works best with one continuous physical room per scene. Start with [a sample script](examples/pump-four/01.txt).
2. If you have a rough drawing, expand **Optional floor sketch**. Pick a PNG, JPEG, WebP or a layout JSON you previously saved. A rough room width and a brief explanation of symbols help. For Pump Four the estimate is 7.6 metres across. The red arrow points toward the restroom.
3. Leave **Local**, **Film** and **360 × 640** selected for an automatic first cut. **Direct this story** starts the run. You can also stop early at **Production plan**, **Voiced rehearsal** or **Photographs**. Use **Render changes** to continue from those decisions.
4. Use the menu above the player to switch between the movie and the rehearsal. Search by character, line or action. Choose a shot and use **Play shot**, **Loop** or **Contact**. The time display uses minutes, seconds and a frame number at 24 frames per second. Review the whole movie with sound.

On the latest film, **Compare** shows Blender on the left and the film on the right. The movie controls drive both views and only the movie plays sound. Choose **Contact** to pause both at the action cue. Compare is available when the rehearsal and finished movie share the same revision and cut times. A newer rehearsal or an edit that borrows extra frames across a cut remains available separately in the player menu.

**Costs, director and checks** lists unresolved speech or camera concerns for the chosen takes first. Choose a note to jump to the shot. Timing estimates compare speech energy with mouth opening. Review the line before deciding to change it. Less certain model observations are grouped below the main checks.

## Save or share a finished cut

**Save MP4** downloads the selected video as it is. Use **Export for phone** to master the latest completed cut in this folder. Finish any saved changes first. Choose **Create phone MP4**, play the result and use **Download phone MP4**. This stays local. It reuses the picture, the edits and the timed speech. A 360 × 640 preview is scaled to 720 × 1280. This does not add detail.

The phone mix is stereo with a quiet score under the dialogue. If you supplied a music track, that track is already in the mix and the extra score stays off. Set **Music level** to zero under **Edit** and render the change to omit music. Captions are off by default. Tick **Burn captions into this copy** to make a separate captioned version.

The same operation works in PowerShell. Use the actual folder shown in Studio. Choose `--social` in place of `--score` to include captions.

~~~powershell
.\Make-Episode.cmd --project .\Projects\afterimage\e01\cut-06 --score
~~~

Use **Open folder** for the working files under `Projects/<series>/e01/cut-01`. The scripts, local models and history still depend on this TakeFive installation. Keep the referenced revisions in `output/series`.

## Draw once, dress the scene in Blender

Draw from above with a single accessible edge for each wall display or counter. Draw a closed shape for a freestanding island. Leave a gap for the door. Use a circle for a position. Label the features, leave room for people, and explain symbols in words. The director estimates real depths, straightens wobbles and keeps deliberate angles. Scale and ambiguous objects are estimates. The original drawing stays on this computer.

Choose **Set → Open the editable floor plan**. Compare with **Show sketch**. The filled route follows the character to numbered stops. The dashed path is the exit. Drag a fixture or tab to it and use the arrow keys. Shift moves farther. Press Enter to edit its label or orientation.

Use **Room width** for the real width of the full drawing in metres. The plan keeps the sketch proportions. Pick a shelf or counter to drag the two white circles along its customer edge. The **Faces** field chooses which side of that edge customers use. Set width, angle, depth or height where those dimensions apply. Doors snap to the nearest wall. Use **Add fixture** to recover a missing landmark, then set its name and type. **Remove** deletes the selected feature. **Undo** steps back through changes in the current browser tab. Save before closing.

- **Save layout** downloads reusable geometry. Attach that JSON to the next script or a fresh interpretation. If you change the furniture, the saved route is hidden until the next rehearsal.
- **Overlay PNG** exports a transparent illustration aligned with the original pixels. Keep it for discussion or as a layer in your drawing application. Use the original drawing or the saved JSON for direction.
- [Pump Four example](examples/pump-four/store.layout.json) includes an estimated room with a diagonal counter. The writer's own image is kept out of version control.

## Camera and object scale

New productions shoot from one side with a little upward or downward tilt and a level horizon. For an object, **detail** is a lower three-quarter view. **High-angle** looks diagonally down so you can see both its top and its side. If a hand obscures the action, the automatic second angle also stays off-axis. Existing saved overhead choices convert to a high angle when rebuilding the stage. A hand-edited Blender camera remains yours. In a conversation the camera is usually 24° off the line between the two people in a close shot and 30° in a medium shot. For a shoulder view the distance between the people and the lens determine how far to the side the camera goes.

Compare the staged guide and photograph under **Picture** before spending time on an uncertain shot. Use the nearby hand and other items to check the object's scale. The camera report measures projection in Blender. The generated photograph can still change the pose, size or angle.

For a pickup, handoff or set-down, check **Picture** against the guide. Look for a change in scale or a second copy of the prop. Before making motion, TakeFive compares the color of the object in both photos with the area it occupies in Blender. A **Check … in the opening photo** or **ending photo** note means the color looks too large or may appear twice. A shiny drink, a printed label or a shelf full of similar cans can fool the check.

For a single flat object resting on a surface, TakeFive can try one alternative photo if the first looks too big or doubled. It uses the alternative only if the size and position closely match Blender and the two ends of the action still look different. This size check leaves held objects, imported pictures, manually chosen photos and locked shots alone. **Forecast** can flag an older shot for comparison.

For a speaking single, check which side the actor faces. When Blender holds the same eyeline and the first photo clearly reverses it or looks directly at the lens, TakeFive tries one alternate opening. It shares this attempt with the mouth and wardrobe checks. TakeFive compares both photos and keeps the clearer face, costume, eyeline and mouth. Imported images and pinned takes stay in place. A moving head can cross the lens. TakeFive skips this test when the sampled guide crosses sides. A warning on the final take points you to **Compare**. Review the actor’s face and eye line together, since the check measures head direction from the cheeks and nose.

For a replacement PNG, choose **Forecast**. A large change across most of a locked view triggers a possible jump warning. If the other photo has yet to render, the comparison uses its previous version when available. Studio checks the finished pair again before animation. A light turning on can trigger the same warning. Your selected photos stay in place.

## Change the work you already have

Each **Save** stores that control in the current folder. Look under **Saved edits** to revert an individual choice. Changes made to `source.txt` are read when you run the director again. Editing controls use the existing performance and set.

To protect a good shot, open **Motion → Use take from a finished film**, select the version and save. The lock keeps the clip and its saved voice performance together. An updated pronunciation model can still change an unlocked line. Revert the lock under **Saved edits** before replacing a recording, changing the words, or moving the actor in that shot. Forecast again to see the effect. If you change just the sound effects, TakeFive can keep the picture and remix the sound.

Choose **Describe an edit** on a shot to ask for a change in ordinary language. Try “Make the reaction warmer and hold it half a second longer.” The local model proposes specific changes for you to review. **Save proposed edits** changes the same controls as editing them by hand. You can close the proposal without saving. A fresh interpretation of the story still takes you to the director's folder choice.

| To change | Where to go |
| --- | --- |
| A spoken line | **Voice** lets you rewrite the words, audition a voice, replace one line with a WAV or MP3 and adjust the pause. A supplied recording takes precedence. Revert it to hear synthesized speech. |
| Cast or clothes | **Cast** lets you use a library actor, upload a portrait, change clothes for the whole role or start an outfit at this shot. Recasting preserves the current voice. Save a rendered performer for another story. |
| Staging and objects | **Set** shifts furniture, changes a prop reference, scale or grip, and shows who had it before and after contact. Use **Camera** for gestures, path points and the moment of contact. |
| An angle | **Camera** changes the view, lens and movement. Or choose **Open in Blender**, find the shot marker, edit the camera and save `stage.blend` in place. Back in Studio choose **Refresh**. The saved Blender stage is used on the next render. |
| A generated face, pose or movement | **Picture** compares guide and photograph. Change an opening or ending instruction, supply a replacement PNG or try a new photo seed. **Motion** changes the performance or its seed independently. Choose a retained shot from a previous movie if it still fits. |
| Sound, framing or timing | **Voice** includes effects and the precise spoken words at which to cut. **Edit** includes picture cut position, shot length, music, mix levels and a crop tied to a verified take. |

### Let the audience see a reaction before the line ends

In conversations the director can select an L-cut. The voice continues into a shot of the listener. The incoming actor stays quiet until their reply. In **Voice**, enter the exact final words including punctuation to choose a different moment. Type `off` to stay on the speaker for the whole line. Changing the spoken boundary can change both takes.

For a smaller adjustment, use **Edit → Move the cut after this shot**. Enter a signed number of frames at 24 fps. Try `+4` to hold the current angle for one sixth of a second longer, or `-3` to show the next reaction earlier. That trims the two views against their recorded spare frames, also called handles. Sound, actions and total runtime stay on the same clock. Forecast reports an exact shortage when you need more footage. Older speech takes may have no spare frames. Use **Shot duration** when you want the performance itself to last longer.

**Forecast** builds a voiced guide, checks dependencies and reports which full shots may need generation. An unchanged rehearsal can still need its first movie. **No verified prior take** means Studio could not confirm a matching saved clip in the current project. The renderer can still find matching footage in the shared cache. Review the estimate before expensive work. Cache hits and automatic checks can change the final cost. **Sample shot** renders the current shot and any missing photographs. **Render changes** publishes the stage you selected. The last completed film remains available while you work. Reopen a project after a failed run, read the log, correct the reported condition and repeat the same operation. Repeating a fresh script with identical settings can also resume verified inputs. If you hit the local inference limit, raise the total number of minutes before resuming.

## Keep a cut, replace a cut or continue the story

**Run director again** is a new interpretation. **Make a new folder** keeps the previous cut and starts without its working edits. **Overwrite this folder** replaces that production after the new result succeeds. Check the displayed folder carefully. Keep your original recordings and drawings outside it. **Next episode** uses the selected folder's last finished movie and continuity records. Finish any changes you want carried forward first.

The local director is the default. A remote director requires a model choice, a positive USD limit, a configured OpenRouter key and explicit approval in the form. Story text, descriptions and staging data including sketch labels can leave the computer for those requests. The drawing itself, actors' pictures, voices and footage stay local. **Costs, director and checks** shows available receipts. The last film run is included in the energy total for all recorded stages of that revision. That total also covers earlier photo passes and interrupted rendering when readings are available. It measures the GPU board only. A power loss can leave work unrecorded. A completed render still needs a viewing check.
