"""8-second stylized allosaurus jungle chase animation for Blender 4.x.
Run from Blender's Scripting workspace or with: blender --background --python create_jungle_chase.py
Creates an editable .blend and an H.264 MP4 in ./Jungle_Chase_Output.
"""
import bpy
import math
import os
import random
from mathutils import Vector

# ------------------------------ USER SETTINGS ------------------------------
FPS = 24
DURATION_SECONDS = 8
END_FRAME = FPS * DURATION_SECONDS
RESOLUTION = (1920, 1080)
RENDER_ANIMATION = True      # Set False to build/save the .blend without rendering.
RENDER_SAMPLES = 32
RANDOM_SEED = 42

random.seed(RANDOM_SEED)

# ------------------------------ CLEAN SCENE --------------------------------
bpy.ops.object.select_all(action='SELECT')
bpy.ops.object.delete(use_global=False)
for datablocks in (bpy.data.materials, bpy.data.curves, bpy.data.meshes, bpy.data.cameras, bpy.data.lights):
    # Remove unused datablocks left by a previous run.
    for block in list(datablocks):
        if block.users == 0:
            datablocks.remove(block)

scene = bpy.context.scene
try:
    scene.render.engine = 'BLENDER_EEVEE_NEXT'
except TypeError:
    scene.render.engine = 'BLENDER_EEVEE'
scene.render.resolution_x, scene.render.resolution_y = RESOLUTION
scene.render.resolution_percentage = 100
scene.render.fps = FPS
scene.frame_start = 1
scene.frame_end = END_FRAME
if hasattr(scene.render.image_settings, 'media_type'):
    scene.render.image_settings.media_type = 'VIDEO'
scene.render.image_settings.file_format = 'FFMPEG'
scene.render.ffmpeg.format = 'MPEG4'
scene.render.ffmpeg.codec = 'H264'
scene.render.ffmpeg.constant_rate_factor = 'MEDIUM'
scene.render.ffmpeg.ffmpeg_preset = 'GOOD'
scene.render.image_settings.color_mode = 'RGB'
scene.render.film_transparent = False
scene.render.resolution_percentage = 100
scene.render.use_motion_blur = True
scene.render.filepath = "//Jungle_Allosaurus_Chase.mp4"
scene.render.image_settings.color_depth = '8'
try:
    scene.render.engine = 'BLENDER_EEVEE_NEXT'
except TypeError:
    scene.render.engine = 'BLENDER_EEVEE'
scene.render.image_settings.color_mode = 'RGB'
scene.render.ffmpeg.gopsize = 12
scene.render.threads_mode = 'FIXED'
scene.render.threads = max(2, os.cpu_count() or 4)
if hasattr(scene, 'eevee') and hasattr(scene.eevee, 'taa_render_samples'):
    scene.eevee.taa_render_samples = RENDER_SAMPLES

# Filmic, bright tropical daylight, with a little cinematic contrast.
scene.view_settings.view_transform = 'AgX'
scene.view_settings.look = 'AgX - Medium High Contrast'
scene.view_settings.exposure = 0.0
scene.view_settings.gamma = 1.0
scene.world.color = (0.16, 0.23, 0.16)
world = scene.world
world.use_nodes = True
world.node_tree.nodes['Background'].inputs['Color'].default_value = (0.20, 0.34, 0.25, 1)
world.node_tree.nodes['Background'].inputs['Strength'].default_value = 0.55

# ------------------------------ MATERIALS ----------------------------------
def material(name, color, roughness=0.72, metallic=0.0, emission=None):
    m = bpy.data.materials.new(name)
    m.diffuse_color = (*color, 1)
    m.use_nodes = True
    bsdf = m.node_tree.nodes.get('Principled BSDF')
    bsdf.inputs['Base Color'].default_value = (*color, 1)
    bsdf.inputs['Roughness'].default_value = roughness
    bsdf.inputs['Metallic'].default_value = metallic
    if emission:
        bsdf.inputs['Emission Color'].default_value = (*emission, 1)
        bsdf.inputs['Emission Strength'].default_value = 0.25
    if name == 'Smoky teal windshield':
        bsdf.inputs['Alpha'].default_value = 0.20
        if hasattr(m, 'surface_render_method'):
            m.surface_render_method = 'DITHERED'
        if hasattr(m, 'blend_method'):
            m.blend_method = 'BLEND'
    return m

M = {}
M['ground'] = material('Jungle floor | deep moss', (0.085, 0.19, 0.075))
M['road'] = material('Sun-baked ochre track', (0.36, 0.255, 0.12))
M['road_light'] = material('Dusty track variation', (0.47, 0.34, 0.17))
M['rock'] = material('Warm river stones', (0.24, 0.22, 0.16))
M['bark'] = material('Wet dark tree bark', (0.18, 0.105, 0.055))
M['bark_light'] = material('Bark highlights', (0.29, 0.18, 0.085))
M['leaf1'] = material('Canopy | deep emerald', (0.025, 0.19, 0.075))
M['leaf2'] = material('Canopy | jungle green', (0.055, 0.30, 0.10))
M['leaf3'] = material('Canopy | sunlit lime', (0.23, 0.43, 0.10))
M['leaf4'] = material('Canopy | blue green', (0.025, 0.23, 0.18))
M['vine'] = material('Vines', (0.12, 0.23, 0.07))
M['jeep_body'] = material('Jeep | deep lagoon enamel', (0.035, 0.25, 0.23), 0.32, 0.32)
M['jeep_light'] = material('Jeep | pale seafoam trim', (0.48, 0.66, 0.49), 0.4, 0.18)
M['rubber'] = material('Tire rubber', (0.018, 0.023, 0.02), 0.88)
M['metal'] = material('Brushed warm steel', (0.37, 0.40, 0.34), 0.28, 0.72)
M['darkmetal'] = material('Dark iron', (0.045, 0.065, 0.058), 0.42, 0.62)
M['seat'] = material('Worn saddle leather', (0.31, 0.17, 0.075), 0.8)
M['glass'] = material('Smoky teal windshield', (0.12, 0.34, 0.34), 0.2, 0.1)
M['headlight'] = material('Warm headlamp glass', (0.95, 0.76, 0.32), 0.24, 0.15, (0.8, 0.42, 0.08))
M['skin1'] = material('Warm skin tone', (0.60, 0.31, 0.19), 0.66)
M['skin2'] = material('Golden skin tone', (0.78, 0.48, 0.29), 0.68)
M['hair1'] = material('Dark espresso hair', (0.045, 0.023, 0.018), 0.9)
M['hair2'] = material('Chestnut hair', (0.20, 0.065, 0.027), 0.9)
M['shirt1'] = material('Driver | sun-faded turquoise', (0.045, 0.36, 0.34), 0.75)
M['scarf'] = material('Driver | vermilion scarf', (0.72, 0.13, 0.045), 0.7)
M['shirt2'] = material('Passenger | marigold shirt', (0.83, 0.39, 0.075), 0.78)
M['vest'] = material('Passenger | dark canvas vest', (0.17, 0.17, 0.10), 0.85)
M['eyes'] = material('Dark eyes', (0.012, 0.009, 0.007), 0.28)
M['ivory'] = material('Ivory details', (0.83, 0.74, 0.53), 0.5)
M['dino'] = material('Allosaurus | deep fern scales', (0.19, 0.28, 0.12), 0.82)
M['dino_light'] = material('Allosaurus | ochre underside', (0.54, 0.40, 0.19), 0.86)
M['dino_dark'] = material('Allosaurus | dark mottling', (0.075, 0.12, 0.055), 0.86)
M['dino_eye'] = material('Allosaurus | hot amber eye', (0.95, 0.32, 0.025), 0.25, 0.05, (0.9, 0.12, 0.0))
M['mouth'] = material('Allosaurus | mouth shadow', (0.055, 0.018, 0.012), 0.92)

# ------------------------------ GEOMETRY HELPERS ---------------------------
def set_mat(obj, mat):
    if mat:
        obj.data.materials.append(mat)
    return obj

def parent_to(obj, parent):
    if parent:
        obj.parent = parent
    return obj

def cube(name, loc, dims, mat, bevel=0.0, parent=None):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc)
    o = bpy.context.object
    o.name = name
    o.dimensions = dims
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    if bevel:
        mod = o.modifiers.new('Soft machined edges', 'BEVEL')
        mod.width = bevel
        mod.segments = 3
        o.modifiers.new('Weighted corner normals', 'WEIGHTED_NORMAL')
    set_mat(o, mat)
    parent_to(o, parent)
    return o

def uv(name, loc, scale, mat, parent=None, segments=16, rings=10):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=segments, ring_count=rings, radius=1, location=loc)
    o = bpy.context.object
    o.name = name
    o.scale = scale
    set_mat(o, mat)
    parent_to(o, parent)
    return o

def cyl(name, loc, radius, depth, mat, parent=None, vertices=16, rotation=None, radius2=None):
    if radius2 is None:
        bpy.ops.mesh.primitive_cylinder_add(vertices=vertices, radius=radius, depth=depth, location=loc)
    else:
        bpy.ops.mesh.primitive_cone_add(vertices=vertices, radius1=radius, radius2=radius2, depth=depth, location=loc)
    o = bpy.context.object
    o.name = name
    if rotation:
        o.rotation_euler = rotation
    set_mat(o, mat)
    if vertices <= 16:
        bevel = o.modifiers.new('Tiny edge glints', 'BEVEL')
        bevel.width = min(0.035, radius * 0.1)
        bevel.segments = 2
        o.modifiers.new('Soft normals', 'WEIGHTED_NORMAL')
    parent_to(o, parent)
    return o

def torus(name, loc, major, minor, mat, parent=None, rotation=None):
    bpy.ops.mesh.primitive_torus_add(major_segments=24, minor_segments=8, major_radius=major, minor_radius=minor, location=loc)
    o = bpy.context.object
    o.name = name
    if rotation:
        o.rotation_euler = rotation
    set_mat(o, mat)
    parent_to(o, parent)
    return o

def beam(name, a, b, radius, mat, parent=None, vertices=10):
    a, b = Vector(a), Vector(b)
    d = b - a
    o = cyl(name, (a + b) * 0.5, radius, d.length, mat, parent, vertices)
    o.rotation_mode = 'QUATERNION'
    o.rotation_quaternion = d.to_track_quat('Z', 'Y')
    return o

def capsule(name, a, b, radius, mat, parent=None):
    a, b = Vector(a), Vector(b)
    d = b - a
    o = uv(name, (a + b) * 0.5, (radius, d.length * 0.62 + radius, radius), mat, parent, 14, 8)
    o.rotation_mode = 'QUATERNION'
    o.rotation_quaternion = d.to_track_quat('Y', 'Z')
    return o

def curve_line(name, points, bevel, mat, parent=None, resolution=2):
    cu = bpy.data.curves.new(name, 'CURVE')
    cu.dimensions = '3D'
    cu.resolution_u = 12
    cu.bevel_depth = bevel
    cu.bevel_resolution = resolution
    spline = cu.splines.new('BEZIER')
    spline.bezier_points.add(len(points)-1)
    for bp, p in zip(spline.bezier_points, points):
        bp.co = p
        bp.handle_left_type = 'AUTO'
        bp.handle_right_type = 'AUTO'
    ob = bpy.data.objects.new(name, cu)
    bpy.context.collection.objects.link(ob)
    set_mat(ob, mat)
    parent_to(ob, parent)
    return ob

def key(obj, frame, prop='location'):
    obj.keyframe_insert(data_path=prop, frame=frame)

def animate_linear(obj):
    if obj.animation_data and obj.animation_data.action:
        act = obj.animation_data.action
        try:
            fcurves = list(act.fcurves)
        except AttributeError:
            fcurves = []
            for layer in act.layers:
                for strip in layer.strips:
                    for cb in getattr(strip, 'channelbags', []):
                        fcurves.extend(cb.fcurves)
        for fc in fcurves:
            for kp in fc.keyframe_points:
                kp.interpolation = 'BEZIER'
                kp.handle_left_type = 'AUTO_CLAMPED'
                kp.handle_right_type = 'AUTO_CLAMPED'

# ------------------------------ JUNGLE SET ---------------------------------
# Continuous forest floor and broad ochre track.
cube('Endless jungle floor', (0, 2, -0.24), (34, 70, 0.42), M['ground'], 0.12)
cube('Packed dirt trail', (0, 2, -0.015), (7.2, 70, 0.08), M['road'], 0.03)

# Track scuffs and little pebbles, distributed outside the wheel path.
for i in range(105):
    x = random.choice([-1, 1]) * random.uniform(3.6, 8.5)
    y = random.uniform(-22, 29)
    r = random.uniform(0.05, 0.22)
    ob = uv('Jungle floor stone', (x, y, -0.005), (r*1.6, r, r*0.5), random.choice([M['rock'], M['road_light'], M['bark_light']]), segments=10, rings=6)
    ob.rotation_euler[2] = random.uniform(-math.pi, math.pi)

# Stylized pointed leaf mesh, used in canopy and foreground plants.
def leaf_mesh(name, loc, length, width, mat, rotation=(0,0,0), parent=None):
    verts = [(-width, 0, 0), (0, length*0.26, width*0.11), (width, 0, 0),
             (0, length*0.72, width*0.07), (0, length, 0), (0, length*0.36, -width*0.10)]
    faces = [(0,1,5), (1,3,5), (1,4,3), (3,2,5), (0,5,2)]
    mesh = bpy.data.meshes.new(name + ' mesh')
    mesh.from_pydata(verts, [], faces)
    mesh.materials.append(mat)
    ob = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(ob)
    ob.location = loc
    ob.rotation_euler = rotation
    parent_to(ob, parent)
    solid = ob.modifiers.new('Leaf body', 'SOLIDIFY')
    solid.thickness = 0.025
    ob.modifiers.new('Leaf soft normals', 'WEIGHTED_NORMAL')
    return ob

# Big layered trees form a dense, tropical wall behind the action.
for side in (-1, 1):
    for ti, y in enumerate([-17, -12, -7, -2, 3, 8, 13, 18, 23, 28]):
        x = side * random.uniform(5.2, 8.4)
        h = random.uniform(5.8, 9.0)
        trunk_r = random.uniform(0.20, 0.38)
        trunk = cyl('Rainforest tree trunk', (x, y, h*0.43), trunk_r, h*0.86, random.choice([M['bark'], M['bark_light']]), vertices=9)
        trunk.rotation_euler[1] = random.uniform(-0.10, 0.10)
        # Buttress roots.
        for k in range(3):
            ang = k * math.tau/3 + random.uniform(-0.15, 0.15)
            p2 = (x + math.cos(ang)*0.9, y + math.sin(ang)*0.8, 0.12)
            beam('Tree buttress root', (x, y, 0.8), p2, trunk_r*0.33, M['bark'])
        # Dense crown blobs.
        crown_z = h*0.84
        for k in range(7):
            dx = random.uniform(-1.5, 1.5)
            dy = random.uniform(-1.5, 1.5)
            dz = random.uniform(-0.4, 1.0)
            s = random.uniform(0.95, 1.8)
            uv('Layered jungle canopy', (x+dx, y+dy, crown_z+dz), (s*1.15, s*0.95, s*0.64), random.choice([M['leaf1'], M['leaf2'], M['leaf3'], M['leaf4']]), segments=12, rings=8)
        # Radiating palm-like fronds.
        for k in range(5):
            ang = k * math.tau/5 + random.uniform(-0.25, 0.25)
            start = (x, y, crown_z-0.15)
            end = (x + math.cos(ang)*2.1, y + math.sin(ang)*2.0, crown_z-0.8)
            beam('Palm frond stem', start, end, 0.055, M['bark_light'], vertices=7)
            for j in range(1, 6):
                t = j/6
                px = x + math.cos(ang)*2.1*t
                py = y + math.sin(ang)*2.0*t
                pz = crown_z - 0.15 - 0.65*t
                leaf_mesh('Palm frond blade', (px, py, pz), random.uniform(0.65, 1.05), random.uniform(0.13,0.22), random.choice([M['leaf2'], M['leaf3'], M['leaf4']]), (random.uniform(-0.6,0.6), random.uniform(-0.5,0.5), ang))
        # Hanging lianas.
        if ti % 2 == 0:
            curve_line('Hanging jungle vine', [(x+0.4, y-0.2, h*0.82), (x+0.7, y-0.35, h*0.55), (x+0.45, y-0.25, h*0.29), (x+0.8, y-0.1, 1.0)], 0.035, M['vine'])

# Lower bushes and oversized tropical leaves frame the track without hiding the jeep.
for side in (-1, 1):
    for i in range(24):
        x = side * random.uniform(3.6, 5.2)
        y = random.uniform(-19, 27)
        base_z = random.uniform(0.18, 0.55)
        for j in range(random.randint(3,5)):
            ang = random.uniform(0, math.tau)
            length = random.uniform(0.85, 1.55)
            leaf_mesh('Broad understory leaf', (x+math.cos(ang)*0.2, y+math.sin(ang)*0.2, base_z), length, random.uniform(0.20,0.38), random.choice([M['leaf1'], M['leaf2'], M['leaf3'], M['leaf4']]), (random.uniform(-0.65,0.65), random.uniform(-0.7,0.7), ang))
        uv('Understory shrub', (x, y, 0.42), (0.65,0.55,0.46), random.choice([M['leaf1'], M['leaf2'], M['leaf4']]), segments=10, rings=7)

# A few dramatic leaves hang into the upper frame.
for i in range(18):
    x = random.choice([-1,1]) * random.uniform(4.5, 9.0)
    y = random.uniform(-12, 17)
    z = random.uniform(5.5, 8.5)
    leaf_mesh('High canopy silhouette', (x,y,z), random.uniform(1.1,2.3), random.uniform(0.28,0.5), random.choice([M['leaf1'],M['leaf2'],M['leaf4']]), (random.uniform(-0.7,0.7),random.uniform(-0.8,0.8),random.uniform(0,math.tau)))

# Fallen branch at the edge of the trail gives the jeep something to dodge.
log = cyl('Fallen mossy log', (2.65, 7.0, 0.34), 0.30, 3.8, M['bark'], vertices=12, rotation=(0, math.radians(90), math.radians(18)))
for i in range(5):
    uv('Moss patch on fallen log', (2.65+random.uniform(-0.12,0.12), 5.4+i*0.62, 0.56), (0.25,0.34,0.10), M['leaf2'], segments=10, rings=6)

# ------------------------------ OPEN-TOP JEEP ------------------------------
jeep = bpy.data.objects.new('JEEP | animated vehicle root', None)
bpy.context.collection.objects.link(jeep)
jeep.empty_display_type = 'CIRCLE'
jeep.empty_display_size = 0.7

# Underbody and body tub.
cube('Jeep chassis', (0,0,0.75), (1.62,2.75,0.34), M['darkmetal'], 0.10, jeep)
cube('Jeep open cabin tub', (0,-0.04,1.00), (1.72,2.35,0.48), M['jeep_body'], 0.16, jeep)
cube('Front hood', (0,0.99,1.30), (1.55,1.05,0.38), M['jeep_body'], 0.13, jeep)
cube('Hood center ridge', (0,1.00,1.50), (0.18,0.74,0.025), M['jeep_light'], 0.01, jeep)
cube('Rear tailgate', (0,-1.25,1.24), (1.57,0.16,0.56), M['jeep_light'], 0.06, jeep)
# Side panels leave the cabin open above the waistline.
for side in (-1,1):
    cube('Jeep low side sill', (side*0.79,-0.05,1.02), (0.13,2.20,0.45), M['jeep_light'], 0.055, jeep)
    cube('Rear wheel arch guard', (side*0.82,-0.98,1.18), (0.12,0.86,0.25), M['jeep_body'], 0.06, jeep)
    cube('Front wheel arch guard', (side*0.82,0.96,1.18), (0.12,0.84,0.25), M['jeep_body'], 0.06, jeep)
# Front grille and bumper.
cube('Black front grille', (0,1.56,1.25), (0.76,0.055,0.43), M['darkmetal'], 0.03, jeep)
for i in range(7):
    cube('Vertical grille slat', (-0.29+i*0.097,1.597,1.25), (0.026,0.025,0.34), M['metal'], 0.008, jeep)
cube('Front bumper', (0,1.68,0.77), (1.95,0.22,0.16), M['metal'], 0.045, jeep)
for side in (-1,1):
    cyl('Round headlight housing', (side*0.57,1.59,1.43), 0.18, 0.10, M['darkmetal'], jeep, 20, (math.pi/2,0,0))
    cyl('Warm glass headlight', (side*0.57,1.65,1.43), 0.135, 0.035, M['headlight'], jeep, 20, (math.pi/2,0,0))
    uv('Small front indicator', (side*0.78,1.52,1.23), (0.06,0.04,0.055), M['headlight'], jeep, 10, 6)
# Rear spare tire.
spare_anchor = bpy.data.objects.new('Spare tire mount', None)
bpy.context.collection.objects.link(spare_anchor)
spare_anchor.location = (0,-1.48,1.50)
spare_anchor.parent = jeep
spare = torus('Rear spare tire', (0,0,0), 0.30, 0.13, M['rubber'], spare_anchor, (math.pi/2,0,0))
spare.scale = (1,1,1)
cyl('Spare tire hub', (0,-0.13,0), 0.16, 0.12, M['metal'], spare_anchor, 16, (math.pi/2,0,0))
# Open cabin seats.
for side in (-1,1):
    cube('Leather seat cushion', (side*0.38,-0.27,1.37), (0.62,0.66,0.20), M['seat'], 0.11, jeep)
    cube('Leather seat back', (side*0.38,-0.65,1.78), (0.62,0.20,0.76), M['seat'], 0.10, jeep)
    # Seat stitching.
    for dx in (-0.17,0,0.17):
        cube('Seat seam', (side*0.38+dx,-0.765,1.78), (0.012,0.012,0.53), M['jeep_light'], 0.003, jeep)
# Dashboard and steering.
cube('Dashboard', (0,0.67,1.73), (1.55,0.22,0.30), M['darkmetal'], 0.055, jeep)
cube('Instrument panel', (-0.40,0.80,1.78), (0.47,0.04,0.16), M['jeep_light'], 0.025, jeep)
for i in range(3):
    cyl('Dashboard dial', (-0.56+i*0.15,0.831,1.79), 0.045, 0.018, M['headlight'], jeep, 12, (math.pi/2,0,0))
steer_pivot = bpy.data.objects.new('Steering column', None)
bpy.context.collection.objects.link(steer_pivot)
steer_pivot.location = (-0.40,0.55,1.97)
steer_pivot.parent = jeep
beam('Steering column shaft', (0,0,0), (0,0.22,-0.11), 0.045, M['metal'], steer_pivot)
torus('Steering wheel', (0,0.22,-0.11), 0.22, 0.028, M['darkmetal'], steer_pivot, (math.pi/2,0,0))
# Windshield frame, set low enough to keep faces unobstructed.
for side in (-1,1):
    beam('Windshield upright', (side*0.73,0.86,1.55), (side*0.73,0.97,2.48), 0.045, M['metal'], jeep)
beam('Windshield top rail', (-0.73,0.97,2.48), (0.73,0.97,2.48), 0.05, M['metal'], jeep)
beam('Windshield lower rail', (-0.73,0.86,1.62), (0.73,0.86,1.62), 0.045, M['metal'], jeep)
# Translucent tinted pane (subtle, not reflective enough to hide the people).
pane = cube('Smoky windshield pane', (0,0.925,2.04), (1.35,0.025,0.78), M['glass'], 0.015, jeep)
# Roll cage, no roof: unmistakably open top.
for side in (-1,1):
    beam('Rear roll cage upright', (side*0.75,-0.96,1.28), (side*0.75,-0.96,3.08), 0.055, M['jeep_light'], jeep)
    beam('Side roll cage rail', (side*0.75,-0.96,2.90), (side*0.75,0.20,2.90), 0.045, M['jeep_light'], jeep)
beam('Rear roll cage crossbar', (-0.75,-0.96,3.08), (0.75,-0.96,3.08), 0.055, M['jeep_light'], jeep)
beam('Cabin grab bar', (0.74,-0.80,2.35), (0.74,0.52,2.35), 0.035, M['metal'], jeep)
# Four animated wheels.
wheel_anchors = []
for side in (-1,1):
    for y in (-0.96,0.96):
        anchor = bpy.data.objects.new('Animated wheel hub', None)
        bpy.context.collection.objects.link(anchor)
        anchor.location = (side*0.94,y,0.57)
        anchor.parent = jeep
        wheel_anchors.append(anchor)
        torus('Chunky all-terrain tire', (0,0,0), 0.34, 0.125, M['rubber'], anchor, (0,math.pi/2,0))
        cyl('Wheel steel rim', (0,0,0), 0.245, 0.16, M['metal'], anchor, 20, (0,math.pi/2,0))
        cyl('Wheel dark inset', (side*0.00,0,0), 0.165, 0.18, M['darkmetal'], anchor, 16, (0,math.pi/2,0))
        cyl('Wheel hub cap', (0,0,0), 0.082, 0.20, M['jeep_light'], anchor, 16, (0,math.pi/2,0))
        for k in range(6):
            a = k*math.tau/6
            uv('Wheel lug nut', (0,math.cos(a)*0.19,math.sin(a)*0.19), (0.03,0.03,0.03), M['ivory'], anchor, 8, 5)
        # Tire tread blocks around the outer sidewall.
        for k in range(12):
            a = k*math.tau/12
            block = cube('Raised tire tread', (0,math.cos(a)*0.455,math.sin(a)*0.455), (0.19,0.13,0.10), M['rubber'], 0.025, anchor)
            block.rotation_euler[0] = a

# ------------------------------ JEEP OCCUPANTS -----------------------------
def build_person(label, x, shirt, skin, hair, driver=False):
    person = bpy.data.objects.new(label + ' | animated body', None)
    bpy.context.collection.objects.link(person)
    person.location = (x,-0.27,0)
    person.parent = jeep
    # Torso and neck.
    uv(label + ' torso', (0,0.0,1.86), (0.30,0.23,0.43), shirt, person, 16, 10)
    uv(label + ' neck', (0,0.10,2.22), (0.12,0.12,0.17), skin, person, 12, 8)
    # Face looks forward (+Y), with an expressive side-visible profile.
    uv(label + ' head', (0,0.12,2.51), (0.225,0.22,0.27), skin, person, 18, 12)
    uv(label + ' nose', (0,0.325,2.48), (0.065,0.075,0.075), skin, person, 10, 7)
    for side in (-1,1):
        uv(label + ' eye', (side*0.082,0.306,2.56), (0.028,0.022,0.031), M['eyes'], person, 10, 6)
        uv(label + ' ear', (side*0.22,0.13,2.50), (0.045,0.07,0.07), skin, person, 10, 6)
    # Hair silhouette and a few locks.
    uv(label + ' hair cap', (0,0.07,2.70), (0.235,0.22,0.14), hair, person, 14, 8)
    if driver:
        uv('Driver hair bun', (0,-0.16,2.61), (0.16,0.19,0.18), hair, person, 12, 8)
        for side in (-1,1):
            uv('Driver loose hair curl', (side*0.18,0.08,2.58), (0.07,0.14,0.16), hair, person, 10, 7)
    else:
        # tousled locks and a small ochre field cap brim
        for side in (-1,1):
            uv('Passenger tousled lock', (side*0.16,0.08,2.68), (0.10,0.14,0.10), hair, person, 10, 7)
        uv('Passenger field cap', (0,0.06,2.79), (0.25,0.23,0.07), M['jeep_light'], person, 14, 8)
        cube('Passenger cap brim', (0,0.24,2.74), (0.37,0.19,0.035), M['jeep_light'], 0.025, person)
    # Shoulder and arm bases.
    for side in (-1,1):
        uv(label + ' shoulder', (side*0.26,0.00,2.02), (0.17,0.19,0.19), shirt, person, 12, 8)
    if driver:
        # Both arms reach forward to the wheel.
        capsule('Driver upper arm L', (-0.25,0.0,2.04), (-0.34,0.28,1.95), 0.10, shirt, person)
        capsule('Driver forearm L', (-0.34,0.28,1.95), (-0.42,0.50,1.98), 0.075, skin, person)
        capsule('Driver upper arm R', (0.25,0.0,2.04), (0.20,0.27,1.94), 0.10, shirt, person)
        capsule('Driver forearm R', (0.20,0.27,1.94), (-0.24,0.54,2.00), 0.075, skin, person)
        uv('Driver hand', (-0.42,0.50,1.98), (0.09,0.09,0.07), skin, person)
        uv('Driver hand', (-0.24,0.54,2.00), (0.09,0.09,0.07), skin, person)
        # Red scarf streaming behind in the slipstream.
        scarf = cube('Driver streaming red scarf', (0.10,-0.34,2.23), (0.13,0.85,0.08), M['scarf'], 0.035, person)
        scarf.rotation_euler[0] = math.radians(-12)
        scarf.rotation_euler[2] = math.radians(-12)
    else:
        # One arm braces on the roll cage; the other points back at the predator.
        capsule('Passenger left upper arm', (-0.25,0,2.03), (-0.42,-0.03,1.85), 0.105, shirt, person)
        capsule('Passenger left forearm', (-0.42,-0.03,1.85), (-0.62,-0.10,2.28), 0.078, skin, person)
        uv('Passenger hand on cage', (-0.62,-0.10,2.28), (0.09,0.10,0.08), skin, person)
        capsule('Passenger right upper arm', (0.25,0,2.04), (0.38,0.0,2.25), 0.105, shirt, person)
        capsule('Passenger right forearm', (0.38,0.0,2.25), (0.42,-0.40,2.47), 0.08, skin, person)
        uv('Passenger pointing hand', (0.42,-0.48,2.49), (0.09,0.12,0.075), skin, person)
        capsule('Passenger pointing index finger', (0.42,-0.48,2.50), (0.42,-0.83,2.54), 0.035, skin, person)
        # Canvas vest front panels.
        cube('Passenger vest panel', (0,0.205,1.88), (0.43,0.055,0.50), M['vest'], 0.06, person)
    return person

woman = build_person('Mara | woman driving', -0.38, M['shirt1'], M['skin1'], M['hair1'], True)
man = build_person('Eli | man passenger', 0.38, M['shirt2'], M['skin2'], M['hair2'], False)

# ------------------------------ ALLOSAURUS ---------------------------------
dino = bpy.data.objects.new('ALLOSAURUS | animated predator root', None)
bpy.context.collection.objects.link(dino)
dino.empty_display_type = 'SPHERE'
dino.empty_display_size = 0.6

# Long, powerful trunk with ochre throat/belly.
uv('Allosaurus ribcage', (0,-0.10,2.02), (0.72,1.20,0.72), M['dino'], dino, 20, 14)
uv('Allosaurus belly', (0,0.15,1.70), (0.61,0.92,0.37), M['dino_light'], dino, 16, 10)
uv('Allosaurus pelvis', (0,-0.88,1.90), (0.70,0.69,0.63), M['dino'], dino, 16, 10)
# Neck rises forward and out from the torso.
capsule('Allosaurus thick neck', (0,0.55,2.18), (0,1.55,2.88), 0.43, M['dino'], dino)
uv('Allosaurus throat', (0,1.37,2.55), (0.37,0.70,0.34), M['dino_light'], dino, 16, 10)
# Long skull, upper muzzle and hinged lower jaw.
uv('Allosaurus skull', (0,2.02,3.02), (0.49,0.78,0.39), M['dino'], dino, 18, 12)
uv('Allosaurus muzzle', (0,2.52,2.94), (0.39,0.48,0.25), M['dino'], dino, 16, 10)
jaw_hinge = bpy.data.objects.new('Allosaurus lower jaw hinge', None)
bpy.context.collection.objects.link(jaw_hinge)
jaw_hinge.location = (0,2.02,2.82)
jaw_hinge.parent = dino
uv('Allosaurus lower jaw', (0,0.40,-0.14), (0.37,0.59,0.16), M['dino_light'], jaw_hinge, 16, 8)
uv('Allosaurus dark open mouth', (0,0.39,-0.035), (0.32,0.49,0.095), M['mouth'], jaw_hinge, 14, 8)
# Teeth on upper and lower jaws, a ragged silhouette rather than a smooth movie-monster grin.
for side in (-1,1):
    for i in range(5):
        yy = 2.15 + i*0.16
        z = 2.81 - abs(i-2)*0.018
        cyl('Upper conical tooth', (side*0.27,yy,z), 0.055, 0.18, M['ivory'], dino, 8, (math.pi,0,0), radius2=0.004)
        cyl('Lower conical tooth', (side*0.25,0.40+i*0.16,-0.025), 0.045, 0.14, M['ivory'], jaw_hinge, 8, (0,0,0), radius2=0.004)
# Eyes, sockets, brows and the distinctive paired brow horns of Allosaurus.
for side in (-1,1):
    uv('Allosaurus eye socket', (side*0.43,2.12,3.18), (0.12,0.18,0.13), M['dino_dark'], dino, 12, 8)
    uv('Allosaurus amber eye', (side*0.49,2.18,3.19), (0.07,0.10,0.085), M['dino_eye'], dino, 12, 8)
    uv('Allosaurus slit pupil', (side*0.535,2.20,3.20), (0.018,0.045,0.055), M['eyes'], dino, 8, 6)
    capsule('Allosaurus heavy brow ridge', (side*0.35,2.03,3.31), (side*0.42,2.36,3.35), 0.09, M['dino_dark'], dino)
    cyl('Allosaurus brow horn', (side*0.40,1.97,3.49), 0.12, 0.32, M['dino_light'], dino, 9, (math.radians(15),0,math.radians(side*10)), radius2=0.012)
    # Nostrils.
    uv('Allosaurus nostril', (side*0.25,2.80,3.01), (0.045,0.07,0.035), M['dino_dark'], dino, 8, 6)
# Back ridge scales and mottled flank plates.
for i in range(9):
    yy = 0.78 - i*0.34
    z = 2.67 + 0.12*math.sin(i/8*math.pi)
    uv('Allosaurus dorsal scute', (0,yy,z), (0.19,0.20,0.22), M['dino_dark'] if i%2 else M['dino_light'], dino, 10, 7)
for side in (-1,1):
    for i in range(9):
        yy = 0.48 - i*0.27
        zz = 2.02 + random.uniform(-0.30,0.32)
        uv('Allosaurus flank marking', (side*0.64,yy,zz), (0.035,random.uniform(0.09,0.18),random.uniform(0.08,0.14)), M['dino_dark'], dino, 8, 6)
# Long tapered tail, segmented with a gently rising tip.
beam('Allosaurus tail base', (0,-0.95,2.05), (0,-2.15,1.95), 0.39, M['dino'], dino, 12)
capsule('Allosaurus tail muscle', (0,-1.65,1.98), (0,-3.10,1.86), 0.27, M['dino'], dino)
capsule('Allosaurus tail taper', (0,-2.85,1.87), (0,-4.20,1.80), 0.15, M['dino'], dino)
cyl('Allosaurus tail tip', (0,-4.53,1.78), 0.15, 0.80, M['dino'], dino, 10, (math.pi/2,0,0), radius2=0.018)
# Powerful legs on pivot empties so the gait can cycle.
leg_pivots = []
for side in (-1,1):
    hip = bpy.data.objects.new('Allosaurus hip stride pivot', None)
    bpy.context.collection.objects.link(hip)
    hip.location = (side*0.46,-0.72,1.86)
    hip.parent = dino
    leg_pivots.append((hip, side))
    capsule('Allosaurus heavy thigh', (0,0,0), (0,0,-0.70), 0.27, M['dino'], hip)
    uv('Allosaurus knee', (0,0,-0.68), (0.25,0.27,0.25), M['dino'], hip, 12, 8)
    capsule('Allosaurus shin', (0,0,-0.68), (0,0.30,-1.39), 0.15, M['dino_light'], hip)
    uv('Allosaurus ankle', (0,0.30,-1.34), (0.16,0.18,0.17), M['dino'], hip, 10, 7)
    uv('Allosaurus broad foot', (0,0.57,-1.43), (0.23,0.53,0.16), M['dino'], hip, 12, 8)
    for claw_i in (-1,0,1):
        cyl('Allosaurus foot claw', (claw_i*0.13,0.95,-1.46), 0.065, 0.25, M['ivory'], hip, 8, (math.pi/2,0,0), radius2=0.012)
# Short, three-fingered arms.
arm_pivots = []
for side in (-1,1):
    sh = bpy.data.objects.new('Allosaurus arm pivot', None)
    bpy.context.collection.objects.link(sh)
    sh.location = (side*0.56,0.58,2.43)
    sh.parent = dino
    arm_pivots.append((sh, side))
    capsule('Allosaurus upper arm', (0,0,0), (side*0.08,0.20,-0.34), 0.12, M['dino'], sh)
    capsule('Allosaurus forearm', (side*0.08,0.20,-0.34), (side*0.10,0.42,-0.48), 0.085, M['dino_light'], sh)
    for claw_i in (-1,0,1):
        end = (side*0.10+claw_i*0.075,0.61,-0.48)
        start = (side*0.10+claw_i*0.055,0.43,-0.47)
        capsule('Allosaurus curved finger', start, end, 0.035, M['dino_dark'], sh)
        cyl('Allosaurus hand claw', (end[0],end[1]+0.04,end[2]-0.03), 0.028, 0.11, M['ivory'], sh, 7, (math.radians(-25),0,0), radius2=0.003)

# ------------------------------ ANIMATION -----------------------------------
# Jeep drives forward, with a small lateral dodge and suspension bounce.
travel = [(1,0.0,0.0),(48,3.0,-0.10),(96,6.0,0.27),(144,9.0,0.08),(192,12.0,-0.16)]
for fr, y, x in travel:
    jeep.location = (x,y,0.045 + (0.055 if fr in (48,144) else 0.0))
    jeep.rotation_euler = (math.radians(1.2 if fr in (48,144) else -0.7), 0, math.radians(1.6 if fr==96 else (-1.2 if fr==144 else 0.0)))
    key(jeep, fr, 'location')
    key(jeep, fr, 'rotation_euler')
animate_linear(jeep)

# Wheels roll continuously. Four wheel hubs rotate around their local axle.
for idx, anchor in enumerate(wheel_anchors):
    anchor.rotation_mode = 'XYZ'
    for fr, angle in [(1,0),(192, math.radians(1550))]:
        anchor.rotation_euler[0] = angle
        key(anchor, fr, 'rotation_euler')
    animate_linear(anchor)

# Driver bounces slightly with the track; the passenger leans and gestures back.
for fr, tilt in [(1,0.0),(48,-0.035),(96,0.045),(144,-0.055),(192,0.02)]:
    man.rotation_euler[0] = tilt
    man.rotation_euler[2] = math.radians(-8 if fr < 96 else 9)
    key(man, fr, 'rotation_euler')
    woman.rotation_euler[0] = -tilt*0.5
    key(woman, fr, 'rotation_euler')
    steer_pivot.rotation_euler[1] = math.radians(-6 if fr in (48,144) else 5 if fr==96 else 0)
    key(steer_pivot, fr, 'rotation_euler')
animate_linear(man)
animate_linear(woman)
animate_linear(steer_pivot)
# The driver's scarf flutters in the slipstream throughout the run.
scarf_obj = bpy.data.objects.get('Driver streaming red scarf')
if scarf_obj:
    for fr, flap in [(1,0.0),(24,0.18),(48,-0.12),(72,0.16),(96,-0.16),(120,0.19),(144,-0.12),(168,0.17),(192,0.0)]:
        scarf_obj.rotation_euler[0] = math.radians(-12) + flap
        scarf_obj.rotation_euler[2] = math.radians(-12) + flap*0.45
        key(scarf_obj, fr, 'rotation_euler')
    animate_linear(scarf_obj)

# Predator follows faster than the jeep: a steady closing gap over the shot.
for fr, jeep_y, relative_gap in [(1,0,-8.4),(48,3,-7.4),(96,6,-6.2),(144,9,-5.0),(192,12,-4.4)]:
    dino.location = (-0.30, jeep_y + relative_gap, 0.0)
    dino.rotation_euler = (0, math.radians(1.2 if fr in (48,144) else -0.8), math.radians(-1 if fr < 96 else 1.5))
    key(dino, fr, 'location')
    key(dino, fr, 'rotation_euler')
    # Low, powerful running body bounce.
    dino.scale = (1.0,1.0,1.0 + (0.025 if fr in (48,144) else 0.0))
    key(dino, fr, 'scale')
animate_linear(dino)

# Leg stride alternates with a clear heavy footfall rhythm.
for hip, side in leg_pivots:
    phase = 0 if side < 0 else math.pi
    for fr in list(range(1, END_FRAME+1, 12)) + [END_FRAME]:
        angle = math.sin((fr-1)/24*math.tau + phase) * 0.47
        hip.rotation_euler = (angle, 0, 0)
        key(hip, fr, 'rotation_euler')
    animate_linear(hip)
for arm, side in arm_pivots:
    for fr in list(range(1, END_FRAME+1, 24)) + [END_FRAME]:
        arm.rotation_euler = (math.sin((fr-1)/48*math.tau + (0 if side<0 else math.pi))*0.23, 0, math.radians(side*4))
        key(arm, fr, 'rotation_euler')
    animate_linear(arm)

# Roaring jaw opens as the Allosaurus closes the distance, then snaps near the end.
for fr, angle in [(1,-0.02),(24,-0.30),(48,-0.03),(72,-0.38),(96,-0.03),(120,-0.33),(144,0.0),(164,-0.40),(178,-0.08),(192,-0.28)]:
    jaw_hinge.rotation_euler[0] = angle
    key(jaw_hinge, fr, 'rotation_euler')
animate_linear(jaw_hinge)

# The predator's root yaw and body bounce create a subtle tail-whip silhouette.

# Camera follows the jeep in one continuous side-tracking shot.
cam_rig = bpy.data.objects.new('Camera follow rig', None)
bpy.context.collection.objects.link(cam_rig)
cam = bpy.data.cameras.new('Chase camera | 3/4 side tracking')
cam_obj = bpy.data.objects.new('Chase camera', cam)
bpy.context.collection.objects.link(cam_obj)
cam_obj.parent = cam_rig
cam_obj.location = (15.5, 3.0, 6.2)
target = Vector((0.0, -2.2, 2.0))
direction = target - Vector(cam_obj.location)
cam_obj.rotation_euler = direction.to_track_quat('-Z','Y').to_euler()
cam.lens = 49
cam.sensor_width = 36
cam.dof.use_dof = False
scene.camera = cam_obj
for fr, y in [(1,0),(48,3),(96,6),(144,9),(192,12)]:
    cam_rig.location = (0,y,0)
    key(cam_rig, fr, 'location')
animate_linear(cam_rig)
# Tiny camera vibration sells speed without making the guide hard to read.
base_cam_rotation = cam_obj.rotation_euler.copy()
for fr, zrot in [(1,0),(24,0.004),(48,-0.005),(72,0.003),(96,-0.004),(120,0.005),(144,-0.003),(168,0.006),(192,0)]:
    cam_obj.rotation_euler = (base_cam_rotation.x, base_cam_rotation.y, base_cam_rotation.z + zrot)
    key(cam_obj, fr, 'rotation_euler')
animate_linear(cam_obj)

# ------------------------------ LIGHTING ------------------------------------
sun_data = bpy.data.lights.new('Late morning tropical sun', 'SUN')
sun = bpy.data.objects.new('Late morning tropical sun', sun_data)
bpy.context.collection.objects.link(sun)
sun.rotation_euler = (math.radians(24), math.radians(-28), math.radians(-32))
sun_data.energy = 2.2
sun_data.angle = math.radians(18)

key_data = bpy.data.lights.new('Soft sky bounce', 'AREA')
key_light = bpy.data.objects.new('Soft sky bounce', key_data)
bpy.context.collection.objects.link(key_light)
key_light.location = (3.0, -1.5, 10.5)
key_data.energy = 1500
key_data.shape = 'DISK'
key_data.size = 9

rim_data = bpy.data.lights.new('Warm jungle rim', 'AREA')
rim = bpy.data.objects.new('Warm jungle rim', rim_data)
bpy.context.collection.objects.link(rim)
rim.location = (-5.0, 2.0, 7.5)
rim_data.energy = 1100
rim_data.color = (1.0,0.72,0.43)
rim_data.size = 7

# ------------------------------ RENDER POLISH ------------------------------
# Use modest ambient occlusion and soft shadows for a polished real-time render.
if hasattr(scene, 'eevee'):
    if hasattr(scene.eevee, 'gtao_distance'):
        scene.eevee.gtao_distance = 3
    if hasattr(scene.eevee, 'gtao_factor'):
        scene.eevee.gtao_factor = 1.25
    if hasattr(scene.eevee, 'use_soft_shadows'):
        scene.eevee.use_soft_shadows = True
scene.render.image_settings.color_mode = 'RGB'
scene.render.filepath = "//Jungle_Allosaurus_Chase.mp4"
scene.render.use_file_extension = True
scene.render.film_transparent = False
scene.render.resolution_percentage = 100
if hasattr(scene.render.image_settings, 'media_type'):
    scene.render.image_settings.media_type = 'VIDEO'
scene.render.image_settings.file_format = 'FFMPEG'
scene.camera.data.lens = 49

# Set a useful opening frame and select the vehicle root for an easy scene handoff.
scene.frame_set(1)
bpy.ops.object.select_all(action='DESELECT')
jeep.select_set(True)
bpy.context.view_layer.objects.active = jeep

# Save to a predictable sibling folder next to this script (or current blend folder).
try:
    base_dir = os.path.dirname(os.path.abspath(__file__))
except NameError:
    active_text = getattr(bpy.context.space_data, 'text', None) if bpy.context.space_data else None
    if active_text and active_text.filepath:
        base_dir = os.path.dirname(bpy.path.abspath(active_text.filepath))
    else:
        base_dir = bpy.path.abspath('//') if bpy.data.filepath else os.path.expanduser('~/Desktop')
if not base_dir or base_dir == '//':
    base_dir = os.path.expanduser('~/Desktop')
out_dir = os.path.join(base_dir, 'Jungle_Chase_Output')
os.makedirs(out_dir, exist_ok=True)
blend_path = os.path.join(out_dir, 'Jungle_Allosaurus_Chase.blend')
video_path = os.path.join(out_dir, 'Jungle_Allosaurus_Chase.mp4')
scene.render.filepath = video_path
bpy.ops.wm.save_as_mainfile(filepath=blend_path)
print('\nSaved Blender scene to:', blend_path)
print('Animation:', END_FRAME, 'frames at', FPS, 'fps =', DURATION_SECONDS, 'seconds')
print('MP4 target:', video_path)

if RENDER_ANIMATION:
    bpy.ops.render.render(animation=True)
    print('Finished rendering:', video_path)
else:
    print('Rendering disabled. Open the saved .blend and choose Render > Render Animation.')
