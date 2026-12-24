"""Compose the catalog photograph with objects appended from the saved library."""

from math import radians
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree
import bpy

from model import finish
import photos


def photograph(objects, path):
    # Verification has reloaded the file since generation, invalidating cached materials.
    finish.cache_clear()
    scene = photos.studio()
    placed = {}

    def place(key, host=None, surface="top", x=0, y=0, turn=0):
        obj = objects[key]
        scene.collection.objects.link(obj)
        rotation = Matrix.Rotation(radians(turn), 4, "Z")
        if host:
            base = objects[host]
            cx, cy, cz, w, d = base["surface_" + surface]
            offset = Vector((0.01 * x, 0.01 * y, 0))
            if surface == "dock":
                offset -= Vector(obj["anchor_dock"])
            for corner in obj.bound_box:
                p = rotation @ Vector(corner) + offset
                if abs(p.x) > w / 2 or abs(p.y) > d / 2:
                    raise ValueError(f"{key} footprint exceeds {host} {surface}")
            obj.matrix_world = base.matrix_world @ Matrix.Translation(Vector((cx, cy, cz)) + offset) @ rotation
        else:
            obj.matrix_world = rotation
        # Exclude intended face-to-face contact from interference checks.
        raised = Vector((0, 0, 0.0001))
        vertices = [obj.matrix_world @ v.co for v in obj.data.vertices]
        faces = [tuple(p.vertices) for p in obj.data.polygons]

        def mesh(dz):
            return BVHTree.FromPolygons([p + dz for p in vertices], faces)

        lifted = mesh(raised)
        for other, tree in placed.items():
            if lifted.overlap(tree):
                raise ValueError(f"{key} intersects {other}")
        if host and not mesh(-raised).overlap(placed[host]):
            raise ValueError(f"{key} floats over {host}")
        placed[key] = mesh(Vector())

    place("desk")
    place("tray", "desk", x=-42, y=-14.8)
    place("plate", "tray", "inside", -8.1, 0)
    place("cake_slice", "plate", "well", turn=-85)
    place("teacup", "tray", "inside", 13, -3)
    place("flowers", "desk", x=-52, y=17)
    place("photo_frame", "desk", x=-28.5, y=22, turn=9)
    place("radio_dock", "desk", x=-14, y=12)
    place("radio", "radio_dock", "dock")
    place("open_journal", "desk", x=-0.5, y=-13.5, turn=-6)
    place("pen", "desk", x=17.7, y=-14, turn=-11)
    place("invitation", "desk", x=0.4, y=10, turn=-13)
    place("open_ring_box", "desk", x=13.5, y=10)
    place("laptop", "desk", x=35, y=15)
    place("phone_up", "desk", x=25.7, y=-15, turn=-7)
    place("books", "desk", x=54, y=-15)
    place("camera", "books", "cover")
    print(f"Placement check passed for {len(placed)} objects including nested supports.")

    cam = scene.camera
    cam.location = (0.524, -1.636, 2.145)
    cam.rotation_euler = (Vector((0, 0.026, 0.933)) - cam.location).to_track_quat("-Z", "Y").to_euler()
    cam.data.ortho_scale = 1.78
    scene.render.resolution_x = 1480
    scene.render.resolution_y = 820
    scene.cycles.samples = 28
    scene.render.filepath = str(path)
    bpy.ops.render.render(scene=scene.name, write_still=True)
    bpy.data.scenes.remove(scene)
