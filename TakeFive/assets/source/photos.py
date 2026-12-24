"""An isolated Cycles studio for embedded Asset Browser previews."""

from math import radians, sin, cos
from mathutils import Vector
import bpy

from model import Model


def studio():
    scene = bpy.data.scenes.new("Thumbnail studio")
    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.samples = 16
    scene.cycles.use_denoising = True
    scene.cycles.max_bounces = 7
    scene.cycles.transmission_bounces = 6
    scene.cycles.transparent_max_bounces = 6
    scene.render.resolution_x = scene.render.resolution_y = 360
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "JPEG"
    scene.render.image_settings.quality = 93
    scene.world = bpy.data.worlds.new("Softbox studio")
    scene.world.color = (0.47, 0.51, 0.56)
    scene.view_settings.look = "AgX - Medium High Contrast"

    def link(data):
        o = bpy.data.objects.new(data.name, data)
        scene.collection.objects.link(o)
        return o

    scene.camera = link(bpy.data.cameras.new("Product view"))
    scene.camera.data.type = "ORTHO"
    scene.camera.data.clip_start = 0.0001
    for name, loc, watts, width, color in [
        ("Soft key", (-1.6, -1.8, 2.9), 101, 2.25, (1.0, 0.90, 0.80)),
        ("Bounce", (1.85, -0.8, 1.7), 52, 1.8, (0.8, 0.9, 1.0)),
        ("Edge", (0.45, 1.85, 2.15), 95, 1.35, (1.0, 0.96, 0.91)),
    ]:
        lamp = link(bpy.data.lights.new(name, "AREA"))
        lamp.location = loc
        lamp.data.energy, lamp.data.size, lamp.data.color = watts, width, color
        lamp.rotation_euler = (-Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    ground = Model()
    ground.box("slate", (0, 0, 0), (2500, 2500, 2))
    plane = ground.finish("Sweep")
    plane.location.z = -0.02001
    scene.collection.objects.link(plane)
    return scene


def photograph(scene, obj, item, path):
    scene.collection.objects.link(obj)
    # Normalize the *studio* presentation, retaining the exact scale in the library.
    obj.scale = (1 / max(obj.dimensions),) * 3
    scene.view_layers[0].update()
    cam = scene.camera
    a, b = radians(item.turn), radians(item.elevation)
    view = Vector((sin(a) * cos(b), -cos(a) * cos(b), sin(b)))
    rot = view.to_track_quat("Z", "Y")
    cam.rotation_euler = rot.to_euler()
    points = [rot.inverted() @ (obj.matrix_world @ v.co) for v in obj.data.vertices]
    low = Vector(tuple(min(v[i] for v in points) for i in range(3)))
    high = Vector(tuple(max(v[i] for v in points) for i in range(3)))
    cam.location = rot @ ((high + low) / 2) + view * 5
    cam.data.ortho_scale = max(high.x - low.x, high.y - low.y) * 1.24
    scene.render.filepath = str(path)
    bpy.ops.render.render(scene=scene.name, write_still=True)
    scene.collection.objects.unlink(obj)
    obj.scale = (1, 1, 1)
