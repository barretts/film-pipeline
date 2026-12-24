"""Render the active Blender timeline to one contiguous guide sequence."""
import json
from pathlib import Path
import sys

import bpy

FPS = 24


def landmarks(scene):
    return {obj.name: obj.matrix_world.translation.copy() for obj in scene.objects
            if obj.type == "EMPTY" and obj.name.startswith("M_")}


def camera_sides(camera, positions, nearby, delta, point):
    """Measure facing in subject space and travel with the endpoint camera held still."""
    from mathutils import Vector
    result = {}
    for marker, front in positions.items():
        if not marker.endswith("_FRONT"):
            continue
        prefix = marker[:-6]
        rear = positions.get(prefix+"_REAR")
        if rear is None:
            continue
        center = (front+rear)/2
        heading = (front-rear).normalized()
        up = (positions[prefix+"_TOP"]-center if prefix+"_TOP" in positions
              else Vector((0,0,1)))
        left = up.cross(heading).normalized()
        if not left.length:
            continue
        view = (camera.matrix_world.translation-center if camera.data.type != "ORTHO"
                else camera.matrix_world.col[2].xyz).normalized()
        along, across = view.dot(heading), view.dot(left)
        # Near axial views have no reliable second face. Keep these unqualified.
        faces = []
        if abs(along) > .08:
            faces.append("front" if along > 0 else "rear")
        if abs(across) > .08:
            faces.append("left" if across > 0 else "right")
        if not faces or point(center)[2] <= 0:
            continue
        name = prefix[2:].replace("_"," ")
        data = dict(camera_side="-".join(faces), center_xy_depth=point(center))
        if delta and marker in nearby and prefix+"_REAR" in nearby:
            other = (nearby[marker]+nearby[prefix+"_REAR"])/2
            step = (other-center)/delta
            data["world_step"] = [round(x,5) for x in step]
            data["travel_xy_depth"] = [round((b-a)/delta,5)
                                       for a,b in zip(point(center),point(other))]
        result[name] = data
    return result


def projection(scene, frame, neighbor):
    from bpy_extras.object_utils import world_to_camera_view
    from mathutils import Vector
    scene.frame_set(neighbor)
    nearby = landmarks(scene)
    scene.frame_set(frame)
    camera = scene.camera
    def point(v):
        x, y, z = world_to_camera_view(scene, camera, v)
        return [round(x, 3), round(1-y, 3), round(z, 3)]
    positions = landmarks(scene)
    marks = {name:point(pos) for name,pos in positions.items()}
    sides = camera_sides(camera, positions, nearby, neighbor-frame, point)
    groups = {}
    # Keep distinct actor meshes even when they share a collection.
    render = scene.render
    deps = bpy.context.evaluated_depsgraph_get()
    projection_matrix = camera.calc_matrix_camera(
        deps, x=render.resolution_x, y=render.resolution_y,
        scale_x=render.pixel_aspect_x, scale_y=render.pixel_aspect_y
    ) @ camera.matrix_world.normalized().inverted()
    meshes = {}
    for obj in scene.objects:
        if obj.type == "MESH" and not obj.hide_render:
            for collection in obj.users_collection:
                if collection.name in ("ENV", "GUIDE", "FX"):
                    continue
                points = groups.setdefault(collection.name, [])
                points.extend(point(obj.matrix_world @ Vector(v)) for v in obj.bound_box)
                evaluated = obj.evaluated_get(deps)
                transform = projection_matrix @ evaluated.matrix_world
                pixels = []
                for vertex in evaluated.data.vertices:
                    x,y,z,w = transform @ vertex.co.to_4d()
                    if w > 0 and -w <= z <= w and -w <= x <= w and -w <= y <= w:
                        pixels.append(((1-y/w)*500, (1+x/w)*500))
                if pixels:
                    meshes[obj.name] = [round(op(p[i] for p in pixels))
                                        for op in (min,max) for i in (0,1)]
                break
    bounds = {}
    for name, points in groups.items():
        front = [p for p in points if p[2] > 0]
        if front:
            bounds[name] = [op(p[i] for p in front) for op in (min,max) for i in (0,1)]
    return dict(frame=frame, mesh_boxes=meshes, camera_xyz=list(camera.matrix_world.translation),
                forward=list(-camera.matrix_world.col[2].xyz), lens_mm=camera.data.lens,
                subject_views=sides, markers_xy_depth=marks, bounds_left_top_right_bottom=bounds)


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
            "first": projection(scene, start, min(start+3, end-1)),
            "last": projection(scene, end - 1, max(start, end-4)),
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
    longest = 1280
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
    # Keep the authored material nodes, transparency and scene lights in guides.
    render.engine = "BLENDER_EEVEE"
    scene.eevee.taa_render_samples = 8 if preview else 32
    render.filepath = str(directory / "frame-####")
    scene.frame_step = 1
    return width, height


def main():
    destination, quality, selected = sys.argv[sys.argv.index("--") + 1:]
    directory = Path(destination)
    scene = bpy.context.scene
    manifest = timeline(scene)
    if quality == "metadata":
        (directory / "camera-measurements.json").write_text(json.dumps(manifest, indent=2), encoding="utf8")
        return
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
