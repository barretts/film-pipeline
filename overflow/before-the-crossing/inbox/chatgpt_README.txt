JUNGLE ALLOSAURUS CHASE | BLENDER SCENE GENERATOR

What this creates
- An 8.0 second, 24 fps, 16:9 animation (1920 x 1080).
- A teal open-top safari jeep with an animated woman driving and a male passenger pointing back.
- A large, bipedal Allosaurus with brow horns, a long tail, running legs, small arms, mottled fern-green scales, and an animated snapping jaw.
- Dense layered tropical foliage, vines, sunlit dirt track, a little camera shake, wheel rotation, and a continuous tracking camera.
- No logos, movie branding, theme-park elements, or gore.

Requirements
- Blender 4.2 or newer (Eevee Next).
- The script uses Blender's built-in Python API only. No add-ons or external assets are required.

Run it in Blender
1. Extract this folder somewhere writable.
2. Open Blender and switch to the Scripting workspace.
3. Click Open, select create_jungle_chase.py, then click Run Script.
4. The script builds the scene, saves the editable .blend, and renders the MP4.

Output
A folder named Jungle_Chase_Output is created beside the script (when run from the Scripting workspace with the script saved), or beside the current .blend / in the Desktop fallback location.
It contains:
- Jungle_Allosaurus_Chase.blend
- Jungle_Allosaurus_Chase.mp4

Render time depends on your computer. To build and save the editable scene without rendering immediately, open the script and change:
    RENDER_ANIMATION = True
into:
    RENDER_ANIMATION = False
Then run it. You can render later with Render > Render Animation.

Design / motion beats
0-2 sec: The jeep is already moving down the track. The Allosaurus comes into view behind it. The driver's red scarf streams backward.
2-4 sec: The passenger points back at the predator as the driver steers through the track. The dinosaur pounds forward.
4-6 sec: The Allosaurus repeatedly opens its jaws and gains ground. The camera stays with the jeep in one continuous 3/4 side-tracking view.
6-8 sec: The jeep swerves; the Allosaurus lunges close to the rear bumper and snaps at the end of the shot.

The scene is intentionally stylized and original. It uses the broad prehistoric-jungle chase premise, not the visual identity or branding of any specific film.
