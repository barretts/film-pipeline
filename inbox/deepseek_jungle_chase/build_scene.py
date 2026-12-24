import bpy, bmesh, math, random, os, shutil
from mathutils import Vector, Matrix, Euler, Quaternion

# ============================================================
#  JUNGLE JEEP CHASE — 8s animatic guide (Blender 5.2)
# ============================================================
FPS = 24
F_START, F_END = 1, 192
WORK = r"C:\code\jungle_chase"
DELIV = r"\\localhost\C$\Users\barrett\Documents\Default Project\jungle_chase"
BLEND_NAME = "jungle_jeep_allosaurus_guide.blend"
os.makedirs(WORK, exist_ok=True)
os.makedirs(os.path.join(WORK, "previews"), exist_ok=True)

# ---------- math helpers ----------
def clamp(x, a, b): return max(a, min(b, x))
def lerp(a, b, t): return a + (b - a) * t
def smoothstep(a, b, x):
    if abs(b - a) < 1e-9: return 1.0 if x >= b else 0.0
    t = clamp((x - a) / (b - a), 0.0, 1.0)
    return t * t * (3 - 2 * t)
def sample(keys, t):
    if t <= keys[0][0]: return keys[0][1]
    for (t0, v0), (t1, v1) in zip(keys, keys[1:]):
        if t <= t1:
            u = (t - t0) / max(1e-9, t1 - t0)
            u = u * u * (3 - 2 * u)
            return lerp(v0, v1, u)
    return keys[-1][1]
def wobble(t, seed=0.0):
    return (math.sin(t * 1.7 + seed) * 0.5 +
            math.sin(t * 2.9 + seed * 2.1) * 0.3 +
            math.sin(t * 4.3 + seed * 3.7) * 0.2)

# ---------- timeline / staging ----------
JEEP_SPEED = 4.6
def jeep_x(t): return -12.0 + JEEP_SPEED * t
def jeep_y(t): return 0.16 * math.sin(t * 2.0)
def jeep_yaw(t): return -math.atan2(0.32 * math.cos(t * 2.0), JEEP_SPEED)

GAP_KEYS = [(0.0, 10.0), (3.0, 9.1), (5.0, 8.3), (6.6, 7.5), (7.35, 6.95), (7.75, 6.95), (7.958, 7.2)]
def dino_gap(t): return sample(GAP_KEYS, t)
def dino_y(t):
    base = 1.25 + 0.28 * math.sin(t * 1.7 + 0.4)
    lunge = smoothstep(6.2, 7.3, t)
    return lerp(base, 0.62, 0.8 * lunge)
def dino_yaw(t):
    return math.atan2(jeep_y(t) - dino_y(t), max(2.0, dino_gap(t))) * 0.55
def lunge_wind(t): return smoothstep(6.2, 6.9, t) * (1 - smoothstep(6.95, 7.15, t))
def lunge_thrust(t): return smoothstep(7.02, 7.62, t)
def lunge_lift(t): return 0.26 * smoothstep(6.9, 7.5, t)
def look_back(t): return smoothstep(2.8, 3.6, t) * (1 - smoothstep(5.2, 5.45, t))
def scream(t): return smoothstep(6.0, 6.5, t)
def glance(t): return smoothstep(6.3, 6.7, t) * (1 - smoothstep(6.9, 7.2, t))
JAW_KEYS = [(0.0, 0.06), (2.7, 0.06), (2.9, 0.48), (3.15, 0.48), (3.3, 0.05),
            (4.2, 0.05), (4.4, 0.52), (4.65, 0.52), (4.8, 0.05),
            (6.0, 0.05), (6.3, 0.72), (7.6, 0.78), (7.72, 0.04), (7.85, 0.16), (7.96, 0.24)]
def jaw_open(t): return sample(JAW_KEYS, t)

# ---------- scene reset ----------
bpy.ops.wm.read_factory_settings(use_empty=True)
SC = bpy.context.scene
SC.render.fps = FPS
SC.frame_start, SC.frame_end = F_START, F_END
SC.render.engine = 'BLENDER_EEVEE'
SC.render.resolution_x, SC.render.resolution_y = 1920, 1080
SC.render.resolution_percentage = 100
SC.render.image_settings.file_format = 'PNG'
SC.render.film_transparent = False
SC.unit_settings.system = 'METRIC'
SC.unit_settings.scale_length = 1.0
try:
    SC.eevee.taa_render_samples = 48
    SC.eevee.use_shadows = True
    SC.eevee.use_raytracing = False
    SC.eevee.use_fast_gi = True
    SC.eevee.fast_gi_distance = 2.5
except Exception as e:
    print("EEVEE settings:", e)
try:
    SC.view_settings.view_transform = 'AgX'
    SC.view_settings.look = 'AgX - Medium High Contrast'
except Exception as e:
    print("Color mgmt:", e)
SC.view_settings.exposure = 0.25
bpy.context.preferences.edit.keyframe_new_interpolation_type = 'LINEAR'

def new_coll(name):
    c = bpy.data.collections.new(name)
    SC.collection.children.link(c)
    return c

COL_ENV = new_coll("ENV")
COL_JEEP = new_coll("JEEP")
COL_CHAR = new_coll("CHARACTERS")
COL_DINO = new_coll("DINO")
COL_FX = new_coll("FX")
COL_CAM = new_coll("CAMERAS")
COL_LIGHT = new_coll("LIGHTS")
COL_GUIDE = new_coll("GUIDE")

# ---------- materials ----------
def mkmat(name, color, rough=0.65, metal=0.0, emit=None, estr=0.0, alpha=1.0, noise=None, scale=6.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    bsdf = nt.nodes.get("Principled BSDF")
    bsdf.inputs["Roughness"].default_value = rough
    bsdf.inputs["Metallic"].default_value = metal
    bsdf.inputs["Alpha"].default_value = alpha
    if emit is not None:
        bsdf.inputs["Emission Color"].default_value = (*emit, 1)
        bsdf.inputs["Emission Strength"].default_value = estr
    if noise is not None:
        c1, c2 = noise
        tex = nt.nodes.new("ShaderNodeTexNoise")
        tex.inputs["Scale"].default_value = scale
        tex.inputs["Detail"].default_value = 5.0
        tex.inputs["Roughness"].default_value = 0.65
        ramp = nt.nodes.new("ShaderNodeValToRGB")
        ramp.color_ramp.elements[0].position = 0.3
        ramp.color_ramp.elements[0].color = (*c1, 1)
        ramp.color_ramp.elements[1].position = 0.7
        ramp.color_ramp.elements[1].color = (*c2, 1)
        nt.links.new(tex.outputs["Fac"], ramp.inputs["Fac"])
        nt.links.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])
    else:
        bsdf.inputs["Base Color"].default_value = (*color, 1)
    m.diffuse_color = (*color, alpha)
    if alpha < 1.0:
        try: m.surface_render_method = 'BLENDED'
        except Exception: pass
    return m

M = {}
M["ground"] = mkmat("ENV_GROUND", (0.035, 0.075, 0.022), 0.95, noise=((0.018, 0.045, 0.012), (0.07, 0.13, 0.035)), scale=3.0)
M["road"] = mkmat("ENV_ROAD", (0.17, 0.105, 0.05), 0.95, noise=((0.10, 0.055, 0.025), (0.24, 0.16, 0.09)), scale=9.0)
M["rut"] = mkmat("ENV_RUT", (0.09, 0.055, 0.028), 0.98)
M["bark"] = mkmat("ENV_BARK", (0.12, 0.075, 0.038), 0.9, noise=((0.06, 0.035, 0.015), (0.2, 0.13, 0.07)), scale=12.0)
M["leaf1"] = mkmat("ENV_LEAF_DARK", (0.025, 0.105, 0.018), 0.8, noise=((0.012, 0.06, 0.01), (0.045, 0.16, 0.03)), scale=4.0)
M["leaf2"] = mkmat("ENV_LEAF_MID", (0.05, 0.19, 0.028), 0.78)
M["leaf3"] = mkmat("ENV_LEAF_LIGHT", (0.085, 0.27, 0.035), 0.75)
M["palm"] = mkmat("ENV_PALM", (0.07, 0.23, 0.03), 0.7)
M["fern"] = mkmat("ENV_FERN", (0.06, 0.22, 0.025), 0.72)
M["rock"] = mkmat("ENV_ROCK", (0.2, 0.19, 0.165), 0.92, noise=((0.12, 0.115, 0.1), (0.3, 0.29, 0.26)), scale=5.0)
M["log"] = mkmat("ENV_LOG", (0.15, 0.09, 0.045), 0.9, noise=((0.08, 0.045, 0.02), (0.24, 0.15, 0.08)), scale=8.0)
M["vine"] = mkmat("ENV_VINE", (0.04, 0.13, 0.02), 0.8)
M["dust"] = mkmat("FX_DUST", (0.52, 0.42, 0.28), 1.0, alpha=0.38)

M["jeep"] = mkmat("JEEP_ORANGE", (0.58, 0.13, 0.022), 0.45, metal=0.15)
M["jeep_dark"] = mkmat("JEEP_TRIM", (0.018, 0.018, 0.018), 0.5)
M["metal"] = mkmat("JEEP_METAL", (0.12, 0.12, 0.13), 0.35, metal=0.8)
M["chrome"] = mkmat("JEEP_CHROME", (0.65, 0.65, 0.68), 0.18, metal=1.0)
M["tire"] = mkmat("JEEP_TIRE", (0.018, 0.016, 0.014), 0.9)
M["seat"] = mkmat("JEEP_SEAT", (0.16, 0.09, 0.045), 0.8)
M["glass"] = mkmat("JEEP_GLASS", (0.4, 0.62, 0.7), 0.08, alpha=0.16)
M["headlight"] = mkmat("JEEP_HEADLIGHT", (1.0, 0.9, 0.7), 0.2, emit=(1.0, 0.86, 0.6), estr=4.0)
M["taillight"] = mkmat("JEEP_TAILLIGHT", (0.6, 0.02, 0.01), 0.3, emit=(0.9, 0.03, 0.01), estr=3.0)
M["cooler"] = mkmat("JEEP_COOLER", (0.05, 0.35, 0.42), 0.5)
M["can"] = mkmat("JEEP_GASCAN", (0.55, 0.04, 0.02), 0.5)
M["dirt"] = mkmat("JEEP_MUD", (0.16, 0.1, 0.05), 0.95)

M["skin_guy"] = mkmat("CHAR_SKIN_M", (0.15, 0.07, 0.032), 0.55)
M["skin_girl"] = mkmat("CHAR_SKIN_F", (0.55, 0.28, 0.14), 0.5)
M["hair_guy"] = mkmat("CHAR_HAIR_M", (0.012, 0.009, 0.006), 0.85)
M["hair_girl"] = mkmat("CHAR_HAIR_F", (0.24, 0.055, 0.018), 0.7)
M["shirt_guy"] = mkmat("CHAR_SHIRT_M", (0.02, 0.19, 0.16), 0.8)
M["shorts_guy"] = mkmat("CHAR_SHORTS_M", (0.24, 0.19, 0.11), 0.85)
M["top_girl"] = mkmat("CHAR_TOP_F", (0.66, 0.36, 0.02), 0.75)
M["shorts_girl"] = mkmat("CHAR_SHORTS_F", (0.035, 0.07, 0.13), 0.8)
M["cap"] = mkmat("CHAR_CAP", (0.16, 0.18, 0.08), 0.8)
M["glasses"] = mkmat("CHAR_GLASSES", (0.008, 0.008, 0.008), 0.2, metal=0.4)
M["scarf"] = mkmat("CHAR_SCARF", (0.55, 0.03, 0.02), 0.8)
M["mouth"] = mkmat("CHAR_MOUTH", (0.08, 0.01, 0.012), 0.7)

M["dino_skin"] = mkmat("DINO_SKIN", (0.1, 0.14, 0.04), 0.78,
                       noise=((0.055, 0.085, 0.022), (0.17, 0.2, 0.06)), scale=5.0)
M["dino_belly"] = mkmat("DINO_BELLY", (0.28, 0.25, 0.13), 0.82)
M["dino_dark"] = mkmat("DINO_DARK", (0.035, 0.05, 0.016), 0.8)
M["dino_crest"] = mkmat("DINO_CREST", (0.46, 0.08, 0.018), 0.7)
M["teeth"] = mkmat("DINO_TEETH", (0.85, 0.8, 0.62), 0.45)
M["claw"] = mkmat("DINO_CLAW", (0.04, 0.035, 0.028), 0.4)
M["eye"] = mkmat("DINO_EYE", (0.9, 0.55, 0.04), 0.3, emit=(0.9, 0.5, 0.02), estr=0.35)
M["pupil"] = mkmat("DINO_PUPIL", (0.006, 0.006, 0.006), 0.25)
M["tongue"] = mkmat("DINO_TONGUE", (0.3, 0.045, 0.055), 0.55)

# ---------- mesh builder ----------
class MeshBuilder:
    def __init__(self, name):
        self.name = name
        self.bm = bmesh.new()
        self.mats = []

    def _mi(self, mat):
        if mat not in self.mats: self.mats.append(mat)
        return self.mats.index(mat)

    def _tag(self, before, mat, smooth):
        self.bm.faces.ensure_lookup_table()
        mi = self._mi(mat)
        for f in self.bm.faces[before:]:
            f.material_index = mi
            f.smooth = smooth

    def cube(self, mat, size, loc=(0, 0, 0), rot=(0, 0, 0), smooth=False):
        before = len(self.bm.faces)
        mtx = (Matrix.Translation(Vector(loc)) @ Euler(rot, 'XYZ').to_matrix().to_4x4()
               @ Matrix.Diagonal(Vector((size[0], size[1], size[2], 1.0))))
        bmesh.ops.create_cube(self.bm, size=1.0, matrix=mtx)
        self._tag(before, mat, smooth)

    def sphere(self, mat, loc, radius, scale=(1, 1, 1), rot=(0, 0, 0), u=18, v=10, smooth=True):
        before = len(self.bm.faces)
        mtx = (Matrix.Translation(Vector(loc)) @ Euler(rot, 'XYZ').to_matrix().to_4x4()
               @ Matrix.Diagonal(Vector((radius * scale[0], radius * scale[1], radius * scale[2], 1.0))))
        bmesh.ops.create_uvsphere(self.bm, u_segments=u, v_segments=v, radius=1.0, matrix=mtx)
        self._tag(before, mat, smooth)

    def ico(self, mat, loc, radius, scale=(1, 1, 1), rot=(0, 0, 0), subdiv=2, smooth=True, noise=0.0, seed=0.0):
        before = len(self.bm.faces)
        ret = bmesh.ops.create_icosphere(self.bm, subdivisions=subdiv, radius=1.0)
        for vert in ret['verts']:
            k = 1.0 + noise * (0.6 * math.sin(vert.co.x * 3.1 + seed) +
                               0.4 * math.sin(vert.co.z * 4.7 + seed * 1.7))
            vert.co *= k
        mtx = (Matrix.Translation(Vector(loc)) @ Euler(rot, 'XYZ').to_matrix().to_4x4()
               @ Matrix.Diagonal(Vector((radius * scale[0], radius * scale[1], radius * scale[2], 1.0))))
        bmesh.ops.transform(self.bm, matrix=mtx, verts=ret['verts'])
        self._tag(before, mat, smooth)

    def cone(self, mat, p1, p2, r1, r2, segments=10, smooth=True, cap=True):
        p1, p2 = Vector(p1), Vector(p2)
        d = p2 - p1
        length = d.length
        if length < 1e-6: return
        mtx = Matrix.Translation((p1 + p2) * 0.5) @ d.to_track_quat('Z', 'Y').to_matrix().to_4x4()
        before = len(self.bm.faces)
        bmesh.ops.create_cone(self.bm, cap_ends=cap, cap_tris=False, segments=segments,
                              radius1=r1, radius2=r2, depth=length, matrix=mtx)
        self._tag(before, mat, smooth)

    def box8(self, mat, verts, smooth=False):
        before = len(self.bm.faces)
        vs = [self.bm.verts.new(v) for v in verts]
        for f in [(0, 1, 2, 3), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]:
            self.bm.faces.new([vs[i] for i in f])
        self._tag(before, mat, smooth)

    def ribbon(self, mat, pts, widths, mtx=None, smooth=True):
        if mtx is None: mtx = Matrix.Identity(4)
        before = len(self.bm.faces)
        rows = []
        for p, w in zip(pts, widths):
            v1 = self.bm.verts.new(mtx @ Vector((p[0], -w, p[2])))
            v2 = self.bm.verts.new(mtx @ Vector((p[0], +w, p[2])))
            rows.append((v1, v2))
        for i in range(len(rows) - 1):
            self.bm.faces.new((rows[i][0], rows[i][1], rows[i + 1][1], rows[i + 1][0]))
        self._tag(before, mat, smooth)

    def torus(self, mat, loc, major, minor, rot=(0, 0, 0), mseg=24, nseg=10, smooth=True):
        before = len(self.bm.faces)
        mtx = Matrix.Translation(Vector(loc)) @ Euler(rot, 'XYZ').to_matrix().to_4x4()
        grid = []
        for i in range(mseg):
            a = 2 * math.pi * i / mseg
            row = []
            for j in range(nseg):
                b = 2 * math.pi * j / nseg
                r = major + minor * math.cos(b)
                row.append(self.bm.verts.new(mtx @ Vector((r * math.cos(a), r * math.sin(a), minor * math.sin(b)))))
            grid.append(row)
        for i in range(mseg):
            for j in range(nseg):
                i2, j2 = (i + 1) % mseg, (j + 1) % nseg
                self.bm.faces.new((grid[i][j], grid[i2][j], grid[i2][j2], grid[i][j2]))
        self._tag(before, mat, smooth)

    def finish(self, coll, name=None, parent=None, loc=(0, 0, 0), rot=(0, 0, 0)):
        bmesh.ops.recalc_face_normals(self.bm, faces=self.bm.faces[:])
        me = bpy.data.meshes.new(name or self.name)
        self.bm.to_mesh(me)
        self.bm.free()
        for mat in self.mats: me.materials.append(mat)
        ob = bpy.data.objects.new(name or self.name, me)
        coll.objects.link(ob)
        ob.location = loc
        ob.rotation_euler = rot
        if parent is not None:
            ob.parent = parent
        return ob

def empty(name, parent, world_pos, coll, size=0.18):
    e = bpy.data.objects.new(name, None)
    coll.objects.link(e)
    e.empty_display_size = size
    e.rotation_mode = 'XYZ'
    if parent is None:
        e.location = Vector(world_pos)
    else:
        e.parent = parent
        e.location = Vector(world_pos) - Vector(REG[parent.name])
    REG[name] = tuple(world_pos)
    return e

REG = {}

def plane_obj(name, coll, x0, x1, y0, y1, z, mat):
    me = bpy.data.meshes.new(name)
    me.from_pydata([(x0, y0, z), (x1, y0, z), (x1, y1, z), (x0, y1, z)], [], [(0, 1, 2, 3)])
    me.update()
    me.materials.append(mat)
    ob = bpy.data.objects.new(name, me)
    coll.objects.link(ob)
    return ob

def bevel(ob, width=0.02, segments=2, angle=40):
    md = ob.modifiers.new("Bevel", 'BEVEL')
    md.width = width
    md.segments = segments
    md.limit_method = 'ANGLE'
    md.angle_limit = math.radians(angle)

def place(proto, name, coll, loc, rot_z=0.0, scale=1.0, scale3=None):
    ob = bpy.data.objects.new(name, proto.data)
    coll.objects.link(ob)
    ob.location = loc
    ob.rotation_euler = (0, 0, rot_z)
    if scale3 is not None:
        ob.scale = scale3
    else:
        ob.scale = (scale, scale, scale)
    return ob

# ---------- environment ----------
plane_obj("ENV_GROUND", COL_ENV, -50, 60, -45, 45, -0.02, M["ground"])

# wavy dirt track
bm = bmesh.new()
rows = []
N = 64
for i in range(N + 1):
    x = lerp(-48, 58, i / N)
    w = 3.15 + 0.22 * math.sin(x * 0.32) + 0.1 * math.sin(x * 0.91)
    rows.append((bm.verts.new((x, -w, 0.015)), bm.verts.new((x, w, 0.015))))
for i in range(N):
    bm.faces.new((rows[i][0], rows[i][1], rows[i + 1][1], rows[i + 1][0]))
bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
me = bpy.data.meshes.new("ENV_ROAD")
bm.to_mesh(me); bm.free()
me.materials.append(M["road"])
road = bpy.data.objects.new("ENV_ROAD", me); COL_ENV.objects.link(road)

# ruts
for yy in (-0.72, 0.72):
    bm = bmesh.new()
    rows = []
    for i in range(N + 1):
        x = lerp(-48, 58, i / N)
        w = 3.15 + 0.22 * math.sin(x * 0.32) + 0.1 * math.sin(x * 0.91)
        rows.append((bm.verts.new((x, yy - 0.16, 0.022)), bm.verts.new((x, yy + 0.16, 0.022))))
    for i in range(N):
        bm.faces.new((rows[i][0], rows[i][1], rows[i + 1][1], rows[i + 1][0]))
    me = bpy.data.meshes.new("ENV_RUT")
    bm.to_mesh(me); bm.free()
    me.materials.append(M["rut"])
    ob = bpy.data.objects.new("ENV_RUT", me); COL_ENV.objects.link(ob)

# ---------- foliage prototypes ----------
def make_tree(seed):
    rng = random.Random(seed)
    h = rng.uniform(10.0, 14.0)
    lean = rng.uniform(-0.8, 0.8)
    b = MeshBuilder("TREE_PROTO")
    pts = [(0, 0, 0)]
    for i in range(1, 5):
        u = i / 4
        pts.append((lean * u * u, rng.uniform(-0.15, 0.15) * u, h * u))
    for i in range(4):
        b.cone(M["bark"], pts[i], pts[i + 1], lerp(0.46, 0.2, i / 4), lerp(0.42, 0.16, (i + 1) / 4), 9)
    top = pts[-1]
    for k in range(3):
        a = rng.uniform(0, 2 * math.pi)
        p2 = (top[0] + math.cos(a) * rng.uniform(1.4, 2.6), top[1] + math.sin(a) * rng.uniform(1.4, 2.6), h + rng.uniform(-0.8, 0.8))
        b.cone(M["bark"], (top[0], top[1], h - 1.6), p2, 0.16, 0.05, 7)
    for k in range(5):
        a = 2 * math.pi * k / 5 + rng.uniform(-0.4, 0.4)
        r = rng.uniform(1.2, 2.8)
        loc = (top[0] + math.cos(a) * r, top[1] + math.sin(a) * r, h + rng.uniform(-0.2, 2.2))
        b.ico(rng.choice([M["leaf1"], M["leaf2"], M["leaf3"]]), loc,
              rng.uniform(2.0, 3.2), scale=(1.0, 1.0, 0.62), subdiv=2, noise=0.22, seed=seed + k)
    b.ico(M["leaf1"], (top[0], top[1], h + 0.6), 2.4, scale=(1.1, 1.1, 0.7), subdiv=2, noise=0.2, seed=seed + 9)
    ob = b.finish(COL_ENV, "TREE_PROTO")
    return ob

TREE_PROTOS = [make_tree(s) for s in (11, 22, 33)]
for p in TREE_PROTOS:
    p.hide_viewport = True
    p.hide_render = True

def make_palm(seed):
    rng = random.Random(seed)
    h = rng.uniform(8.0, 11.0)
    lean = rng.uniform(0.6, 1.6)
    b = MeshBuilder("PALM_PROTO")
    pts = []
    for i in range(6):
        u = i / 5
        pts.append((0, lean * (u ** 1.7), h * u))
    for i in range(5):
        b.cone(M["bark"], pts[i], pts[i + 1], lerp(0.26, 0.13, i / 5), lerp(0.24, 0.12, (i + 1) / 5), 8)
    crown = Vector(pts[-1])
    for k in range(10):
        a = 2 * math.pi * k / 10 + rng.uniform(-0.15, 0.15)
        L = rng.uniform(2.7, 3.9)
        mtx = (Matrix.Translation(crown) @ Matrix.Rotation(a, 4, 'Z') @
               Matrix.Rotation(rng.uniform(-0.18, 0.12), 4, 'Y'))
        pts2, widths = [], []
        for j in range(8):
            u = j / 7
            pts2.append((L * u, 0, 0.75 * math.sin(math.pi * u) - 1.55 * u * u))
            widths.append(0.26 * (math.sin(math.pi * u) ** 0.55) * (0.72 + 0.28 * (j % 2)))
        b.ribbon(rng.choice([M["palm"], M["fern"]]), pts2, widths, mtx)
    for k in range(3):
        a = 2 * math.pi * k / 3
        b.sphere(M["bark"], crown + Vector((math.cos(a) * 0.2, math.sin(a) * 0.2, -0.15)), 0.14)
    ob = b.finish(COL_ENV, "PALM_PROTO")
    return ob

PALM_PROTOS = [make_palm(101), make_palm(202)]
for p in PALM_PROTOS:
    p.hide_viewport = True
    p.hide_render = True

def make_bush(seed):
    rng = random.Random(seed)
    b = MeshBuilder("BUSH_PROTO")
    for k in range(4):
        b.ico(rng.choice([M["leaf1"], M["leaf2"], M["leaf3"]]),
              (rng.uniform(-0.7, 0.7), rng.uniform(-0.7, 0.7), rng.uniform(0.2, 0.7)),
              rng.uniform(0.6, 1.1), scale=(1.1, 1.0, 0.8), subdiv=2, noise=0.3, seed=seed + k)
    ob = b.finish(COL_ENV, "BUSH_PROTO")
    return ob

BUSH_PROTOS = [make_bush(301), make_bush(302), make_bush(303)]
for p in BUSH_PROTOS:
    p.hide_viewport = True
    p.hide_render = True

def make_fern(seed):
    rng = random.Random(seed)
    b = MeshBuilder("FERN_PROTO")
    for k in range(10):
        a = 2 * math.pi * k / 10 + rng.uniform(-0.12, 0.12)
        L = rng.uniform(0.7, 1.25)
        mtx = (Matrix.Translation((0, 0, 0.05)) @ Matrix.Rotation(a, 4, 'Z') @
               Matrix.Rotation(rng.uniform(-0.35, -0.05), 4, 'Y'))
        pts, widths = [], []
        for j in range(6):
            u = j / 5
            pts.append((L * u, 0, 0.35 * math.sin(math.pi * u) - 0.15 * u * u))
            widths.append(0.075 * (math.sin(math.pi * u) ** 0.5))
        b.ribbon(M["fern"], pts, widths, mtx)
    ob = b.finish(COL_ENV, "FERN_PROTO")
    return ob

FERN_PROTOS = [make_fern(401), make_fern(402)]
for p in FERN_PROTOS:
    p.hide_viewport = True
    p.hide_render = True

def make_bigleaf(seed):
    rng = random.Random(seed)
    b = MeshBuilder("BIGLEAF_PROTO")
    b.cone(M["vine"], (0, 0, 0), (0.1, 0, 1.2), 0.035, 0.02, 6)
    for k in range(3):
        a = rng.uniform(0, 2 * math.pi)
        mtx = (Matrix.Translation((0.1, 0, 1.1)) @ Matrix.Rotation(a, 4, 'Z') @
               Matrix.Rotation(rng.uniform(-0.5, -0.1), 4, 'Y'))
        L = rng.uniform(0.8, 1.3)
        pts, widths = [], []
        for j in range(7):
            u = j / 6
            pts.append((L * u, 0, 0.2 * math.sin(math.pi * u)))
            widths.append(0.3 * (math.sin(math.pi * u) ** 0.7))
        b.ribbon(rng.choice([M["leaf1"], M["leaf2"]]), pts, widths, mtx)
    ob = b.finish(COL_ENV, "BIGLEAF_PROTO")
    return ob

BIGLEAF_PROTOS = [make_bigleaf(501), make_bigleaf(502)]
for p in BIGLEAF_PROTOS:
    p.hide_viewport = True
    p.hide_render = True

def make_rock(seed):
    rng = random.Random(seed)
    b = MeshBuilder("ROCK_PROTO")
    b.ico(M["rock"], (0, 0, 0.15), rng.uniform(0.4, 0.8), scale=(1.3, 1.0, 0.6),
          subdiv=2, noise=0.38, seed=seed)
    ob = b.finish(COL_ENV, "ROCK_PROTO")
    return ob

ROCK_PROTOS = [make_rock(601), make_rock(602)]

def make_log(seed):
    rng = random.Random(seed)
    b = MeshBuilder("LOG_PROTO")
    b.cone(M["log"], (-1.4, 0, 0.28), (1.4, 0, 0.24), 0.26, 0.22, 10)
    b.cone(M["log"], (0.4, 0, 0.3), (0.9, 0.5, 0.9), 0.1, 0.03, 6)
    b.ico(M["leaf2"], (0.9, 0.55, 0.95), 0.3, scale=(1.2, 1.2, 0.6), subdiv=1, noise=0.2, seed=seed)
    ob = b.finish(COL_ENV, "LOG_PROTO")
    return ob

LOG_PROTOS = [make_log(701), make_log(702)]
for p in ROCK_PROTOS + LOG_PROTOS:
    p.hide_viewport = True
    p.hide_render = True

def make_vine(seed):
    rng = random.Random(seed)
    b = MeshBuilder("VINE_PROTO")
    pts = []
    for i in range(7):
        u = i / 6
        pts.append((0.35 * math.sin(u * 3.0 + seed), 0.2 * math.cos(u * 2.2 + seed), 8.0 - 7.2 * u))
    for i in range(6):
        b.cone(M["vine"], pts[i], pts[i + 1], 0.028, 0.02, 5)
    for i in range(3):
        u = rng.uniform(0.25, 0.85)
        b.ico(M["leaf1"], (pts[int(u * 6)][0], pts[int(u * 6)][1], pts[int(u * 6)][2]),
              0.16, scale=(1.4, 1.0, 0.5), subdiv=1, noise=0.2, seed=seed + i)
    ob = b.finish(COL_ENV, "VINE_PROTO")
    return ob

VINE_PROTOS = [make_vine(801), make_vine(802), make_vine(803)]
for p in VINE_PROTOS:
    p.hide_viewport = True
    p.hide_render = True

# ---------- placement ----------
rng = random.Random(4242)

# tall trees
for i in range(46):
    side = -1 if i % 2 else 1
    x = rng.uniform(-44, 54)
    y = side * rng.uniform(7.0, 19.0)
    proto = rng.choice(TREE_PROTOS)
    place(proto, f"TREE_{i:02d}", COL_ENV, (x, y, 0),
          rot_z=rng.uniform(0, 2 * math.pi), scale=rng.uniform(0.85, 1.3))

# palms
for i in range(26):
    side = -1 if i % 2 else 1
    x = rng.uniform(-42, 52)
    y = side * rng.uniform(5.4, 9.2)
    proto = rng.choice(PALM_PROTOS)
    rz = rng.uniform(0, 2 * math.pi)
    if side > 0: rz += math.pi
    place(proto, f"PALM_{i:02d}", COL_ENV, (x, y, 0), rot_z=rz, scale=rng.uniform(0.85, 1.2))

# bushes / ferns / ground cover
for i in range(58):
    side = -1 if i % 2 else 1
    x = rng.uniform(-45, 55)
    y = side * rng.uniform(3.45, 7.5)
    if i % 3 == 0:
        proto, s = rng.choice(FERN_PROTOS), rng.uniform(0.7, 1.3)
    else:
        proto, s = rng.choice(BUSH_PROTOS), rng.uniform(0.55, 1.25)
    place(proto, f"UNDER_{i:02d}", COL_ENV, (x, y, 0), rot_z=rng.uniform(0, 6.28), scale=s)

for i in range(16):
    side = -1 if i % 2 else 1
    x = rng.uniform(-40, 50)
    y = side * rng.uniform(3.5, 6.0)
    place(rng.choice(BIGLEAF_PROTOS), f"BIGLEAF_{i:02d}", COL_ENV, (x, y, 0),
          rot_z=rng.uniform(0, 6.28), scale=rng.uniform(0.7, 1.15))

# foreground ferns for shot 3 (camera path at y ~ +3.9, looking -Y)
for i, x in enumerate((17.5, 23.0, 28.5)):
    place(FERN_PROTOS[i % 2], f"FG_FERN_{i}", COL_ENV, (x, 3.15, 0), rot_z=0.7 + i, scale=1.15)

# rocks and logs at track edges
for i in range(18):
    side = -1 if i % 2 else 1
    x = rng.uniform(-42, 52)
    y = side * rng.uniform(3.3, 5.2)
    place(rng.choice(ROCK_PROTOS), f"ROCK_{i:02d}", COL_ENV, (x, y, 0),
          rot_z=rng.uniform(0, 6.28), scale=rng.uniform(0.5, 1.3))
for i in range(6):
    side = -1 if i % 2 else 1
    place(rng.choice(LOG_PROTOS), f"LOG_{i:02d}", COL_ENV,
          (rng.uniform(-38, 48), side * rng.uniform(4.2, 6.0), 0),
          rot_z=rng.uniform(0, 6.28), scale=rng.uniform(0.7, 1.1))

# vines
for i in range(10):
    side = -1 if i % 2 else 1
    place(rng.choice(VINE_PROTOS), f"VINE_{i:02d}", COL_ENV,
          (rng.uniform(-40, 50), side * rng.uniform(6.0, 9.0), 0),
          rot_z=rng.uniform(0, 6.28), scale=rng.uniform(0.8, 1.2))

# distant canopy wall
for i in range(18):
    side = -1 if i % 2 else 1
    b = MeshBuilder("BG_CANOPY")
    b.ico(rng.choice([M["leaf1"], M["leaf2"]]), (0, 0, 0), rng.uniform(4.0, 7.0),
          scale=(1.2, 1.0, 0.7), subdiv=2, noise=0.25, seed=i)
    ob = b.finish(COL_ENV, f"BG_CANOPY_{i:02d}")
    ob.location = (rng.uniform(-50, 60), side * rng.uniform(20, 32), rng.uniform(5, 10))
    ob.rotation_euler = (0, 0, rng.uniform(0, 6.28))
    ob.scale = (1.3, 1.3, 1.0)

print("ENV_BUILD_OK objects:", len(bpy.data.objects))

# ============================================================
#  JEEP
# ============================================================
JEEP_ROOT = empty("JEEP_ROOT", None, (0, 0, 0), COL_JEEP, 0.4)
JEEP_CHASSIS = empty("JEEP_CHASSIS", JEEP_ROOT, (0, 0, 0), COL_JEEP, 0.35)

jb = MeshBuilder("JEEP_BODY")
jb.cube(M["jeep"], (3.0, 1.68, 0.55), (-0.35, 0, 0.92))
jb.cube(M["jeep"], (1.0, 1.55, 0.16), (1.62, 0, 1.10))
jb.cube(M["jeep_dark"], (0.08, 1.5, 0.44), (2.12, 0, 0.90))
for k in range(7):
    jb.cube(M["jeep"], (0.05, 0.06, 0.36), (2.17, -0.6 + k * 0.2, 0.92))
jb.cube(M["jeep_dark"], (0.16, 1.95, 0.18), (2.22, 0, 0.66))
jb.cone(M["metal"], (2.26, -0.28, 0.80), (2.26, 0.28, 0.80), 0.07, 0.07, 10)
for yy in (-0.52, 0.52):
    jb.cone(M["headlight"], (2.16, yy, 1.00), (2.24, yy, 1.00), 0.125, 0.125, 14)
    jb.torus(M["chrome"], (2.18, yy, 1.00), 0.145, 0.022, rot=(0, math.pi / 2, 0), mseg=18, nseg=8)
for xx in (1.42, -1.32):
    for yy in (-0.95, 0.95):
        jb.cube(M["jeep_dark"], (1.05, 0.30, 0.14), (xx, yy, 0.97))
jb.cube(M["jeep"], (0.12, 1.68, 0.55), (-1.90, 0, 0.92))
for yy in (-0.62, 0.62):
    jb.cube(M["taillight"], (0.05, 0.18, 0.14), (-1.97, yy, 1.00))
# windshield
jb.cube(M["glass"], (0.02, 1.50, 0.64), (0.885, 0, 1.52), rot=(0, -0.20, 0))
jb.cube(M["jeep_dark"], (0.14, 1.62, 0.06), (0.95, 0, 1.21))
jb.cube(M["jeep_dark"], (0.12, 1.62, 0.06), (0.82, 0, 1.84))
for yy in (-0.78, 0.78):
    jb.cone(M["jeep_dark"], (0.95, yy, 1.21), (0.82, yy, 1.84), 0.035, 0.035, 8)
# roll hoop
for yy in (-0.72, 0.72):
    jb.cone(M["jeep_dark"], (-0.55, yy, 1.18), (-0.55, yy, 1.86), 0.045, 0.045, 10)
    jb.sphere(M["jeep_dark"], (-0.55, yy, 1.86), 0.055)
jb.cone(M["jeep_dark"], (-0.55, -0.72, 1.86), (-0.55, 0.72, 1.86), 0.045, 0.045, 10)
# seats
for yy in (-0.45, 0.45):
    jb.cube(M["seat"], (0.50, 0.50, 0.10), (-0.20, yy, 0.90))
    jb.cube(M["seat"], (0.12, 0.50, 0.55), (-0.48, yy, 1.17), rot=(0, -0.14, 0))
    jb.cube(M["seat"], (0.10, 0.35, 0.16), (-0.53, yy, 1.49))
# dash, console, cooler, can
jb.cube(M["jeep_dark"], (0.26, 1.60, 0.22), (0.62, 0, 1.12))
jb.cube(M["jeep_dark"], (0.08, 0.34, 0.18), (0.53, -0.45, 1.23))
jb.cube(M["jeep_dark"], (0.40, 0.22, 0.22), (-0.05, 0, 1.04))
jb.cube(M["cooler"], (0.45, 0.40, 0.30), (-1.25, -0.15, 1.20))
jb.cube(M["chrome"], (0.47, 0.42, 0.04), (-1.25, -0.15, 1.37))
jb.cube(M["can"], (0.28, 0.18, 0.38), (-1.55, 0.55, 1.25))
jb.cone(M["jeep_dark"], (-1.55, 0.55, 1.44), (-1.55, 0.55, 1.49), 0.04, 0.04, 8)
# steering wheel
jb.torus(M["jeep_dark"], (0.35, -0.45, 1.36), 0.16, 0.028, rot=(0, math.pi / 2 - 0.40, 0), mseg=20, nseg=8)
jb.sphere(M["jeep_dark"], (0.35, -0.45, 1.36), 0.05)
jb.cone(M["jeep_dark"], (0.58, -0.45, 1.24), (0.37, -0.45, 1.35), 0.03, 0.025, 8)
# mirrors
for yy in (-1.0, 1.0):
    jb.cone(M["jeep_dark"], (0.95, yy * 0.82, 1.62), (0.98, yy, 1.68), 0.02, 0.02, 6)
    jb.cube(M["jeep_dark"], (0.05, 0.15, 0.12), (0.99, yy, 1.69))
# mud / rocker
for yy in (-0.86, 0.86):
    jb.cube(M["dirt"], (2.8, 0.06, 0.10), (-0.3, yy, 0.70))
JEEP_BODY = jb.finish(COL_JEEP, "JEEP_BODY", parent=JEEP_CHASSIS)
bevel(JEEP_BODY, 0.018, 2, 35)

# antenna
ANT_BASE = empty("JEEP_ANTENNA_BASE", JEEP_CHASSIS, (-1.72, 0.68, 1.18), COL_JEEP, 0.1)
ab = MeshBuilder("JEEP_ANTENNA")
ab.cone(M["jeep_dark"], (0, 0, 0), (-0.10, 0.02, 1.30), 0.014, 0.004, 6)
ab.sphere(M["jeep_dark"], (-0.10, 0.02, 1.30), 0.02)
ab.finish(COL_JEEP, "JEEP_ANTENNA", parent=ANT_BASE)

# wheel prototype
wb = MeshBuilder("WHEEL")
wb.torus(M["tire"], (0, 0, 0), 0.31, 0.145, rot=(math.pi / 2, 0, 0), mseg=28, nseg=12)
wb.cone(M["metal"], (0, -0.16, 0), (0, 0.16, 0), 0.19, 0.19, 16)
wb.sphere(M["jeep_dark"], (0, 0.17, 0), 0.10, scale=(1, 0.25, 1))
for i in range(14):
    a = 2 * math.pi * i / 14
    wb.cube(M["tire"], (0.09, 0.34, 0.07), (math.cos(a) * 0.43, 0, math.sin(a) * 0.43), rot=(0, -a, 0))
for i in range(5):
    a = 2 * math.pi * i / 5
    wb.sphere(M["chrome"], (math.cos(a) * 0.10, 0.175, math.sin(a) * 0.10), 0.022)
    wb.sphere(M["chrome"], (math.cos(a) * 0.10, -0.175, math.sin(a) * 0.10), 0.022)
WHEEL_PROTO = wb.finish(COL_JEEP, "WHEEL_PROTO")
WHEEL_DATA = WHEEL_PROTO.data

WHEEL_DEFS = [("FL", 1.42, -0.98, True), ("FR", 1.42, 0.98, True),
              ("RL", -1.32, -0.98, False), ("RR", -1.32, 0.98, False)]
WHEEL_SPINS = {}
WHEEL_STEERS = {}
for code, wx, wy, front in WHEEL_DEFS:
    if front:
        piv = empty(f"JEEP_STEER_{code}", JEEP_ROOT, (wx, wy, 0.46), COL_JEEP, 0.12)
        WHEEL_STEERS[code] = piv
    else:
        piv = JEEP_ROOT
    spin = empty(f"JEEP_SPIN_{code}", piv, (wx, wy, 0.46), COL_JEEP, 0.12)
    WHEEL_SPINS[code] = spin
    wo = bpy.data.objects.new(f"JEEP_WHEEL_{code}", WHEEL_DATA)
    COL_JEEP.objects.link(wo)
    wo.parent = spin
    wo.location = (0, 0, 0)

# spare tire
SPARE = bpy.data.objects.new("JEEP_SPARE", WHEEL_DATA)
COL_JEEP.objects.link(SPARE)
SPARE.parent = JEEP_CHASSIS
SPARE.location = (-2.18, 0, 1.15)
SPARE.rotation_euler = (0, 0, math.pi / 2)
SPARE.scale = (0.9, 0.9, 0.9)
jb2 = MeshBuilder("JEEP_SPARE_MOUNT")
jb2.cube(M["metal"], (0.10, 0.16, 0.30), (-2.06, 0, 1.15))
jb2.finish(COL_JEEP, "JEEP_SPARE_MOUNT", parent=JEEP_CHASSIS)

bpy.data.objects.remove(WHEEL_PROTO, do_unlink=True)

print("JEEP_BUILD_OK objects:", len(bpy.data.objects))

# ============================================================
#  CHARACTERS (right-hand drive: guy at y=-0.45, girl at y=+0.45)
# ============================================================
GUY_TORSO = empty("GUY_TORSO", JEEP_CHASSIS, (-0.20, -0.45, 0.88), COL_CHAR, 0.12)
GUY_HEAD_CTRL = empty("GUY_HEAD_CTRL", GUY_TORSO, (-0.16, -0.45, 1.56), COL_CHAR, 0.1)
GIRL_TORSO = empty("GIRL_TORSO", JEEP_CHASSIS, (-0.22, 0.45, 0.88), COL_CHAR, 0.12)
GIRL_HEAD_CTRL = empty("GIRL_HEAD_CTRL", GIRL_TORSO, (-0.18, 0.45, 1.57), COL_CHAR, 0.1)
GIRL_HAIR_CTRL = empty("GIRL_HAIR_CTRL", GIRL_HEAD_CTRL, (-0.28, 0.45, 1.69), COL_CHAR, 0.08)
GIRL_SCARF_CTRL = empty("GIRL_SCARF_CTRL", GIRL_TORSO, (-0.22, 0.45, 1.48), COL_CHAR, 0.08)

# ---- guy body (relative to GUY_TORSO) ----
gb = MeshBuilder("GUY_BODY")
gb.sphere(M["shorts_guy"], (0, 0, 0.0), 1.0, scale=(0.20, 0.17, 0.12))
gb.sphere(M["shirt_guy"], (0.02, 0, 0.35), 1.0, scale=(0.21, 0.16, 0.30))
for sy in (-1, 1):
    gb.sphere(M["shirt_guy"], (0.0, sy * 0.20, 0.54), 0.08)
    gb.cone(M["skin_guy"], (0.0, sy * 0.22, 0.54), (0.22, sy * 0.10, 0.40), 0.055, 0.05, 8)
    gb.sphere(M["skin_guy"], (0.22, sy * 0.10, 0.40), 0.05)
    gb.cone(M["skin_guy"], (0.22, sy * 0.10, 0.40), (0.50, sy * 0.02, 0.48), 0.05, 0.042, 8)
    gb.sphere(M["skin_guy"], (0.50, sy * 0.02, 0.48), 0.052)
    gb.cone(M["shorts_guy"], (0.0, sy * 0.10, 0.0), (0.40, sy * 0.12, -0.08), 0.085, 0.07, 8)
    gb.cone(M["skin_guy"], (0.40, sy * 0.12, -0.08), (0.45, sy * 0.13, -0.20), 0.065, 0.05, 8)
    gb.cube(M["jeep_dark"], (0.22, 0.12, 0.10), (0.52, sy * 0.13, -0.23))
gb.finish(COL_CHAR, "GUY_BODY", parent=GUY_TORSO)

# ---- guy head (relative to GUY_HEAD_CTRL at neck) ----
gh = MeshBuilder("GUY_HEAD")
gh.sphere(M["skin_guy"], (0.02, 0, 0.10), 0.15, scale=(1.0, 0.94, 1.06))
for sy in (-1, 1):
    gh.sphere(M["skin_guy"], (0.0, sy * 0.145, 0.10), 0.035)
gh.sphere(M["skin_guy"], (0.17, 0, 0.08), 0.032, scale=(1.2, 0.8, 0.85))
gh.sphere(M["hair_guy"], (-0.01, 0, 0.15), 0.15, scale=(0.95, 0.98, 0.80))
gh.sphere(M["cap"], (0.02, 0, 0.21), 0.16, scale=(1.0, 1.0, 0.55))
gh.cube(M["cap"], (0.15, 0.22, 0.025), (0.18, 0, 0.205), rot=(0, 0.12, 0))
gh.cube(M["glasses"], (0.03, 0.21, 0.055), (0.155, 0, 0.135))
for sy in (-1, 1):
    gh.cube(M["glasses"], (0.012, 0.075, 0.045), (0.172, sy * 0.058, 0.135))
gh.cube(M["mouth"], (0.012, 0.055, 0.015), (0.163, 0, 0.035))
gh.finish(COL_CHAR, "GUY_HEAD", parent=GUY_HEAD_CTRL)

# ---- girl body (relative to GIRL_TORSO) ----
fb = MeshBuilder("GIRL_BODY")
fb.sphere(M["shorts_girl"], (0, 0, 0.0), 1.0, scale=(0.19, 0.16, 0.11))
fb.sphere(M["top_girl"], (0.02, 0, 0.35), 1.0, scale=(0.20, 0.15, 0.29))
for sy in (-1, 1):
    fb.sphere(M["skin_girl"], (0.0, sy * 0.19, 0.53), 0.065)
# left arm (+Y) raised to the roll bar
fb.cone(M["skin_girl"], (0.0, 0.20, 0.53), (-0.05, 0.25, 0.75), 0.05, 0.045, 8)
fb.sphere(M["skin_girl"], (-0.05, 0.25, 0.75), 0.045)
fb.cone(M["skin_girl"], (-0.05, 0.25, 0.75), (-0.33, 0.27, 0.98), 0.045, 0.038, 8)
fb.sphere(M["skin_girl"], (-0.33, 0.27, 0.98), 0.052)
# right arm (-Y) braced on the door
fb.cone(M["skin_girl"], (0.0, -0.20, 0.53), (0.20, -0.25, 0.36), 0.05, 0.045, 8)
fb.sphere(M["skin_girl"], (0.20, -0.25, 0.36), 0.045)
fb.cone(M["skin_girl"], (0.20, -0.25, 0.36), (0.36, -0.26, 0.28), 0.045, 0.038, 8)
fb.sphere(M["skin_girl"], (0.36, -0.26, 0.28), 0.05)
for sy in (-1, 1):
    fb.cone(M["shorts_girl"], (0.0, sy * 0.10, 0.0), (0.38, sy * 0.12, -0.08), 0.08, 0.066, 8)
    fb.cone(M["skin_girl"], (0.38, sy * 0.12, -0.08), (0.44, sy * 0.13, -0.20), 0.06, 0.048, 8)
    fb.cube(M["jeep_dark"], (0.22, 0.12, 0.10), (0.51, sy * 0.13, -0.23))
fb.finish(COL_CHAR, "GIRL_BODY", parent=GIRL_TORSO)

# ---- girl head (relative to GIRL_HEAD_CTRL at neck) ----
fh = MeshBuilder("GIRL_HEAD")
fh.sphere(M["skin_girl"], (0.02, 0, 0.10), 0.145, scale=(0.98, 0.93, 1.05))
for sy in (-1, 1):
    fh.sphere(M["skin_girl"], (0.0, sy * 0.14, 0.10), 0.032)
    fh.sphere(M["teeth"], (0.145, sy * 0.052, 0.14), 0.027, scale=(1.0, 0.9, 1.0), u=12, v=8)
    fh.sphere(M["pupil"], (0.166, sy * 0.052, 0.14), 0.012, u=10, v=6)
    fh.cube(M["hair_girl"], (0.015, 0.055, 0.011), (0.155, sy * 0.055, 0.178), rot=(sy * 0.18, 0, 0))
fh.sphere(M["skin_girl"], (0.17, 0, 0.08), 0.03, scale=(1.2, 0.8, 0.85))
fh.sphere(M["hair_girl"], (-0.02, 0, 0.15), 0.155, scale=(0.98, 1.0, 0.92))
fh.cube(M["hair_girl"], (0.05, 0.24, 0.06), (0.12, 0, 0.22), rot=(0, 0.25, 0))
for sy in (-1, 1):
    fh.sphere(M["hair_girl"], (-0.02, sy * 0.13, 0.07), 0.06, scale=(0.8, 0.6, 1.6))
fh.finish(COL_CHAR, "GIRL_HEAD", parent=GIRL_HEAD_CTRL)

# girl mouth (scaled for the scream)
mb = MeshBuilder("GIRL_MOUTH")
mb.sphere(M["mouth"], (0, 0, 0), 1.0, scale=(0.012, 0.042, 0.018), u=12, v=8)
GIRL_MOUTH = mb.finish(COL_CHAR, "GIRL_MOUTH", parent=GIRL_HEAD_CTRL, loc=(0.166, 0, 0.035))

# ponytail (relative to GIRL_HAIR_CTRL)
hb = MeshBuilder("GIRL_HAIR")
hp = [(0, 0, 0), (-0.10, 0, 0.0), (-0.22, 0, -0.06), (-0.30, 0, -0.16), (-0.32, 0, -0.28)]
hr = [0.09, 0.085, 0.07, 0.05, 0.02]
for i in range(4):
    hb.cone(M["hair_girl"], hp[i], hp[i + 1], hr[i], hr[i + 1], 10)
    hb.sphere(M["hair_girl"], hp[i + 1], hr[i + 1] * 1.05)
hb.cone(M["scarf"], (-0.03, 0, 0), (0.01, 0, 0), 0.075, 0.075, 10)
hb.finish(COL_CHAR, "GIRL_HAIR", parent=GIRL_HAIR_CTRL)

# scarf (relative to GIRL_SCARF_CTRL)
sb = MeshBuilder("GIRL_SCARF")
sb.torus(M["scarf"], (0, 0, 0.0), 0.095, 0.03, mseg=18, nseg=8)
for sy in (-1, 1):
    pts = [(-0.04, sy * 0.04, 0.0), (-0.16, sy * 0.06, 0.03), (-0.30, sy * 0.08, -0.02), (-0.44, sy * 0.10, -0.08)]
    sb.ribbon(M["scarf"], pts, [0.04, 0.05, 0.045, 0.015])
sb.finish(COL_CHAR, "GIRL_SCARF", parent=GIRL_SCARF_CTRL)

# markers for framing / camera targets
M_GUY_HEAD = empty("M_GUY_HEAD", GUY_HEAD_CTRL, (REG["GUY_HEAD_CTRL"][0] + 0.02, REG["GUY_HEAD_CTRL"][1], REG["GUY_HEAD_CTRL"][2] + 0.10), COL_GUIDE, 0.1)
M_GIRL_HEAD = empty("M_GIRL_HEAD", GIRL_HEAD_CTRL, (REG["GIRL_HEAD_CTRL"][0] + 0.02, REG["GIRL_HEAD_CTRL"][1], REG["GIRL_HEAD_CTRL"][2] + 0.10), COL_GUIDE, 0.1)

print("CHAR_BUILD_OK objects:", len(bpy.data.objects))

# ============================================================
#  ALLOSAURUS (built at origin, facing +X)
# ============================================================
D_ROOT = empty("DINO_ROOT", None, (0, 0, 0), COL_DINO, 0.6)
D_HIPS = empty("DINO_HIPS", D_ROOT, (0, 0, 1.95), COL_DINO, 0.35)
D_N1 = empty("DINO_NECK1_CTRL", D_HIPS, (1.55, 0, 2.20), COL_DINO, 0.16)
D_N2 = empty("DINO_NECK2_CTRL", D_N1, (2.15, 0, 2.62), COL_DINO, 0.16)
D_HEAD = empty("DINO_HEAD_CTRL", D_N2, (2.75, 0, 2.95), COL_DINO, 0.18)
D_JAW = empty("DINO_JAW_CTRL", D_HEAD, (2.90, 0, 2.93), COL_DINO, 0.14)

T_POS = [(-1.25, 0, 1.98), (-1.95, 0, 1.96), (-2.62, 0, 1.93), (-3.25, 0, 1.88),
         (-3.82, 0, 1.82), (-4.35, 0, 1.75), (-4.85, 0, 1.68)]
T_R = [0.40, 0.34, 0.28, 0.22, 0.16, 0.10, 0.03]
T_NAMES = ["DINO_TAIL1_CTRL", "DINO_TAIL2_CTRL", "DINO_TAIL3_CTRL",
           "DINO_TAIL4_CTRL", "DINO_TAIL5_CTRL", "DINO_TAIL6_CTRL", "DINO_TAIL_TIP"]
T_OBJ = []
for i, nm in enumerate(T_NAMES):
    par = D_HIPS if i == 0 else T_OBJ[i - 1]
    T_OBJ.append(empty(nm, par, T_POS[i], COL_DINO, 0.12))
D_TAIL_TIP = T_OBJ[-1]

# ---- body (relative to D_HIPS at z=1.95) ----
db = MeshBuilder("DINO_BODY")
db.sphere(M["dino_skin"], (0.25, 0, 0.07), 1.0, scale=(1.45, 0.68, 0.72))
db.sphere(M["dino_skin"], (1.25, 0, 0.15), 1.0, scale=(0.70, 0.62, 0.68))
db.sphere(M["dino_skin"], (-1.00, 0, 0.03), 1.0, scale=(0.60, 0.58, 0.60))
db.sphere(M["dino_belly"], (0.40, 0, -0.33), 1.0, scale=(1.25, 0.52, 0.32))
db.sphere(M["dino_skin"], (1.55, 0, 0.25), 0.34)
db.sphere(M["dino_skin"], (-1.25, 0, 0.03), 0.40)
for sy in (-1, 1):
    db.sphere(M["dino_skin"], (1.45, sy * 0.58, 0.20), 0.16)
    db.sphere(M["dino_skin"], (0.05, sy * 0.72, -0.07), 0.34)
for k in range(9):
    x = lerp(-1.0, 1.55, k / 8)
    db.cone(M["dino_dark"], (x, 0, 0.70), (x, 0, 0.87), 0.06, 0.006, 6)
db.finish(COL_DINO, "DINO_BODY", parent=D_HIPS)

# ---- neck ----
n1 = MeshBuilder("DINO_NECK1")
n1.cone(M["dino_skin"], (0, 0, 0), (0.60, 0, 0.42), 0.34, 0.27, 12)
n1.sphere(M["dino_skin"], (0, 0, 0), 0.33)
n1.finish(COL_DINO, "DINO_NECK1", parent=D_N1)
n2 = MeshBuilder("DINO_NECK2")
n2.cone(M["dino_skin"], (0, 0, 0), (0.60, 0, 0.33), 0.27, 0.21, 12)
n2.sphere(M["dino_skin"], (0, 0, 0), 0.26)
n2.finish(COL_DINO, "DINO_NECK2", parent=D_N2)

# ---- head (relative to D_HEAD) ----
hd = MeshBuilder("DINO_HEAD")
hd.sphere(M["dino_skin"], (0.22, 0, 0.16), 1.0, scale=(0.32, 0.25, 0.24))
hd.box8(M["dino_skin"], [
    (0.30, -0.20, 0.05), (0.30, 0.20, 0.05), (0.30, 0.20, 0.30), (0.30, -0.20, 0.30),
    (1.05, -0.09, 0.10), (1.05, 0.09, 0.10), (1.05, 0.09, 0.22), (1.05, -0.09, 0.22)])
for sy in (-1, 1):
    hd.sphere(M["eye"], (0.34, sy * 0.215, 0.18), 0.055, u=14, v=8)
    hd.sphere(M["pupil"], (0.365, sy * 0.258, 0.18), 0.028, u=12, v=8)
    hd.cone(M["dino_crest"], (0.30, sy * 0.19, 0.28), (0.20, sy * 0.23, 0.42), 0.055, 0.008, 7)
    hd.sphere(M["dino_dark"], (0.98, sy * 0.055, 0.16), 0.018)
    for k in range(5):
        u = k / 4
        x = lerp(0.45, 0.95, u)
        y = sy * lerp(0.15, 0.085, u)
        zb = lerp(0.05, 0.10, (x - 0.30) / 0.75) + 0.005
        hd.cone(M["teeth"], (x, y, zb), (x, y, zb - 0.10), 0.026, 0.004, 6)
hd.finish(COL_DINO, "DINO_HEAD", parent=D_HEAD)

# ---- jaw (relative to D_JAW) ----
jw = MeshBuilder("DINO_JAW")
jw.box8(M["dino_skin"], [
    (0, -0.18, -0.08), (0, 0.18, -0.08), (0, 0.18, 0.03), (0, -0.18, 0.03),
    (0.82, -0.08, -0.02), (0.82, 0.08, -0.02), (0.82, 0.08, 0.04), (0.82, -0.08, 0.04)])
jw.sphere(M["tongue"], (0.35, 0, -0.005), 1.0, scale=(0.30, 0.085, 0.025))
for sy in (-1, 1):
    for k in range(4):
        u = k / 3
        x = lerp(0.35, 0.72, u)
        y = sy * lerp(0.13, 0.085, u)
        jw.cone(M["teeth"], (x, y, 0.03), (x, y, 0.12), 0.024, 0.004, 6)
jw.sphere(M["dino_skin"], (0, 0, 0), 0.13)
jw.finish(COL_DINO, "DINO_JAW", parent=D_JAW)

# ---- tail segments ----
for i in range(6):
    tb = MeshBuilder(f"DINO_TAIL{i+1}")
    p0, p1 = Vector(T_POS[i]), Vector(T_POS[i + 1])
    tb.cone(M["dino_skin"], (0, 0, 0), p1 - p0, T_R[i], T_R[i + 1], 12)
    tb.sphere(M["dino_skin"], (0, 0, 0), T_R[i] * 1.02)
    if i == 5:
        tb.sphere(M["dino_skin"], p1 - p0, 0.035)
    tb.finish(COL_DINO, f"DINO_TAIL{i+1}", parent=T_OBJ[i])

# ---- legs ----
LEG = {}
for side, sy in (("L", 1), ("R", -1)):
    hip = (0.05, sy * 0.72, 1.88)
    knee = (0.50, sy * 0.78, 1.12)
    ankle = (0.20, sy * 0.80, 0.42)
    e_hip = empty(f"DINO_HIP_{side}", D_HIPS, hip, COL_DINO, 0.2)
    e_knee = empty(f"DINO_KNEE_{side}", e_hip, knee, COL_DINO, 0.16)
    e_ankle = empty(f"DINO_ANKLE_{side}", e_knee, ankle, COL_DINO, 0.12)
    LEG[side] = (e_hip, e_knee, e_ankle)
    th = MeshBuilder(f"DINO_THIGH_{side}")
    th.cone(M["dino_skin"], (0, 0, 0), Vector(knee) - Vector(hip), 0.36, 0.25, 12)
    th.sphere(M["dino_skin"], (0, 0, 0), 0.36)
    th.finish(COL_DINO, f"DINO_THIGH_{side}", parent=e_hip)
    sh = MeshBuilder(f"DINO_SHIN_{side}")
    sh.cone(M["dino_skin"], (0, 0, 0), Vector(ankle) - Vector(knee), 0.24, 0.13, 12)
    sh.sphere(M["dino_skin"], (0, 0, 0), 0.24)
    sh.finish(COL_DINO, f"DINO_SHIN_{side}", parent=e_knee)
    ft = MeshBuilder(f"DINO_FOOT_{side}")
    ft.sphere(M["dino_skin"], (0.0, 0, -0.28), 0.11)
    ft.cube(M["dino_skin"], (0.55, 0.26, 0.12), (0.25, 0, -0.30), smooth=True)
    for dy in (-0.09, 0.0, 0.09):
        ft.cone(M["dino_skin"], (0.48, dy, -0.31), (0.68, dy * 1.25, -0.35), 0.055, 0.03, 8)
        ft.cone(M["claw"], (0.68, dy * 1.25, -0.35), (0.82, dy * 1.4, -0.375), 0.03, 0.005, 7)
    ft.finish(COL_DINO, f"DINO_FOOT_{side}", parent=e_ankle)

# ---- arms ----
for side, sy in (("L", 1), ("R", -1)):
    shoulder = (1.45, sy * 0.58, 2.15)
    elbow = (1.75, sy * 0.66, 1.85)
    hand = (1.98, sy * 0.70, 1.78)
    e_sh = empty(f"DINO_SHOULDER_{side}", D_HIPS, shoulder, COL_DINO, 0.12)
    e_el = empty(f"DINO_ELBOW_{side}", e_sh, elbow, COL_DINO, 0.1)
    ua = MeshBuilder(f"DINO_UPPERARM_{side}")
    ua.cone(M["dino_skin"], (0, 0, 0), Vector(elbow) - Vector(shoulder), 0.12, 0.09, 10)
    ua.sphere(M["dino_skin"], (0, 0, 0), 0.12)
    ua.finish(COL_DINO, f"DINO_UPPERARM_{side}", parent=e_sh)
    fa = MeshBuilder(f"DINO_FOREARM_{side}")
    fa.cone(M["dino_skin"], (0, 0, 0), Vector(hand) - Vector(elbow), 0.09, 0.07, 10)
    fa.sphere(M["dino_skin"], (0, 0, 0), 0.09)
    fa.sphere(M["dino_skin"], Vector(hand) - Vector(elbow), 0.075)
    for dy in (-0.04, 0.04):
        p0 = Vector(hand) - Vector(elbow) + Vector((0.02, dy, 0))
        fa.cone(M["claw"], p0, p0 + Vector((0.13, dy * 1.5, -0.06)), 0.025, 0.004, 6)
    fa.finish(COL_DINO, f"DINO_FOREARM_{side}", parent=e_el)

# ---- markers ----
M_JEEP_CENTER = empty("M_JEEP_CENTER", JEEP_CHASSIS, (0, 0, 0.9), COL_GUIDE, 0.12)
M_JEEP_REAR = empty("M_JEEP_REAR", JEEP_CHASSIS, (-2.15, 0, 1.1), COL_GUIDE, 0.12)
M_JEEP_FRONT = empty("M_JEEP_FRONT", JEEP_CHASSIS, (2.2, 0, 0.9), COL_GUIDE, 0.12)
M_DINO_HIPS = empty("M_DINO_HIPS", D_HIPS, REG["DINO_HIPS"], COL_GUIDE, 0.12)
M_DINO_HEAD = empty("M_DINO_HEAD", D_HEAD, (REG["DINO_HEAD_CTRL"][0] + 0.20, 0, REG["DINO_HEAD_CTRL"][2] + 0.15), COL_GUIDE, 0.12)
M_DINO_SNOUT = empty("M_DINO_SNOUT", D_HEAD, (REG["DINO_HEAD_CTRL"][0] + 1.05, 0, REG["DINO_HEAD_CTRL"][2] + 0.12), COL_GUIDE, 0.12)
M_DINO_TAIL = empty("M_DINO_TAIL", D_TAIL_TIP, REG["DINO_TAIL_TIP"], COL_GUIDE, 0.12)

print("DINO_BUILD_OK objects:", len(bpy.data.objects))

# ============================================================
#  ANIMATION (baked dense linear keys, every frame)
# ============================================================
VL = bpy.context.view_layer
WHEEL_R = 0.455
STRIDE = 22.0          # dino run cycle, frames
LUNGE_SURGE = 0.55     # forward body surge at full lunge (m)
ANKLE_GROUND = 0.40    # target world z for the lowest ankle (foot sole ~ ground)
D_SHOULDER = {s: bpy.data.objects[f"DINO_SHOULDER_{s}"] for s in "LR"}
D_ELBOW = {s: bpy.data.objects[f"DINO_ELBOW_{s}"] for s in "LR"}

def pose_frame(f):
    t = (f - 1) / FPS

    # ---------------- JEEP ----------------
    JEEP_ROOT.location = (jeep_x(t), jeep_y(t), 0.0)
    JEEP_ROOT.rotation_euler = (0.0, 0.0, jeep_yaw(t))
    bob = 0.030 * wobble(t * 3.1, 0.3) + 0.018 * wobble(t * 2.2, 1.1)
    JEEP_CHASSIS.location = (0.0, 0.0, bob)
    JEEP_CHASSIS.rotation_euler = (0.040 * wobble(t * 2.6, 0.0), 0.024 * wobble(t * 3.4, 1.7), 0.0)
    spin = (JEEP_SPEED * t) / WHEEL_R
    for code, sp in WHEEL_SPINS.items():
        sp.rotation_euler = (0.0, spin, 0.0)
    steer = jeep_yaw(t) * 1.9
    for code, pv in WHEEL_STEERS.items():
        pv.rotation_euler = (0.0, 0.0, steer)
    ANT_BASE.rotation_euler = (0.09 * math.sin(t * 9.1 + 0.7),
                                -0.06 + 0.13 * math.sin(t * 11.0) + 0.07 * math.sin(t * 17.3), 0.0)

    # ---------------- CHARACTERS ----------------
    g = glance(t)
    GUY_TORSO.rotation_euler = (0.035 * wobble(t * 2.3, 0.6) + 0.05 * steer,
                                0.12 + 0.04 * wobble(t * 3.0, 2.0) - 0.14 * g,
                                0.06 * steer)
    GUY_HEAD_CTRL.rotation_euler = (0.04 * g,
                                    0.03 * wobble(t * 2.7, 0.4) - 0.04 * g,
                                    1.85 * g + 0.10 * steer + 0.05 * math.sin(t * 1.3))
    lb = look_back(t)
    sc = scream(t)
    GIRL_TORSO.rotation_euler = (0.045 * wobble(t * 2.3, 2.2) + 0.14 * lb,
                                 0.08 + 0.04 * wobble(t * 3.0, 0.9) + 0.06 * lb - 0.10 * sc,
                                 0.65 * lb + 0.05 * steer)
    GIRL_HEAD_CTRL.rotation_euler = (0.10 * lb,
                                     0.03 * wobble(t * 2.9, 1.3) - 0.12 * lb - 0.06 * sc,
                                     1.25 * lb + 0.04 * math.sin(t * 1.9))
    GIRL_MOUTH.scale = (1.0, 1.0 - 0.38 * sc, 1.0 + 2.5 * sc + 0.18 * sc * math.sin(t * 31.0))
    GIRL_HAIR_CTRL.rotation_euler = (0.14 * math.sin(t * 7.7 + 0.4) + 0.06 * math.sin(t * 12.1),
                                     -0.06 + 0.15 * math.sin(t * 8.5) + 0.09 * math.sin(t * 13.1 + 1.0) - 0.25 * lb,
                                     0.12 * math.sin(t * 6.3 + 0.8) + 0.20 * lb)
    GIRL_SCARF_CTRL.rotation_euler = (0.17 * math.sin(t * 10.3) + 0.07 * math.sin(t * 15.1 + 0.5),
                                      0.06 + 0.11 * math.sin(t * 9.1 + 0.6) + 0.06 * math.sin(t * 14.3),
                                      0.13 * math.sin(t * 8.2 + 1.0))

    # ---------------- ALLOSAURUS ----------------
    ph = 2.0 * math.pi * (f - 1) / STRIDE
    wind, thr, lift = lunge_wind(t), lunge_thrust(t), lunge_lift(t)
    surge = LUNGE_SURGE * thr - 0.18 * wind
    D_ROOT.location = (jeep_x(t) - dino_gap(t) + surge, dino_y(t), 0.0)
    D_ROOT.rotation_euler = (0.0, -0.06 * wind + 0.05 * thr, dino_yaw(t))
    D_HIPS.location = (0.0, 0.0, 1.95 + 0.045 * math.sin(2 * ph + 0.6) - 0.08 * thr + 0.05 * wind)
    D_HIPS.rotation_euler = (0.045 * math.sin(ph),
                             0.045 * math.sin(ph + 0.8) + 0.07 * thr - 0.05 * wind,
                             0.06 * math.sin(ph))
    # neck / head: rear back in windup, thrust down-forward into the bite
    D_N1.rotation_euler = (0.0, -0.30 * wind + 0.22 * thr + 0.03 * math.sin(ph + 0.4), 0.04 * math.sin(0.5 * ph))
    D_N2.rotation_euler = (0.0, -0.25 * wind + 0.18 * thr + 0.03 * math.sin(ph + 0.9), 0.05 * math.sin(0.5 * ph - 0.5))
    D_HEAD.rotation_euler = (0.06 * math.sin(0.5 * ph - 0.9),
                             -0.35 * wind + 0.30 * thr + 0.03 * math.sin(ph + 1.4),
                             0.05 * math.sin(0.5 * ph - 1.0))
    D_JAW.rotation_euler = (0.0, jaw_open(t), 0.0)
    # legs
    for side, off in (("L", 0.0), ("R", math.pi)):
        p = ph + off
        e_hip, e_knee, e_ankle = LEG[side]
        th = -0.40 * math.cos(p) - 0.05
        kn = 0.08 + 0.42 * max(0.0, math.sin(p)) + 1.15 * max(0.0, -math.sin(p))
        fp = 0.40 * max(0.0, math.sin(p - 0.3)) * max(0.0, -math.cos(p))
        e_hip.rotation_euler = (0.0, th, 0.0)
        e_knee.rotation_euler = (0.0, kn, 0.0)
        e_ankle.rotation_euler = (0.0, -(th + kn) + fp, 0.0)
    # arms
    for side, off in (("L", 0.0), ("R", math.pi)):
        D_SHOULDER[side].rotation_euler = (0.0, 0.22 * math.sin(ph + 0.7 + off) - 0.25 * thr, 0.0)
        D_ELBOW[side].rotation_euler = (0.0, 0.25 * max(0.0, math.sin(ph + 1.2 + off)) + 0.35 * thr, 0.0)
    # tail wave
    for i in range(6):
        a = 0.05 + 0.022 * i
        lag = 0.55 * i
        T_OBJ[i].rotation_euler = (0.0,
                                   0.030 + a * 0.8 * math.sin(ph - lag) + 0.035 * (1.0 + 0.12 * i) * thr,
                                   a * 1.6 * math.sin(0.5 * ph - lag))
    # ground contact: lowest ankle pinned to ANKLE_GROUND
    VL.update()
    az = min(LEG["L"][2].matrix_world.translation.z, LEG["R"][2].matrix_world.translation.z)
    D_ROOT.location.z = ANKLE_GROUND - az + lift
    VL.update()

ANIM_ROT = ([JEEP_ROOT, JEEP_CHASSIS, ANT_BASE, GUY_TORSO, GUY_HEAD_CTRL, GIRL_TORSO,
             GIRL_HEAD_CTRL, GIRL_HAIR_CTRL, GIRL_SCARF_CTRL, D_ROOT, D_HIPS, D_N1, D_N2, D_HEAD, D_JAW]
            + list(WHEEL_SPINS.values()) + list(WHEEL_STEERS.values())
            + [LEG["L"][0], LEG["L"][1], LEG["L"][2], LEG["R"][0], LEG["R"][1], LEG["R"][2]]
            + T_OBJ[:6] + list(D_SHOULDER.values()) + list(D_ELBOW.values()))
ANIM_LOC = [JEEP_ROOT, JEEP_CHASSIS, D_ROOT, D_HIPS]

print("Baking animation...")
for f in range(F_START, F_END + 1):
    pose_frame(f)
    for ob in ANIM_ROT:
        ob.keyframe_insert("rotation_euler", frame=f)
    for ob in ANIM_LOC:
        ob.keyframe_insert("location", frame=f)
    GIRL_MOUTH.keyframe_insert("scale", frame=f)
print("ANIM_OK keyed objects:", len(ANIM_ROT) + 1)

# ============================================================
#  CAMERAS / LIGHTS / WORLD
# ============================================================
SHOT1_END, SHOT2_END = 60, 126

def mk(name):
    return bpy.data.objects[name].matrix_world.translation.copy()

def cam1_pose(t, f):
    """Shot 1 (f1-60): aerial top-down-ish tracking, 45 mm. Slow descent + push-in."""
    u = clamp((f - 1) / float(SHOT1_END - 1), 0.0, 1.0)
    jc, dh = mk("M_JEEP_CENTER"), mk("M_DINO_HIPS")
    target = 0.38 * jc + 0.62 * dh + Vector((-0.5, 0.2, 0.0))
    off = Vector((lerp(-7.0, -4.6, u), lerp(-8.6, -6.8, u), lerp(29.0, 23.5, u)))
    return target + off, target, lerp(-0.05, 0.03, u)

def cam2_pose(t, f):
    """Shot 2 (f61-126): low chase cam behind-left of the jeep, 26 mm. The dino's left flank, neck and
    whipping tail fill the foreground while the girl twists round and looks back at it."""
    u = clamp((f - 61) / float(SHOT2_END - 61), 0.0, 1.0)
    jc, dhd, dsn = mk("M_JEEP_CENTER"), mk("M_DINO_HEAD"), mk("M_DINO_SNOUT")
    jx = jeep_x(t)
    pos = Vector((jx - lerp(12.2, 11.0, u), lerp(3.6, 4.2, u), lerp(3.9, 3.4, u)))
    target = 0.44 * dhd + 0.46 * jc + 0.10 * dsn + Vector((0.3, -0.1, -0.1))
    # hand-held rumble
    pos += Vector((0.03 * math.sin(t * 29.0), 0.03 * math.sin(t * 23.0 + 1.0), 0.035 * math.sin(t * 31.0 + 2.0)))
    target += Vector((0.0, 0.05 * math.sin(t * 19.0 + 0.3), 0.05 * math.sin(t * 17.0 + 1.1)))
    return pos, target, 0.02 * math.sin(t * 1.4)

def cam3_pose(t, f):
    """Shot 3 (f127-192): low front 3/4 hero angle, 30 mm, camera ahead-left of the jeep."""
    u = clamp((f - 127) / float(F_END - 127), 0.0, 1.0)
    jc, dhd = mk("M_JEEP_CENTER"), mk("M_DINO_HEAD")
    jx, jy = jeep_x(t), jeep_y(t)
    pos = Vector((jx + lerp(8.2, 7.0, u), jy + lerp(3.9, 3.2, u), lerp(1.55, 2.15, u)))
    target = 0.58 * jc + 0.42 * dhd + Vector((0.0, 0.0, 0.15))
    # impact shake once the lunge lands
    sh = smoothstep(7.25, 7.55, t)
    pos += Vector((0.035 * math.sin(t * 47.0), 0.030 * math.sin(t * 53.0 + 1.0), 0.040 * math.sin(t * 41.0 + 2.0))) * sh
    target += Vector((0.0, 0.06 * math.sin(t * 43.0 + 0.4), 0.07 * math.sin(t * 39.0 + 1.3))) * sh
    return pos, target, 0.0

CAM_DEFS = [("CAM_01_AERIAL", 45.0, cam1_pose, 1, SHOT1_END),
            ("CAM_02_CHASE", 26.0, cam2_pose, SHOT1_END + 1, SHOT2_END),
            ("CAM_03_HERO_LUNGE", 30.0, cam3_pose, SHOT2_END + 1, F_END)]
CAMS = []
for cname, lens, fn, f0, f1 in CAM_DEFS:
    cd = bpy.data.cameras.new(cname)
    cd.lens = lens
    cd.sensor_width = 36.0
    cd.clip_start = 0.1
    cd.clip_end = 300.0
    co = bpy.data.objects.new(cname, cd)
    COL_CAM.objects.link(co)
    co.rotation_mode = 'QUATERNION'
    CAMS.append(co)

print("Baking cameras...")
for (cname, lens, fn, f0, f1), co in zip(CAM_DEFS, CAMS):
    prev_q = None
    for f in range(f0, f1 + 1):
        SC.frame_set(f)
        t = (f - 1) / FPS
        pos, target, roll = fn(t, f)
        q = (target - pos).to_track_quat('-Z', 'Y')
        if roll:
            q = q @ Quaternion((0.0, 0.0, 1.0), roll)
        if prev_q is not None and q.dot(prev_q) < 0.0:
            q.negate()
        prev_q = q.copy()
        co.location = pos
        co.rotation_quaternion = q
        co.keyframe_insert("location", frame=f)
        co.keyframe_insert("rotation_quaternion", frame=f)
print("CAMERA_OK")

# ---------------- timeline markers ----------------
for m in list(SC.timeline_markers):
    SC.timeline_markers.delete(m)
m1 = SC.timeline_markers.new("SHOT 1 - AERIAL (f1-60)", frame=1); m1.camera = CAMS[0]
m2 = SC.timeline_markers.new("SHOT 2 - CHASE (f61-126)", frame=61); m2.camera = CAMS[1]
m3 = SC.timeline_markers.new("SHOT 3 - LUNGE (f127-192)", frame=127); m3.camera = CAMS[2]
m4 = SC.timeline_markers.new("JAW SNAP", frame=186)

# ---------------- lights ----------------
sun_d = bpy.data.lights.new("SUN_KEY", 'SUN')
sun_d.energy = 4.2
sun_d.color = (1.0, 0.93, 0.80)
sun_d.angle = math.radians(2.5)
sun_o = bpy.data.objects.new("SUN_KEY", sun_d)
COL_LIGHT.objects.link(sun_o)
sun_o.rotation_euler = (math.radians(55.0), 0.0, math.radians(-45.0))

fill_d = bpy.data.lights.new("SUN_FILL", 'SUN')
fill_d.energy = 0.9
fill_d.color = (0.62, 0.78, 1.0)
fill_d.angle = math.radians(12.0)
fill_d.use_shadow = False
fill_o = bpy.data.objects.new("SUN_FILL", fill_d)
COL_LIGHT.objects.link(fill_o)
fill_o.rotation_euler = (math.radians(62.0), 0.0, math.radians(135.0))

rim_d = bpy.data.lights.new("SUN_RIM", 'SUN')
rim_d.energy = 1.2
rim_d.color = (1.0, 0.86, 0.62)
rim_d.angle = math.radians(6.0)
rim_d.use_shadow = False
rim_o = bpy.data.objects.new("SUN_RIM", rim_d)
COL_LIGHT.objects.link(rim_o)
rim_o.rotation_euler = (math.radians(72.0), 0.0, math.radians(20.0))

world = bpy.data.worlds.new("WORLD_JUNGLE_DAY")
world.use_nodes = True
bg = world.node_tree.nodes.get("Background")
if bg is not None:
    bg.inputs[0].default_value = (0.36, 0.60, 0.95, 1.0)
    bg.inputs[1].default_value = 0.85
SC.world = world

# ---------------- guide text + metadata ----------------
README = """JUNGLE JEEP CHASE / ALLOSAURUS — 8 second animatic guide
=========================================================
24 fps | frames 1-192 | 3 shots | open-top jeep | lush daytime jungle | guy + girl | allosaurus

HOW TO USE
- Scrub the timeline. Camera switching is bound to timeline markers (press Numpad 0 in the 3D view
  to look through the active shot camera, or enable View > Cameras > Active Camera).
- Everything is baked to dense linear keys on plain empties (no rigs, no constraints, no drivers),
  so any DCC / video generator can read the motion directly.
- Guide empties (collection GUIDE, hidden from render) mark key world positions:
  M_JEEP_CENTER / M_JEEP_FRONT / M_JEEP_REAR, M_GUY_HEAD, M_GIRL_HEAD,
  M_DINO_HIPS / M_DINO_HEAD / M_DINO_SNOUT / M_DINO_TAIL.

SHOT LIST
1) f1-60    SHOT 1 - AERIAL      CAM_01_AERIAL (45 mm)       High aerial tracking, slow descent + push-in.
   The road runs along +X. Jeep leads (right of frame), allosaurus pounds after it through the
   canopy corridor (left of frame), tail sweeping across the lower left. Establishes the whole
   chase geography.
   Beats: dino test-roars at f66-79 (t~2.7-3.3s) — jaws gape, girl starts to turn her head.
2) f61-126  SHOT 2 - CHASE       CAM_02_CHASE (26 mm)        Low hand-held chase camera riding just
   behind and to the left of the jeep, above the allosaurus' left flank, looking past its neck
   and whipping tail at the jeep. The girl is on the jeep's left, so her face is visible as she
   twists round in her seat.
   Beats: girl twists fully round, hand on the roll bar, ponytail and scarf whipping
   (look-back peaks f86-125, t~3.6-5.2s). Dino snaps twice: f66-79 and f101-115. Gap closes
   from ~9.3 m to ~8.3 m over this shot. The tail streams past the camera's right side.
3) f127-192 SHOT 3 - LUNGE       CAM_03_HERO_LUNGE (30 mm)   Low front 3/4 hero angle from ahead-left
   of the jeep, jeep driving toward camera, allosaurus filling the background behind it.
   Beats: girl screams forward (mouth opens from f145, t~6.0s); guy glances back over his shoulder
   (f152-174); dino rears back, jaws wide (windup t~6.2-6.95s, f150-167); then lunges — neck and
   skull drive down and forward, jaws snap shut right behind the spare tyre at f186 (JAW SNAP
   marker, t~7.72s), camera shakes on the impact. Gap at the snap ~6.95 m; the snout comes within
   roughly a metre of the jeep's tailgate and does not touch it.

CONTINUITY NOTES
- Jeep speed 4.6 m/s, gentle lane weave (lateral +/-0.16 m, period ~3.1 s). Right-hand drive:
  guy at y=-0.45 (driver, cap, sunglasses), girl at y=+0.45 (left, ponytail, scarf).
- Allosaurus runs a 22-frame stride, body yawed slightly toward the jeep, tail counter-swaying.
  The lowest foot is pinned to the road each frame; root height keys carry the run bounce.
- Sun key is warm from camera-left/front (55 deg elevation), cool sky fill, warm low rim.

FILES
- jungle_jeep_allosaurus_guide.blend : this file (guide / animatic, not a final render)
- build_scene.py                     : reproducible generator script (Blender 5.2 LTS)
- previews/                          : low-res EEVEE stills at key frames (verification only)
"""
txt = bpy.data.texts.new("README_SHOT_GUIDE")
txt.write(README)

SC["guide_fps"] = FPS
SC["guide_frames"] = "1-192"
SC["guide_duration_s"] = 8.0
SC["guide_shots"] = "S1 f1-60 CAM_01_AERIAL | S2 f61-126 CAM_02_CHASE | S3 f127-192 CAM_03_HERO_LUNGE"
SC["guide_jaw_snap_frame"] = 186
SC["guide_notes"] = "Baked empty-joint animatic. See Text datablock README_SHOT_GUIDE."

SC.camera = CAMS[0]
SC.frame_set(1)

# ============================================================
#  SAVE + DELIVER
# ============================================================
work_blend = os.path.join(WORK, BLEND_NAME)
bpy.ops.wm.save_as_mainfile(filepath=work_blend)
print("SAVED_WORK", work_blend, os.path.getsize(work_blend))
os.makedirs(DELIV, exist_ok=True)
deliv_blend = os.path.join(DELIV, BLEND_NAME)
shutil.copyfile(work_blend, deliv_blend)
print("DELIVERED", deliv_blend, os.path.getsize(deliv_blend))
shutil.copyfile(os.path.abspath(__file__), os.path.join(DELIV, "build_scene.py"))
print("SCRIPT_COPIED")
print("BUILD_COMPLETE objects:", len(bpy.data.objects))
