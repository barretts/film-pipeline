"""
8-Second Jungle Jeep vs. Allosaurus Chase — Blender Previs Guide (bpy)
=====================================================================
Compatible with Blender 3.6+ and 4.x.

Creates a complete 192-frame (8.0 s @ 24 fps) daytime animation designed
as a clean motion, blocking, and camera guide for AI video generators
(Veo, Runway, Kling, Wan, ControlNet, etc.).

Creative direction (distinct from Jurassic Park):
  - Vintage open-top desert-terracotta & sage-teal safari utility jeep
    with brass rollbar, wooden cargo slats, cream folded canvas top.
  - Woman driving (emerald vest, waving ponytail/scarf, leaning into turns).
  - Man in passenger seat (mustard shirt, bracing on rollbar, twisting back
    while raising a bright amber/coral signal flare toward the dinosaur).
  - Slender, agile Allosaurus (narrow skull, twin brow crests, grasping
    three-fingered forelimbs, long counterbalancing tail, full bipedal
    stride cycle, snapping jaw lunge at 5.2–6.6 s).
  - Lush daytime jungle corridor with dappled tropical sunbeams and dust.

How to run:
  Option A (GUI): Open Blender -> Scripting tab -> Open this file -> Run Script.
  Option B (CLI): blender --background --python jungle_chase_guide.py -- --render
                  (omit "-- --render" to only save jungle_chase_guide.blend)
"""

import math
import os
import random
import sys

import bpy
from mathutils import Euler, Matrix, Vector

# ---------------------------------------------------------------------------
# Configuration
# ---------------------------------------------------------------------------
FPS = 24
DURATION_SEC = 8
FRAME_START = 1
FRAME_END = FPS * DURATION_SEC  # 192 frames
RES_X = 1280
RES_Y = 720
SEED = 42

DO_RENDER = "--render" in sys.argv
OUT_DIR = os.path.dirname(os.path.abspath(__file__)) if "__file__" in globals() else os.getcwd()
BLEND_OUT = os.path.join(OUT_DIR, "jungle_chase_guide.blend")
MP4_OUT = os.path.join(OUT_DIR, "jungle_chase_blender.mp4")


# ---------------------------------------------------------------------------
# Shared Track & Motion Math
# ---------------------------------------------------------------------------
def track_x(s: float) -> float:
    return 3.2 * math.sin(s * 0.065) + 1.1 * math.sin(s * 0.14)


def track_z(s: float) -> float:
    return 0.28 * math.sin(s * 0.09) + 0.14 * math.cos(s * 0.18)


def track_pos(s: float, lateral: float = 0.0) -> Vector:
    dx = 3.2 * 0.065 * math.cos(s * 0.065) + 1.1 * 0.14 * math.cos(s * 0.14)
    tan = Vector((dx, 1.0, 0.0)).normalized()
    right = Vector((tan.y, -tan.x, 0.0))
    return Vector((track_x(s), s, track_z(s))) + right * lateral


def track_heading(s: float) -> float:
    dx = 3.2 * 0.065 * math.cos(s * 0.065) + 1.1 * 0.14 * math.cos(s * 0.14)
    dz = 0.28 * 0.09 * math.cos(s * 0.09) - 0.14 * 0.18 * math.sin(s * 0.18)
    # Yaw around Z where local +Y points down the track
    return -math.atan2(dx, 1.0), math.atan2(dz, math.hypot(dx, 1.0))


def smoothstep(edge0: float, edge1: float, x: float) -> float:
    t = max(0.0, min(1.0, (x - edge0) / (edge1 - edge0)))
    return t * t * (3.0 - 2.0 * t)


def jeep_s(t: float) -> float:
    """Jeep distance along trail (meters) for time t in [0, 8]."""
    base = 11.4 * t
    # Slight acceleration surge after the dino lunge (5.8-8.0s)
    surge = 3.2 * smoothstep(5.4, 8.0, t) ** 1.4
    return base + surge


def dino_gap(t: float) -> float:
    """Distance (meters) of Allosaurus behind the jeep."""
    # Starts 11.5 m back, surges to 4.6 m at lunge (5.8 s), drops slightly back to 7.4 m
    close_in = 6.9 * smoothstep(0.4, 5.7, t)
    pull_away = 2.8 * smoothstep(6.2, 8.0, t)
    return 11.5 - close_in + pull_away


def dino_lunge(t: float) -> float:
    """0..1 lunge intensity peaking around t=5.95s."""
    return math.exp(-((t - 5.95) / 0.52) ** 2)


# ---------------------------------------------------------------------------
# Scene & Material Helpers
# ---------------------------------------------------------------------------
def clear_scene() -> None:
    bpy.ops.wm.read_factory_settings(use_empty=True)


def make_mat(name: str, color, roughness: float = 0.6, metallic: float = 0.0, emission: float = 0.0):
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = (*color, 1.0)
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Metallic"].default_value = metallic
    if emission > 0.0 and "Emission Color" in bsdf.inputs:
        bsdf.inputs["Emission Color"].default_value = (*color, 1.0)
        bsdf.inputs["Emission Strength"].default_value = emission
    return mat


def link_obj(obj, parent=None, collection=None):
    col = collection or bpy.context.scene.collection
    if obj.name not in col.objects:
        col.objects.link(obj)
    if parent is not None:
        obj.parent = parent
    return obj


def make_box(name, size, loc, mat, parent=None, rot=(0, 0, 0), bevel=0.0):
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=loc, rotation=rot)
    obj = bpy.context.active_object
    obj.name = name
    obj.scale = size
    obj.data.materials.append(mat)
    if bevel > 0.0:
        mod = obj.modifiers.new("Bevel", "BEVEL")
        mod.width = bevel
        mod.segments = 2
    if parent is not None:
        obj.parent = parent
    return obj


def make_cyl(name, radius, depth, loc, mat, parent=None, rot=(0, 0, 0), verts=16):
    bpy.ops.mesh.primitive_cylinder_add(vertices=verts, radius=radius, depth=depth, location=loc, rotation=rot)
    obj = bpy.context.active_object
    obj.name = name
    obj.data.materials.append(mat)
    if parent is not None:
        obj.parent = parent
    return obj


def make_sphere(name, radius, loc, mat, parent=None, scale=(1, 1, 1), segs=16):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=segs, ring_count=10, radius=radius, location=loc)
    obj = bpy.context.active_object
    obj.name = name
    obj.scale = scale
    obj.data.materials.append(mat)
    if parent is not None:
        obj.parent = parent
    return obj


def make_cone(name, r1, r2, depth, loc, mat, parent=None, rot=(0, 0, 0), verts=10):
    bpy.ops.mesh.primitive_cone_add(vertices=verts, radius1=r1, radius2=r2, depth=depth, location=loc, rotation=rot)
    obj = bpy.context.active_object
    obj.name = name
    obj.data.materials.append(mat)
    if parent is not None:
        obj.parent = parent
    return obj


# ---------------------------------------------------------------------------
# Environment Builder
# ---------------------------------------------------------------------------
def build_jungle(mats):
    rng = random.Random(SEED)

    # Winding dirt track mesh + lush grass banks
    s_vals = [i * 1.5 for i in range(-18, 92)]
    verts = []
    faces = []
    cols = [-16.0, -5.0, -2.55, -1.65, 1.65, 2.55, 5.0, 16.0]
    row_w = len(cols)
    for s in s_vals:
        for lat in cols:
            p = track_pos(s, lat)
            # Crown in center of dirt track, slight embankment on edges
            if abs(lat) <= 1.7:
                p.z += 0.04 * (1.0 - (abs(lat) / 1.7) ** 2)
            elif abs(lat) <= 2.6:
                p.z -= 0.06
            else:
                p.z += 0.35 + 0.09 * (abs(lat) - 2.6) + rng.uniform(-0.14, 0.14)
            verts.append(p)
    for r in range(len(s_vals) - 1):
        for c in range(row_w - 1):
            a = r * row_w + c
            b = a + 1
            d = a + row_w
            e = d + 1
            faces.append((a, b, e, d))

    mesh = bpy.data.meshes.new("JungleGroundMesh")
    mesh.from_pydata(verts, [], faces)
    mesh.update()
    ground = bpy.data.objects.new("JungleGround", mesh)
    ground.data.materials.append(mats["jungle_floor"])
    ground.data.materials.append(mats["dirt_track"])
    for poly in ground.data.polygons:
        c = poly.index % (row_w - 1)
        poly.material_index = 1 if c in (2, 3, 4) else 0
    bpy.context.scene.collection.objects.link(ground)

    # Dense lush trees, palms, ferns & mossy boulders flanking the corridor
    for s in range(-18, 128, 3):
        for side in (-1, 1):
            lat = side * rng.uniform(3.4, 11.5)
            p = track_pos(s + rng.uniform(-1.0, 1.0), lat)
            h = rng.uniform(6.5, 13.5)
            lean = side * rng.uniform(-0.18, -0.05)
            # Trunk
            trunk_mat = mats["bark_dark"] if rng.random() < 0.55 else mats["bark_moss"]
            make_cyl(
                f"Trunk_{s}_{side}",
                radius=rng.uniform(0.22, 0.44),
                depth=h,
                loc=(p.x, p.y, p.z + h * 0.48),
                mat=trunk_mat,
                rot=(rng.uniform(-0.08, 0.08), lean, rng.uniform(0, 6.28)),
                verts=8,
            )
            # Layered canopy clusters
            canopy_mat = rng.choice([mats["foliage_deep"], mats["foliage_mid"], mats["foliage_bright"]])
            cx = p.x + math.sin(lean) * h * 0.5
            cy = p.y
            cz = p.z + h * 0.88
            make_sphere(
                f"Canopy_{s}_{side}",
                radius=rng.uniform(2.0, 3.6),
                loc=(cx, cy, cz),
                mat=canopy_mat,
                scale=(1.2, 1.2, 0.62),
                segs=10,
            )
            # Palm / tropical fern fronds overhanging trail
            if abs(lat) < 6.5 and rng.random() < 0.72:
                frond_count = 5
                for fi in range(frond_count):
                    ang = fi * (2.0 * math.pi / frond_count) + rng.uniform(-0.2, 0.2)
                    flen = rng.uniform(1.8, 3.0)
                    fx = p.x + math.cos(ang) * flen * 0.48
                    fy = p.y + math.sin(ang) * flen * 0.48
                    fz = p.z + rng.uniform(0.45, 1.25)
                    make_box(
                        f"Fern_{s}_{side}_{fi}",
                        size=(flen, 0.36, 0.06),
                        loc=(fx, fy, fz),
                        mat=mats["foliage_bright"] if fi % 2 == 0 else mats["foliage_mid"],
                        rot=(rng.uniform(-0.18, 0.18), rng.uniform(-0.35, -0.15), ang),
                    )
            # Mossy boulders occasionally near edge
            if abs(lat) < 5.2 and rng.random() < 0.28:
                make_sphere(
                    f"Rock_{s}_{side}",
                    radius=rng.uniform(0.45, 0.95),
                    loc=(p.x - side * 0.6, p.y, p.z + 0.22),
                    mat=mats["rock"],
                    scale=(1.3, 0.9, 0.65),
                    segs=8,
                )


# ---------------------------------------------------------------------------
# Open-Top Vintage Safari Jeep + Girl Driver & Guy Passenger
# ---------------------------------------------------------------------------
def build_jeep(mats):
    root = bpy.data.objects.new("Jeep_Root", None)
    bpy.context.scene.collection.objects.link(root)

    body = bpy.data.objects.new("Jeep_Body", None)
    link_obj(body, parent=root)

    # Chassis & lower frame
    make_box("Jeep_Chassis", (1.62, 3.85, 0.26), (0, 0, 0.52), mats["dark_metal"], body)
    # Vintage terracotta lower tub
    make_box("Jeep_Hood", (1.56, 1.38, 0.56), (0, 1.18, 0.90), mats["jeep_terracotta"], body, bevel=0.05)
    # Cream racing/safari stripe along hood
    make_box("Jeep_HoodStripe", (0.42, 1.34, 0.04), (0, 1.18, 1.19), mats["jeep_cream"], body)
    # Side panels (open top)
    make_box("Jeep_SideL", (0.14, 2.30, 0.54), (-0.78, -0.58, 0.92), mats["jeep_terracotta"], body, bevel=0.03)
    make_box("Jeep_SideR", (0.14, 2.30, 0.54), (0.78, -0.58, 0.92), mats["jeep_terracotta"], body, bevel=0.03)
    make_box("Jeep_Floor", (1.48, 2.28, 0.14), (0, -0.58, 0.66), mats["dark_metal"], body)
    make_box("Jeep_Tailgate", (1.56, 0.14, 0.52), (0, -1.72, 0.92), mats["jeep_teal"], body, bevel=0.03)
    # Wooden safari rack slats
    make_box("Jeep_WoodL", (0.10, 1.15, 0.10), (-0.78, -1.16, 1.24), mats["wood"], body)
    make_box("Jeep_WoodR", (0.10, 1.15, 0.10), (0.78, -1.16, 1.24), mats["wood"], body)
    # Front grille + bumper + round headlights
    make_box("Jeep_Grille", (1.44, 0.10, 0.48), (0, 1.88, 0.88), mats["jeep_cream"], body)
    make_box("Jeep_Bumper", (1.84, 0.22, 0.18), (0, 1.98, 0.56), mats["dark_metal"], body)
    for sx in (-0.54, 0.54):
        make_cyl(f"Headlight_{sx}", 0.12, 0.10, (sx, 1.91, 0.94), mats["headlight"], body, rot=(math.pi / 2, 0, 0))
    # Rear taillights
    for sx in (-0.64, 0.64):
        make_box(f"Taillight_{sx}", (0.18, 0.08, 0.10), (sx, -1.80, 0.96), mats["flare_red"], body)
    # Spare tire on tailgate
    make_cyl("Spare_Tire", 0.40, 0.24, (0, -1.90, 0.98), mats["tire"], body, rot=(math.pi / 2, 0, 0), verts=18)
    make_cyl("Spare_Rim", 0.22, 0.26, (0, -1.90, 0.98), mats["jeep_cream"], body, rot=(math.pi / 2, 0, 0), verts=12)
    # Folded cream canvas soft-top behind seats
    make_cyl("Canvas_Roll", 0.19, 1.54, (0, -1.58, 1.26), mats["jeep_cream"], body, rot=(0, math.pi / 2, 0), verts=12)
    # Windshield frame (tilted open safari glass)
    make_box("Windshield_L", (0.07, 0.07, 0.68), (-0.74, 0.46, 1.48), mats["brass"], body, rot=(-0.22, 0, 0))
    make_box("Windshield_R", (0.07, 0.07, 0.68), (0.74, 0.46, 1.48), mats["brass"], body, rot=(-0.22, 0, 0))
    make_box("Windshield_Top", (1.56, 0.07, 0.07), (0, 0.38, 1.80), mats["brass"], body)
    # Brass open rollbar
    make_cyl("Rollbar_L", 0.045, 1.05, (-0.72, -0.45, 1.58), mats["brass"], body)
    make_cyl("Rollbar_R", 0.045, 1.05, (0.72, -0.45, 1.58), mats["brass"], body)
    make_cyl("Rollbar_Top", 0.045, 1.48, (0, -0.45, 2.08), mats["brass"], body, rot=(0, math.pi / 2, 0))
    make_cyl("Rollbar_BraceL", 0.038, 1.08, (-0.72, -0.95, 1.62), mats["brass"], body, rot=(0.68, 0, 0))
    make_cyl("Rollbar_BraceR", 0.038, 1.08, (0.72, -0.95, 1.62), mats["brass"], body, rot=(0.68, 0, 0))
    # Dashboard & steering wheel
    make_box("Dash", (1.46, 0.28, 0.24), (0, 0.42, 1.12), mats["dark_metal"], body)
    make_cyl("Steering_Wheel", 0.19, 0.04, (-0.38, 0.20, 1.24), mats["dark_metal"], body, rot=(0.95, 0, 0))
    # Seats
    for sx, sname in ((-0.38, "DriverSeat"), (0.38, "PassSeat")):
        make_box(f"{sname}_Base", (0.50, 0.48, 0.14), (sx, -0.25, 0.86), mats["leather"], body)
        make_box(f"{sname}_Back", (0.48, 0.12, 0.62), (sx, -0.48, 1.18), mats["leather"], body, rot=(-0.15, 0, 0))

    # Four spinning wheels
    wheels = []
    wheel_coords = [(-0.88, 1.22, 0.46), (0.88, 1.22, 0.46), (-0.88, -1.16, 0.46), (0.88, -1.16, 0.46)]
    for i, wc in enumerate(wheel_coords):
        wp = bpy.data.objects.new(f"Wheel_{i}", None)
        wp.location = wc
        link_obj(wp, parent=root)
        make_cyl(f"Tire_{i}", 0.46, 0.30, (0, 0, 0), mats["tire"], wp, rot=(0, math.pi / 2, 0), verts=18)
        make_cyl(f"Rim_{i}", 0.24, 0.32, (0, 0, 0), mats["jeep_cream"], wp, rot=(0, math.pi / 2, 0), verts=10)
        make_box(f"Spoke_{i}", (0.34, 0.42, 0.07), (0, 0, 0), mats["jeep_terracotta"], wp)
        wheels.append(wp)

    # --- Girl Driver (emerald vest, waving ponytail & terracotta scarf) ---
    girl = bpy.data.objects.new("Girl_Driver", None)
    girl.location = (-0.38, -0.22, 0.94)
    link_obj(girl, parent=body)
    make_box("Girl_Torso", (0.30, 0.22, 0.50), (0, 0.02, 0.34), mats["girl_vest"], girl, rot=(0.12, 0, 0), bevel=0.04)
    make_sphere("Girl_Head", 0.14, (0, 0.05, 0.72), mats["skin_warm"], girl)
    make_sphere("Girl_Hair", 0.15, (0, 0.02, 0.75), mats["hair_dark"], girl, scale=(1.0, 1.08, 0.92))
    ponytail = make_box("Girl_Ponytail", (0.09, 0.34, 0.09), (0, -0.20, 0.72), mats["hair_dark"], girl, rot=(-0.2, 0, 0))
    scarf = make_box("Girl_Scarf", (0.12, 0.46, 0.04), (-0.06, -0.22, 0.56), mats["scarf_coral"], girl, rot=(-0.1, 0, 0.2))
    # Arms reaching to steering wheel
    make_cyl("Girl_ArmL", 0.05, 0.46, (-0.16, 0.22, 0.44), mats["skin_warm"], girl, rot=(1.28, 0, -0.20))
    make_cyl("Girl_ArmR", 0.05, 0.46, (0.16, 0.22, 0.44), mats["skin_warm"], girl, rot=(1.28, 0, 0.20))

    # --- Guy Passenger (mustard shirt, twisting back holding flare) ---
    guy = bpy.data.objects.new("Guy_Passenger", None)
    guy.location = (0.38, -0.22, 0.94)
    link_obj(guy, parent=body)
    make_box("Guy_Torso", (0.36, 0.24, 0.54), (0, 0, 0.36), mats["guy_shirt"], guy, rot=(-0.08, 0, -0.62), bevel=0.04)
    make_sphere("Guy_Head", 0.15, (0.02, -0.02, 0.76), mats["skin_tan"], guy)
    make_sphere("Guy_Cap", 0.16, (0.02, -0.01, 0.80), mats["jeep_teal"], guy, scale=(1.02, 1.15, 0.65))
    # Left arm bracing rollbar
    make_cyl("Guy_ArmL", 0.055, 0.52, (0.28, -0.14, 0.64), mats["skin_tan"], guy, rot=(0.45, -0.55, 0))
    # Right arm raised holding bright signal flare toward the Allosaurus
    guy_flare_arm = bpy.data.objects.new("Guy_FlareArm", None)
    guy_flare_arm.location = (-0.12, -0.10, 0.52)
    link_obj(guy_flare_arm, parent=guy)
    make_cyl("Guy_ArmR", 0.055, 0.54, (0, -0.20, 0.18), mats["skin_tan"], guy_flare_arm, rot=(0.92, 0, 0.2))
    make_cyl("Signal_Flare", 0.035, 0.26, (-0.06, -0.44, 0.34), mats["flare_red"], guy_flare_arm, rot=(0.2, 0, 0))
    make_sphere("Flare_Glow", 0.09, (-0.06, -0.47, 0.48), mats["flare_glow"], guy_flare_arm)

    return {
        "root": root,
        "body": body,
        "wheels": wheels,
        "ponytail": ponytail,
        "scarf": scarf,
        "guy_torso": guy,
        "flare_arm": guy_flare_arm,
    }


# ---------------------------------------------------------------------------
# Articulated Allosaurus
# ---------------------------------------------------------------------------
def build_allosaurus(mats):
    root = bpy.data.objects.new("Allo_Root", None)
    bpy.context.scene.collection.objects.link(root)

    hip = bpy.data.objects.new("Allo_Hip", None)
    hip.location = (0, 0, 2.35)
    link_obj(hip, parent=root)

    # Lean muscular torso angled forward for chase sprint
    make_sphere("Allo_Pelvis", 0.62, (0, 0, 0.08), mats["allo_body"], hip, scale=(0.95, 1.38, 0.92))
    chest = bpy.data.objects.new("Allo_Chest", None)
    chest.location = (0, 0.98, 0.34)
    link_obj(chest, parent=hip)
    make_sphere("Allo_Torso", 0.58, (0, 0.22, 0.05), mats["allo_body"], chest, scale=(0.88, 1.65, 0.92))
    make_box("Allo_Belly", (0.58, 1.42, 0.32), (0, 0.16, -0.34), mats["allo_belly"], chest, bevel=0.08)

    # Dorsal stripe / subtle ridge plates
    for i in range(6):
        make_cone(
            f"Allo_Ridge_{i}",
            0.09,
            0.01,
            0.28,
            (0, -0.35 + i * 0.28, 0.56),
            mats["allo_crest"],
            chest,
        )

    # Curved S-neck & iconic Allosaurus skull with twin brow crests
    neck = bpy.data.objects.new("Allo_Neck", None)
    neck.location = (0, 0.96, 0.26)
    link_obj(neck, parent=chest)
    make_cyl("Allo_NeckMesh", 0.34, 1.15, (0, 0.48, 0.32), mats["allo_body"], neck, rot=(0.98, 0, 0), verts=10)

    head = bpy.data.objects.new("Allo_Head", None)
    head.location = (0, 0.92, 0.62)
    link_obj(head, parent=neck)
    # Narrow theropod upper skull
    make_box("Allo_Skull", (0.44, 0.96, 0.34), (0, 0.38, 0.12), mats["allo_body"], head, bevel=0.06)
    # Iconic twin brow crests (signature Allosaurus silhouette!)
    for sx in (-0.16, 0.16):
        make_cone(f"Allo_Crest_{sx}", 0.08, 0.015, 0.26, (sx, 0.18, 0.34), mats["allo_crest"], head, rot=(-0.35, 0, 0))
        make_sphere(f"Allo_Eye_{sx}", 0.055, (sx * 1.38, 0.16, 0.16), mats["allo_eye"], head)
    # Upper teeth row
    for ti in range(4):
        for sx in (-0.16, 0.16):
            make_cone(f"UTooth_{sx}_{ti}", 0.032, 0.005, 0.14, (sx, 0.22 + ti * 0.18, -0.06), mats["teeth"], head, rot=(math.pi, 0, 0), verts=6)

    # Articulated lower jaw
    jaw = bpy.data.objects.new("Allo_Jaw", None)
    jaw.location = (0, 0.04, -0.06)
    link_obj(jaw, parent=head)
    make_box("Allo_JawMesh", (0.36, 0.84, 0.16), (0, 0.38, -0.06), mats["allo_belly"], jaw, bevel=0.04)
    for ti in range(3):
        for sx in (-0.13, 0.13):
            make_cone(f"LTooth_{sx}_{ti}", 0.025, 0.005, 0.10, (sx, 0.26 + ti * 0.19, 0.05), mats["teeth"], jaw, verts=6)

    # Larger three-fingered grasping forelimbs (distinct from tiny T-Rex arms)
    arms = []
    for side in (-1, 1):
        arm = bpy.data.objects.new(f"Allo_Arm_{side}", None)
        arm.location = (side * 0.44, 0.62, -0.18)
        link_obj(arm, parent=chest)
        make_cyl(f"Allo_UpperArm_{side}", 0.10, 0.56, (0, 0.10, -0.24), mats["allo_body"], arm, rot=(0.45, 0, 0), verts=8)
        make_cyl(f"Allo_Forearm_{side}", 0.08, 0.48, (0, 0.32, -0.44), mats["allo_body"], arm, rot=(1.05, 0, 0), verts=8)
        for fi in (-1, 0, 1):
            make_cone(f"Allo_Claw_{side}_{fi}", 0.03, 0.005, 0.18, (fi * 0.05, 0.56, -0.52), mats["teeth"], arm, rot=(1.5, 0, 0), verts=6)
        arms.append(arm)

    # Articulated multi-segment counterbalancing tail
    tail_segs = []
    parent_tail = hip
    for i in range(4):
        seg = bpy.data.objects.new(f"Allo_Tail_{i}", None)
        seg.location = (0, -0.68 if i == 0 else -0.95, 0.04)
        link_obj(seg, parent=parent_tail)
        r = max(0.14, 0.48 - i * 0.10)
        make_cyl(f"Allo_TailMesh_{i}", r, 1.05, (0, -0.48, 0), mats["allo_body"], seg, rot=(math.pi / 2, 0, 0), verts=10)
        tail_segs.append(seg)
        parent_tail = seg

    # Powerful bipedal legs (thigh + shin + three-toed foot)
    legs = []
    for side in (-1, 1):
        thigh = bpy.data.objects.new(f"Allo_Thigh_{side}", None)
        thigh.location = (side * 0.54, -0.04, 0.0)
        link_obj(thigh, parent=hip)
        make_cyl(f"Allo_ThighMesh_{side}", 0.28, 1.18, (0, 0, -0.52), mats["allo_body"], thigh, rot=(0.12, 0, 0), verts=10)

        shin = bpy.data.objects.new(f"Allo_Shin_{side}", None)
        shin.location = (0, 0.12, -1.04)
        link_obj(shin, parent=thigh)
        make_cyl(f"Allo_ShinMesh_{side}", 0.17, 1.16, (0, -0.14, -0.54), mats["allo_body"], shin, rot=(-0.26, 0, 0), verts=8)
        make_box(f"Allo_Foot_{side}", (0.34, 0.62, 0.16), (0, -0.08, -1.16), mats["allo_body"], shin, bevel=0.04)
        legs.append((thigh, shin))

    return {
        "root": root,
        "hip": hip,
        "chest": chest,
        "neck": neck,
        "head": head,
        "jaw": jaw,
        "arms": arms,
        "tail": tail_segs,
        "legs": legs,
    }


# ---------------------------------------------------------------------------
# Dust Cloud Puffs (simple motion cues for video generator)
# ---------------------------------------------------------------------------
def build_dust_puffs(mats, count=10):
    puffs = []
    for i in range(count):
        p = make_sphere(f"Dust_{i}", 0.45, (0, -10, -5), mats["dust"], segs=8)
        puffs.append(p)
    return puffs


# ---------------------------------------------------------------------------
# Daytime Lighting & World
# ---------------------------------------------------------------------------
def setup_world_and_lights():
    scene = bpy.context.scene
    world = bpy.data.worlds.new("JungleDay")
    scene.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes.get("Background")
    bg.inputs["Color"].default_value = (0.50, 0.74, 0.86, 1.0)
    bg.inputs["Strength"].default_value = 0.85

    # Warm tropical sun key light casting dappled shadows
    sun_data = bpy.data.lights.new("Sun_Key", type="SUN")
    sun_data.energy = 4.2
    sun_data.color = (1.0, 0.94, 0.80)
    sun_data.angle = math.radians(2.5)
    sun = bpy.data.objects.new("Sun_Key", sun_data)
    sun.rotation_euler = (math.radians(48), math.radians(16), math.radians(-38))
    scene.collection.objects.link(sun)

    # Soft jungle canopy bounce fill
    fill_data = bpy.data.lights.new("Fill_Sky", type="SUN")
    fill_data.energy = 0.9
    fill_data.color = (0.55, 0.82, 0.72)
    fill = bpy.data.objects.new("Fill_Sky", fill_data)
    fill.rotation_euler = (math.radians(125), 0, math.radians(140))
    scene.collection.objects.link(fill)


# ---------------------------------------------------------------------------
# Camera Choreography
# ---------------------------------------------------------------------------
def build_camera():
    cam_data = bpy.data.cameras.new("ChaseCam")
    cam_data.lens = 24.0
    cam_data.clip_start = 0.2
    cam_data.clip_end = 250.0
    cam = bpy.data.objects.new("ChaseCam", cam_data)
    bpy.context.scene.collection.objects.link(cam)
    bpy.context.scene.camera = cam
    return cam


def aim_camera(cam, target: Vector, roll: float = 0.0):
    direction = (target - cam.location).normalized()
    rot_quat = direction.to_track_quat("-Z", "Y")
    eul = rot_quat.to_euler()
    eul.rotate_axis("Z", roll)
    cam.rotation_euler = eul


# ---------------------------------------------------------------------------
# Animate All 192 Frames
# ---------------------------------------------------------------------------
def animate_scene(jeep, allo, cam, puffs):
    scene = bpy.context.scene
    scene.frame_start = FRAME_START
    scene.frame_end = FRAME_END
    scene.render.fps = FPS

    for frame in range(FRAME_START, FRAME_END + 1):
        t = (frame - 1) / FPS
        scene.frame_set(frame)

        # ---- Jeep motion ----
        js = jeep_s(t)
        jp = track_pos(js, lateral=0.18 * math.sin(t * 1.9))
        jyaw, jpitch = track_heading(js)
        jeep["root"].location = jp
        jeep["root"].rotation_euler = (jpitch, 0.0, jyaw)
        jeep["root"].keyframe_insert(data_path="location", frame=frame)
        jeep["root"].keyframe_insert(data_path="rotation_euler", frame=frame)

        # Suspension bounce & body roll
        bounce = 0.045 * math.sin(t * 19.0) + 0.025 * math.cos(t * 31.0)
        broll = 0.032 * math.sin(t * 1.9 + 0.4)
        jeep["body"].location = (0, 0, bounce)
        jeep["body"].rotation_euler = (0.015 * math.sin(t * 14.0), broll, 0)
        jeep["body"].keyframe_insert(data_path="location", frame=frame)
        jeep["body"].keyframe_insert(data_path="rotation_euler", frame=frame)

        # Spinning wheels
        wheel_angle = -js / 0.46
        for w in jeep["wheels"]:
            w.rotation_euler = (wheel_angle, 0, 0)
            w.keyframe_insert(data_path="rotation_euler", frame=frame)

        # Girl ponytail & scarf flapping in wind
        jeep["ponytail"].rotation_euler = (-0.18 + 0.14 * math.sin(t * 22.0), 0, 0.15 * math.sin(t * 15.0))
        jeep["ponytail"].keyframe_insert(data_path="rotation_euler", frame=frame)
        jeep["scarf"].rotation_euler = (-0.08 + 0.12 * math.cos(t * 25.0), 0, 0.22 * math.sin(t * 18.0))
        jeep["scarf"].keyframe_insert(data_path="rotation_euler", frame=frame)

        # Guy reacts stronger during dino lunge (5.2-6.8s)
        lunge = dino_lunge(t)
        jeep["flare_arm"].rotation_euler = (0.12 * math.sin(t * 7.5) + 0.28 * lunge, 0, -0.18 * lunge)
        jeep["flare_arm"].keyframe_insert(data_path="rotation_euler", frame=frame)

        # ---- Allosaurus motion ----
        gap = dino_gap(t)
        ds = js - gap
        dp = track_pos(ds, lateral=-0.22 * math.sin(t * 2.2))
        dyaw, dpitch = track_heading(ds)
        allo["root"].location = dp
        allo["root"].rotation_euler = (dpitch, 0.0, dyaw)
        allo["root"].keyframe_insert(data_path="location", frame=frame)
        allo["root"].keyframe_insert(data_path="rotation_euler", frame=frame)

        # Bipedal sprint cycle (2.25 strides/sec)
        stride = t * 2.25 * 2.0 * math.pi
        hip_bob = 0.22 * abs(math.sin(stride)) - 0.14 * lunge
        allo["hip"].location = (0, 0.35 * lunge, 2.35 + hip_bob)
        allo["hip"].rotation_euler = (0.06 * math.cos(stride * 2.0) - 0.18 * lunge, 0.04 * math.sin(stride), 0.06 * math.sin(stride))
        allo["hip"].keyframe_insert(data_path="location", frame=frame)
        allo["hip"].keyframe_insert(data_path="rotation_euler", frame=frame)

        # Neck & head bob + snapping lunge
        allo["neck"].rotation_euler = (-0.10 * math.sin(stride) - 0.32 * lunge, 0, 0.08 * math.sin(stride))
        allo["neck"].keyframe_insert(data_path="rotation_euler", frame=frame)
        jaw_open = 0.18 + 0.42 * lunge + 0.08 * max(0.0, math.sin(t * 4.5))
        allo["jaw"].rotation_euler = (-jaw_open, 0, 0)
        allo["jaw"].keyframe_insert(data_path="rotation_euler", frame=frame)

        # Counterbalancing tail sway
        for idx, seg in enumerate(allo["tail"]):
            seg.rotation_euler = (0.04 * math.cos(stride - idx * 0.7), 0, 0.14 * math.sin(stride - idx * 0.65))
            seg.keyframe_insert(data_path="rotation_euler", frame=frame)

        # Alternating bipedal stride legs
        for side_idx, (thigh, shin) in enumerate(allo["legs"]):
            phase = stride + (0.0 if side_idx == 0 else math.pi)
            thigh_ang = 0.68 * math.sin(phase)
            shin_ang = -0.35 - 0.48 * max(0.0, math.cos(phase))
            thigh.rotation_euler = (thigh_ang, 0, 0)
            shin.rotation_euler = (shin_ang, 0, 0)
            thigh.keyframe_insert(data_path="rotation_euler", frame=frame)
            shin.keyframe_insert(data_path="rotation_euler", frame=frame)

        # Grasping arms pump slightly
        for side_idx, arm in enumerate(allo["arms"]):
            arm.rotation_euler = (0.22 * math.sin(stride + side_idx * math.pi) + 0.25 * lunge, 0, 0)
            arm.keyframe_insert(data_path="rotation_euler", frame=frame)

        # ---- Trailing dust puffs ----
        for i, puff in enumerate(puffs):
            age = ((t * 2.4 + i / len(puffs)) % 1.0)
            ps = js - 2.1 - age * 7.2
            pp = track_pos(ps, lateral=((-1) ** i) * (0.72 + age * 0.6))
            pp.z += 0.25 + age * 0.9
            puff.location = pp
            sc = 0.35 + age * 1.15
            puff.scale = (sc, sc, sc * 0.72)
            puff.keyframe_insert(data_path="location", frame=frame)
            puff.keyframe_insert(data_path="scale", frame=frame)

        # ---- Smooth sweeping chase camera ----
        # 0.0-2.2s: low front-3/4 reverse shot looking past jeep to reveal dino
        # 2.2-5.8s: arcs smoothly to wide side-rear-3/4 angle
        # 5.8-8.0s: low dramatic pull-back tracking final sprint
        u1 = smoothstep(0.6, 3.2, t)
        u2 = smoothstep(5.4, 8.0, t)
        cam_side = 3.2 * (1.0 - u1) + 9.2 * u1 + 1.2 * u2
        cam_ahead = 6.8 * (1.0 - u1) + (-3.2) * u1 + 2.2 * u2
        cam_h = 1.75 + 0.95 * u1 - 0.25 * u2
        cam_pos = track_pos(js + cam_ahead, lateral=cam_side)
        cam_pos.z += cam_h + 0.06 * math.sin(t * 11.5)
        cam_pos.x += 0.04 * math.cos(t * 13.0)
        cam.location = cam_pos

        look_s = js - gap * (0.28 + 0.22 * u1)
        target = track_pos(look_s, lateral=0.0)
        target.z += 1.65 + 0.30 * lunge
        aim_camera(cam, target, roll=math.radians(2.2 * math.sin(t * 1.2) - 1.8 * lunge))

        cam.keyframe_insert(data_path="location", frame=frame)
        cam.keyframe_insert(data_path="rotation_euler", frame=frame)


# ---------------------------------------------------------------------------
# Render Settings
# ---------------------------------------------------------------------------
def configure_render():
    scene = bpy.context.scene
    try:
        scene.render.engine = "BLENDER_EEVEE_NEXT"
    except TypeError:
        scene.render.engine = "BLENDER_EEVEE"
    scene.render.resolution_x = RES_X
    scene.render.resolution_y = RES_Y
    scene.render.resolution_percentage = 100
    scene.render.fps = FPS
    if hasattr(scene.render.image_settings, "media_type"):
        scene.render.image_settings.media_type = "VIDEO"
    scene.render.image_settings.file_format = "FFMPEG"
    scene.render.ffmpeg.format = "MPEG4"
    scene.render.ffmpeg.codec = "H264"
    scene.render.ffmpeg.constant_rate_factor = "MEDIUM"
    scene.render.filepath = MP4_OUT


def main():
    clear_scene()
    mats = {
        "jungle_floor": make_mat("JungleFloor", (0.14, 0.28, 0.11), roughness=0.95),
        "dirt_track": make_mat("DirtTrack", (0.42, 0.29, 0.18), roughness=0.92),
        "bark_dark": make_mat("BarkDark", (0.20, 0.14, 0.09), roughness=0.95),
        "bark_moss": make_mat("BarkMoss", (0.20, 0.22, 0.11), roughness=0.95),
        "foliage_deep": make_mat("FoliageDeep", (0.08, 0.28, 0.10), roughness=0.75),
        "foliage_mid": make_mat("FoliageMid", (0.14, 0.42, 0.14), roughness=0.70),
        "foliage_bright": make_mat("FoliageBright", (0.27, 0.56, 0.18), roughness=0.65),
        "rock": make_mat("Rock", (0.34, 0.35, 0.30), roughness=0.90),
        "jeep_terracotta": make_mat("JeepTerracotta", (0.76, 0.30, 0.16), roughness=0.45),
        "jeep_teal": make_mat("JeepTeal", (0.16, 0.44, 0.43), roughness=0.48),
        "jeep_cream": make_mat("JeepCream", (0.89, 0.84, 0.72), roughness=0.65),
        "brass": make_mat("Brass", (0.78, 0.62, 0.28), roughness=0.35, metallic=0.8),
        "wood": make_mat("Wood", (0.46, 0.28, 0.14), roughness=0.75),
        "dark_metal": make_mat("DarkMetal", (0.12, 0.13, 0.14), roughness=0.55, metallic=0.5),
        "tire": make_mat("Tire", (0.08, 0.08, 0.09), roughness=0.88),
        "leather": make_mat("Leather", (0.38, 0.21, 0.11), roughness=0.68),
        "headlight": make_mat("Headlight", (1.0, 0.96, 0.82), roughness=0.2, emission=3.0),
        "girl_vest": make_mat("GirlVest", (0.12, 0.52, 0.34), roughness=0.7),
        "guy_shirt": make_mat("GuyShirt", (0.86, 0.64, 0.16), roughness=0.7),
        "scarf_coral": make_mat("ScarfCoral", (0.94, 0.34, 0.24), roughness=0.65),
        "skin_warm": make_mat("SkinWarm", (0.78, 0.56, 0.42), roughness=0.6),
        "skin_tan": make_mat("SkinTan", (0.68, 0.48, 0.35), roughness=0.6),
        "hair_dark": make_mat("HairDark", (0.11, 0.07, 0.05), roughness=0.55),
        "flare_red": make_mat("FlareRed", (0.95, 0.18, 0.12), roughness=0.35, emission=2.0),
        "flare_glow": make_mat("FlareGlow", (1.0, 0.52, 0.18), roughness=0.2, emission=6.0),
        "allo_body": make_mat("AlloBody", (0.24, 0.35, 0.26), roughness=0.58),
        "allo_belly": make_mat("AlloBelly", (0.62, 0.56, 0.38), roughness=0.68),
        "allo_crest": make_mat("AlloCrest", (0.82, 0.36, 0.14), roughness=0.45),
        "allo_eye": make_mat("AlloEye", (0.98, 0.80, 0.14), roughness=0.2, emission=2.5),
        "teeth": make_mat("Teeth", (0.94, 0.92, 0.85), roughness=0.35),
        "dust": make_mat("Dust", (0.72, 0.62, 0.48), roughness=0.98),
    }

    build_jungle(mats)
    jeep = build_jeep(mats)
    allo = build_allosaurus(mats)
    puffs = build_dust_puffs(mats)
    setup_world_and_lights()
    cam = build_camera()
    animate_scene(jeep, allo, cam, puffs)
    configure_render()

    bpy.ops.wm.save_as_mainfile(filepath=BLEND_OUT)
    print(f"Saved Blender guide scene to: {BLEND_OUT}")
    if DO_RENDER:
        bpy.ops.render.render(animation=True)
        print(f"Rendered MP4 guide to: {MP4_OUT}")


if __name__ == "__main__":
    main()