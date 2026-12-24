# Make and edit a film in TakeFive

Double-click [Open-Studio.cmd](Open-Studio.cmd). It opens a private local page for this session. Leave the small launcher window open. Close the page and press Ctrl+C in the window when you are finished. Open the launcher again to find saved productions. To go directly to one, drop its folder or `TakeFive.json` onto Open-Studio.cmd.

## Make a film from a script

1. Choose **New film** and paste your script, including any creative direction you want DeepSeek to follow.
2. **Preview request locally** shows the request without sending it. To start production, choose a paid option and authorize one DeepSeek call. **Finished preview film** builds the editable Blender guide and renders its shots through H3. Choose **Editable Blender guide** to stop and edit the world, cameras or cuts in Blender.
3. Open the finished movie or save the guide from the run log. To render a saved or edited guide with the same script, use `Make-Episode.cmd script.txt --blend guide.blend --preview`. That skips DeepSeek and uses the saved Blender cameras and timing.

The new guide workflow uses a staged soundtrack if one is provided. A script with dialogue still needs voice and timing integration in this workflow. Existing episode projects have their saved dialogue and editing controls.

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

## Review the Blender guide

Camera placement and timing come from Blender. Check the motion and the cut in **Compare** when both the rehearsal and movie are available. Check persistent objects against the guide for position, scale and hand contact. Eyeline, framing and mouth-visibility feedback helps you choose which edits to make.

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

**Forecast** builds a voiced guide, checks dependencies and reports which full shots may need generation. An unchanged rehearsal can still need its first movie. **No verified prior take** means Studio could not confirm a matching saved clip in the current project. The renderer can still find matching footage in the shared cache. Review the estimate before expensive work. Verified cache hits can reduce the final cost. **Sample shot** renders the current shot and any missing photographs. **Render changes** publishes the stage you selected. The last completed film remains available while you work. Reopen a project after a failed run, read the log, correct the reported condition and repeat the same operation. If you hit the local inference limit, raise the total number of minutes before resuming.

## Keep a cut and create a new interpretation

**New guide from this script** starts a separate DeepSeek request. Saved projects keep their current film and editable stage. Open the new guide in Blender to carry forward the camera, environment and cast decisions you want.

Your authorization controls whether the script is sent to OpenRouter. The request and receipt are written under `work/direct-guide`. For a saved production, **Costs, director and checks** shows available receipts and measured GPU board energy. Play a finished render to check it.
