"""Render the active Blender timeline to one contiguous guide sequence."""
import json
from pathlib import Path
import sys

import bpy

FPS = 24


def projection(scene, frame):
    from bpy_extras.object_utils import world_to_camera_view
    from mathutils import Vector
    scene.frame_set(frame)
    camera = scene.camera
    def point(v):
        x, y, z = world_to_camera_view(scene, camera, v)
        return [round(x, 3), round(1-y, 3), round(z, 3)]
    marks, groups = {}, {}
    for obj in scene.objects:
        if obj.type == "EMPTY" and obj.name.startswith("M_"):
            marks[obj.name] = point(obj.matrix_world.translation)
        if obj.type == "MESH" and not obj.hide_render:
            for collection in obj.users_collection:
                if collection.name in ("ENV", "GUIDE", "FX"):
                    continue
                points = groups.setdefault(collection.name, [])
                points.extend(point(obj.matrix_world @ Vector(v)) for v in obj.bound_box)
    bounds = {}
    for name, points in groups.items():
        front = [p for p in points if p[2] > 0]
        if front:
            bounds[name] = [op(p[i] for p in front) for op in (min,max) for i in (0,1)]
    return dict(frame=frame, camera_xyz=list(camera.matrix_world.translation),
                forward=list(-camera.matrix_world.col[2].xyz), lens_mm=camera.data.lens,
                markers_xy_depth=marks, bounds_left_top_right_bottom=bounds)


def timeline(scene):
    first, stop = scene.frame_start, scene.frame_end + 1
    fps = scene.render.fps / scene.render.fps_base
    marks = {}
    for marker in scene.timeline_markers:
        if marker.camera is not None:
            marks.setdefault(marker.frame, []).append(marker)
    cuts = [first, *sorted(frame for frame in marks if first < frame < stop), stop]
    shots = []
    for index, (start, end) in enumerate(zip(cuts, cuts[1:]), 1):
        scene.frame_set(start)
        camera = scene.camera
        if camera is None:
            raise ValueError(f"No active camera on frame {start}. Set a camera in Blender.")
        begin = round((start - first) * FPS / fps)
        frames = round((end - first) * FPS / fps) - begin
        if frames < 1:
            raise ValueError(f"The camera cut on frame {start} lasts less than one frame at {FPS} fps.")
        markers = marks.get(start, [])
        label = next((marker.name for marker in markers if marker.camera == camera), camera.name)
        shots.append({
            "id": f"shot{index:03d}",
            "start_frame": begin,
            "frames": frames,
            "camera": camera.name,
            "label": label,
            "source_frame_start": start,
            "source_frame_end": end - 1,
            "first": projection(scene, start),
            "last": projection(scene, end - 1),
        })
    return {
        "fps": FPS,
        "source_fps": fps,
        "source_frame_start": first,
        "source_frame_end": stop - 1,
        "shots": shots,
    }


def setup_picture(scene, directory, preview):
    render = scene.render
    aspect = render.resolution_x * render.pixel_aspect_x / (render.resolution_y * render.pixel_aspect_y)
    longest = 640 if preview else 1024
    shortest = max(32, 32 * round(longest / max(aspect, 1 / aspect) / 32))
    width, height = (longest, shortest) if aspect >= 1 else (shortest, longest)
    # Keep the camera's aspect by fitting the render inside the aligned model dimensions.
    render.resolution_x = max(2, 2 * round(min(width, height * aspect) / 2))
    render.resolution_y = max(2, 2 * round(min(height, width / aspect) / 2))
    render.resolution_percentage = 100
    render.pixel_aspect_x = 1
    render.pixel_aspect_y = 1
    render.use_border = False
    render.use_crop_to_border = False
    render.use_file_extension = True
    render.use_sequencer = False
    render.use_compositing = False
    render.use_multiview = False
    render.film_transparent = False
    render.image_settings.file_format = "PNG"
    render.image_settings.color_mode = "RGB"
    render.engine = "BLENDER_WORKBENCH"
    render.filepath = str(directory / "frame-####")
    scene.display.shading.light = "STUDIO"
    # Material colors separate overlapping subjects in both endpoints and motion.
    scene.display.shading.color_type = "MATERIAL"
    scene.display.shading.show_cavity = True
    scene.frame_step = 1
    return width, height


def main():
    destination, quality, selected = sys.argv[sys.argv.index("--") + 1:]
    directory = Path(destination)
    scene = bpy.context.scene
    manifest = timeline(scene)
    if selected:
        manifest["shots"] = [shot for shot in manifest["shots"] if shot["id"] == selected]
        if not manifest["shots"]:
            raise ValueError(f"Unknown shot {selected} in the active Blender scene.")
    manifest["width"], manifest["height"] = setup_picture(scene, directory, quality == "preview")
    scene.frame_start = manifest["shots"][0]["source_frame_start"]
    scene.frame_end = manifest["shots"][-1]["source_frame_end"]
    scene.frame_set(scene.frame_start)
    for shot in manifest["shots"]:
        shot["source_images"] = [
            Path(scene.render.frame_path(frame=frame)).name
            for frame in range(shot["source_frame_start"], shot["source_frame_end"] + 1)
        ]
    (directory / "timeline.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    bpy.ops.render.render(animation=True)


if __name__ == "__main__":
    main()
