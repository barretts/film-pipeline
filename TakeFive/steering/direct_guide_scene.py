"""Run inside Blender to save or inspect a direct guide."""
import json
from pathlib import Path
import runpy
import sys

import bpy


def main():
    paths = sys.argv[sys.argv.index("--") + 1:]
    if paths:
        source, destination = map(Path, paths)
        runpy.run_path(str(source), run_name="__main__")
        scene = bpy.context.scene
        scene.frame_set(scene.frame_start)
        bpy.ops.wm.save_as_mainfile(filepath=str(destination))
        return

    scene = bpy.context.scene
    if scene.camera is None:
        raise ValueError("The saved scene has no active camera at its first frame.")
    fps = scene.render.fps / scene.render.fps_base
    frames = scene.frame_end - scene.frame_start + 1
    data = {
        "blender_version": bpy.app.version_string,
        "scene": scene.name,
        "camera": scene.camera.name,
        "frame_start": scene.frame_start,
        "frame_end": scene.frame_end,
        "frames": frames,
        "fps": fps,
        "duration_seconds": frames / fps,
    }
    print("TAKEFIVE_GUIDE " + json.dumps(data), flush=True)


if __name__ == "__main__":
    main()
