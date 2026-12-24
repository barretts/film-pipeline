import bpy, bmesh, math
from mathutils import Vector, Matrix, Euler

D = bpy.data.objects
SC = bpy.context.scene
CJ = bpy.data.collections.get("JEEP") or SC.collection
CC = bpy.data.collections.get("CHARACTERS") or SC.collection
CD = bpy.data.collections.get("DINO") or SC.collection

# ---------------- helpers ----------------
def mat(name, color=None, rough=None, metal=None, emit=None, estr=None):
    m = bpy.data.materials.get(name)
    if m is None:
        m = bpy.data.materials.new(name)
        m.use_nodes = True
        if color: m.diffuse_color = (color[0], color[1], color[2], 1.0)
    bs = m.node_tree.nodes.get("Principled BSDF") if m.node_tree else None
    if bs is None: return m
    if color is not None:
        bs.inputs["Base Color"].default_value = (color[0], color[1], color[2], 1.0)
        m.diffuse_color = (color[0], color[1], color[2], 1.0)
    if rough is not None: bs.inputs["Roughness"].default_value = rough
    if metal is not None: bs.inputs["Metallic"].default_value = metal
    if emit is not None: bs.inputs["Emission Color"].default_value = (emit[0], emit[1], emit[2], 1.0)
    if estr is not None: bs.inputs["Emission Strength"].default_value = estr
    return m

def striped(name, base, dark, period=0.5, duty=0.38, rough=0.8, distort=1.0, nscale=3.0):
    m = bpy.data.materials.get(name)
    if m is None:
        m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bs = nt.nodes.new("ShaderNodeBsdfPrincipled")
    nt.links.new(bs.outputs[0], out.inputs[0])
    bs.inputs["Roughness"].default_value = rough
    bs.inputs["Base Color"].default_value = (base[0], base[1], base[2], 1.0)
    tc = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(tc.outputs["Object"], sep.inputs["Vector"])
    mul = nt.nodes.new("ShaderNodeMath"); mul.operation = 'MULTIPLY'
    mul.inputs[1].default_value = 6.2831853 / period
    nt.links.new(sep.outputs["X"], mul.inputs[0])
    nz = nt.nodes.new("ShaderNodeTexNoise")
    nz.inputs["Scale"].default_value = nscale
    nt.links.new(tc.outputs["Object"], nz.inputs["Vector"])
    dm = nt.nodes.new("ShaderNodeMath"); dm.operation = 'MULTIPLY'
    dm.inputs[1].default_value = 6.0 * distort
    nt.links.new(nz.outputs[0], dm.inputs[0])
    ad = nt.nodes.new("ShaderNodeMath"); ad.operation = 'ADD'
    nt.links.new(mul.outputs[0], ad.inputs[0])
    nt.links.new(dm.outputs[0], ad.inputs[1])
    sn = nt.nodes.new("ShaderNodeMath"); sn.operation = 'SINE'
    nt.links.new(ad.outputs[0], sn.inputs[0])
    m1 = nt.nodes.new("ShaderNodeMath"); m1.operation = 'MULTIPLY'
    m1.inputs[1].default_value = 0.5
    nt.links.new(sn.outputs[0], m1.inputs[0])
    a1 = nt.nodes.new("ShaderNodeMath"); a1.operation = 'ADD'
    a1.inputs[1].default_value = 0.5
    nt.links.new(m1.outputs[0], a1.inputs[0])
    rp = nt.nodes.new("ShaderNodeValToRGB")
    cr = rp.color_ramp
    cr.interpolation = 'CONSTANT'
    cr.elements[0].position = 0.0
    cr.elements[0].color = (dark[0], dark[1], dark[2], 1.0)
    cr.elements[1].position = duty
    cr.elements[1].color = (base[0], base[1], base[2], 1.0)
    nt.links.new(a1.outputs[0], rp.inputs[0])
    nt.links.new(rp.outputs[0], bs.inputs["Base Color"])
    m.diffuse_color = (base[0], base[1], base[2], 1.0)
    return m

class MB:
    def __init__(self, name):
        self.name = name
        self.bm = bmesh.new()
        self.mats = []
    def _mi(self, m):
        if m not in self.mats: self.mats.append(m)
        return self.mats.index(m)
    def _tag(self, before, m, smooth):
        self.bm.faces.ensure_lookup_table()
        mi = self._mi(m)
        for f in self.bm.faces[before:]:
            f.material_index = mi
            f.smooth = smooth
    def cube(self, m, size, loc=(0, 0, 0), rot=(0, 0, 0), smooth=False):
        before = len(self.bm.faces)
        mtx = (Matrix.Translation(Vector(loc)) @ Euler(rot, 'XYZ').to_matrix().to_4x4()
               @ Matrix.Diagonal(Vector((size[0], size[1], size[2], 1.0))))
        bmesh.ops.create_cube(self.bm, size=1.0, matrix=mtx)
        self._tag(before, m, smooth)
    def sphere(self, m, loc, radius, scale=(1, 1, 1), rot=(0, 0, 0), u=16, v=10, smooth=True):
        before = len(self.bm.faces)
        mtx = (Matrix.Translation(Vector(loc)) @ Euler(rot, 'XYZ').to_matrix().to_4x4()
               @ Matrix.Diagonal(Vector((radius * scale[0], radius * scale[1], radius * scale[2], 1.0))))
        bmesh.ops.create_uvsphere(self.bm, u_segments=u, v_segments=v, radius=1.0, matrix=mtx)
        self._tag(before, m, smooth)
    def cone(self, m, p1, p2, r1, r2, seg=10, smooth=True, cap=True):
        p1, p2 = Vector(p1), Vector(p2)
        d = p2 - p1
        if d.length < 1e-6: return
        mtx = Matrix.Translation((p1 + p2) * 0.5) @ d.to_track_quat('Z', 'Y').to_matrix().to_4x4()
        before = len(self.bm.faces)
        bmesh.ops.create_cone(self.bm, cap_ends=cap, cap_tris=False, segments=seg,
                              radius1=r1, radius2=r2, depth=d.length, matrix=mtx)
        self._tag(before, m, smooth)
    def box8(self, m, vs, smooth=False):
        before = len(self.bm.faces)
        v = [self.bm.verts.new(p) for p in vs]
        for f in [(0, 1, 2, 3), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]:
            self.bm.faces.new([v[i] for i in f])
        self._tag(before, m, smooth)
    def finish(self, coll, name=None, parent=None):
        bmesh.ops.recalc_face_normals(self.bm, faces=self.bm.faces[:])
        me = bpy.data.meshes.new(name or self.name)
        self.bm.to_mesh(me)
        self.bm.free()
        for m in self.mats: me.materials.append(m)
        ob = bpy.data.objects.new(name or self.name, me)
        coll.objects.link(ob)
        if parent is not None: ob.parent = parent
        return ob

# ---------------- 1. palettes ----------------
mat("JEEP_ORANGE", (0.62, 0.145, 0.018), 0.42, 0.15)
TRIM = mat("JEEP_TRIM", (0.013, 0.013, 0.012), 0.45, 0.10)
mat("JEEP_METAL", (0.095, 0.062, 0.036), 0.60, 0.45)
CHROME = mat("JEEP_CHROME", (0.58, 0.58, 0.60), 0.20, 1.0)
TIRE = mat("JEEP_TIRE", (0.013, 0.012, 0.011), 0.92)
mat("JEEP_SEAT", (0.016, 0.016, 0.015), 0.58)
mat("JEEP_MUD", (0.14, 0.085, 0.045), 0.95)
AMBER = mat("JEEP_AMBER", (0.72, 0.26, 0.02), 0.25, 0.0, (1.0, 0.36, 0.03), 1.4)

mat("CHAR_SKIN_M", (0.33, 0.165, 0.078), 0.50)
mat("CHAR_SKIN_F", (0.47, 0.235, 0.115), 0.46)
mat("CHAR_HAIR_F", (0.024, 0.012, 0.008), 0.52)
SHIRT = mat("CHAR_SHIRT_M", (0.25, 0.33, 0.21), 0.85)
JACK = mat("CHAR_TOP_F", (0.47, 0.375, 0.225), 0.85)
mat("CHAR_CAP", (0.47, 0.365, 0.215), 0.85)
SCARF = mat("CHAR_SCARF", (0.40, 0.016, 0.022), 0.28)
BEARD = mat("CHAR_BEARD", (0.016, 0.012, 0.010), 0.90)

SKINF = mat("DINO_SKIN_FACE", (0.165, 0.145, 0.058), 0.75)
mat("DINO_BELLY", (0.50, 0.385, 0.195), 0.80)
DDARK = mat("DINO_DARK", (0.019, 0.030, 0.012), 0.80)
CREST = mat("DINO_CREST", (0.33, 0.055, 0.012), 0.62)
TEETH = mat("DINO_TEETH", (0.84, 0.78, 0.60), 0.42)
TONGUE = mat("DINO_TONGUE", (0.26, 0.040, 0.050), 0.55)
EYE = mat("DINO_EYE", (0.90, 0.55, 0.05), 0.30, 0.0, (0.95, 0.52, 0.03), 0.5)
PUP = mat("DINO_PUPIL", (0.005, 0.005, 0.005), 0.25)

striped("DINO_SKIN", (0.135, 0.135, 0.052), (0.019, 0.028, 0.012), period=0.52, duty=0.36)
DTAIL = striped("DINO_SKIN_TAIL", (0.135, 0.135, 0.052), (0.017, 0.026, 0.011), period=0.28, duty=0.44)

# tail geometry untouched -> only swap its material to the tighter stripe shader
for i in range(1, 7):
    ob = D.get("DINO_TAIL%d" % i)
    if ob is not None and ob.type == 'MESH':
        for j, mm in enumerate(ob.data.materials):
            if mm is not None and mm.name == "DINO_SKIN":
                ob.data.materials[j] = DTAIL

# ---------------- 2. JEEP ----------------
CHAS = D.get("JEEP_CHASSIS")
if CHAS is not None:
    b = MB("JEEP_CAGE")
    for sy in (-1, 1):
        b.cone(TRIM, (0.82, sy * 0.78, 1.84), (-0.55, sy * 0.72, 1.86), 0.045, 0.045, 10)
        b.cone(TRIM, (-0.55, sy * 0.72, 1.86), (-1.80, sy * 0.66, 1.32), 0.042, 0.042, 10)
        b.cone(TRIM, (-1.80, sy * 0.66, 1.32), (-1.86, sy * 0.66, 1.04), 0.040, 0.046, 10)
        b.sphere(TRIM, (-0.55, sy * 0.72, 1.86), 0.055, u=12, v=8)
    b.finish(CJ, "JEEP_CAGE", parent=CHAS)

    b = MB("JEEP_MARKERS")
    for sy in (-1, 1):
        b.sphere(CHROME, (2.135, sy * 0.66, 0.955), 0.068, scale=(0.35, 1.0, 1.0), u=12, v=8)
        b.sphere(AMBER, (2.158, sy * 0.66, 0.955), 0.050, u=12, v=8)
    b.finish(CJ, "JEEP_MARKERS", parent=CHAS)

    b = MB("JEEP_FLARES")
    for wx in (1.42, -1.32):
        for sy in (-1, 1):
            b.cube(TRIM, (1.14, 0.11, 0.13), (wx, sy * 1.145, 1.00))
            b.cube(TRIM, (0.20, 0.32, 0.11), (wx + 0.60, sy * 1.00, 0.955), rot=(0, 0.55, 0))
            b.cube(TRIM, (0.20, 0.32, 0.11), (wx - 0.60, sy * 1.00, 0.955), rot=(0, -0.55, 0))
    b.finish(CJ, "JEEP_FLARES", parent=CHAS)

# chunky knobby treads shared by the four rolling wheels (ride on the existing spin empties)
b = MB("JEEP_TREAD")
for i in range(22):
    a = 6.2831853 * i / 22.0
    y = 0.105 if i % 2 else -0.105
    b.cube(TIRE, (0.105, 0.195, 0.115), (math.cos(a) * 0.425, y, math.sin(a) * 0.425), rot=(0, -a, 0))
for i in range(12):
    a = 6.2831853 * i / 12.0
    for sy in (-1, 1):
        b.cube(TIRE, (0.095, 0.05, 0.10), (math.cos(a) * 0.405, sy * 0.175, math.sin(a) * 0.405), rot=(0, -a, 0))
tmp = b.finish(CJ, "JEEP_TREAD_TMP")
TDATA = tmp.data
for code in ("FL", "FR", "RL", "RR"):
    spin = D.get("JEEP_SPIN_" + code)
    if spin is None: continue
    o = bpy.data.objects.new("JEEP_TREAD_" + code, TDATA)
    CJ.objects.link(o)
    o.parent = spin
    o.location = (0.0, 0.0, 0.0)
bpy.data.objects.remove(tmp, do_unlink=True)

# spare + mount (static objects) moved to the rear right corner as in the reference
sp = D.get("JEEP_SPARE")
if sp is not None: sp.location = (-2.15, -0.45, 1.18)
sm = D.get("JEEP_SPARE_MOUNT")
if sm is not None: sm.location = (-0.03, -0.45, 0.03)

# ---------------- 3. CHARACTERS ----------------
GT = D.get("GUY_TORSO")
if GT is not None:
    b = MB("GUY_SHIRT")
    for sy in (-1, 1):
        b.cube(SHIRT, (0.13, 0.085, 0.032), (0.090, sy * 0.095, 0.585), rot=(-sy * 0.30, 0.40, sy * 0.28))
        b.cone(SHIRT, (0.005, sy * 0.215, 0.545), (0.100, sy * 0.168, 0.478), 0.080, 0.066, 10)
    for z in (0.52, 0.44, 0.36):
        xs = 0.02 + 0.21 * math.sqrt(max(0.0, 1.0 - ((z - 0.35) / 0.30) ** 2))
        b.cube(SHIRT, (0.024, 0.048, 0.095), (xs + 0.004, 0.0, z))
        b.sphere(CHROME, (xs + 0.020, 0.0, z + 0.030), 0.012, u=8, v=6)
    py, pz = 0.085, 0.415
    xs = 0.02 + 0.21 * math.sqrt(max(0.0, 1.0 - (py / 0.16) ** 2 - ((pz - 0.35) / 0.30) ** 2))
    b.cube(SHIRT, (0.032, 0.095, 0.10), (xs - 0.004, py, pz))
    b.finish(CC, "GUY_SHIRT", parent=GT)

GH = D.get("GUY_HEAD_CTRL")
if GH is not None:
    b = MB("GUY_FACE")
    b.sphere(BEARD, (0.030, 0.0, 0.022), 1.0, scale=(0.135, 0.139, 0.088), u=18, v=10)
    b.cube(BEARD, (0.024, 0.078, 0.019), (0.166, 0.0, 0.074))
    for sy in (-1, 1):
        b.cube(BEARD, (0.10, 0.020, 0.075), (0.030, sy * 0.132, 0.088))
    b.finish(CC, "GUY_FACE", parent=GH)

FTR = D.get("GIRL_TORSO")
if FTR is not None:
    b = MB("GIRL_JACKET")
    for sy in (-1, 1):
        b.cube(JACK, (0.13, 0.080, 0.032), (0.090, sy * 0.090, 0.578), rot=(-sy * 0.30, 0.40, sy * 0.28))
        b.cube(JACK, (0.030, 0.095, 0.20), (0.186, sy * 0.075, 0.455), rot=(sy * 0.10, -0.06, 0.0))
        py = sy * 0.075
        pz = 0.415
        xs = 0.02 + 0.20 * math.sqrt(max(0.0, 1.0 - (py / 0.15) ** 2 - ((pz - 0.35) / 0.29) ** 2))
        b.cube(JACK, (0.032, 0.095, 0.10), (xs - 0.004, py, pz))
        b.sphere(CHROME, (xs + 0.016, py, pz + 0.032), 0.012, u=8, v=6)
    b.cone(JACK, (0.005, 0.198, 0.545), (-0.028, 0.222, 0.618), 0.076, 0.064, 10)
    b.cone(JACK, (0.005, -0.198, 0.545), (0.092, -0.222, 0.455), 0.076, 0.064, 10)
    b.finish(CC, "GIRL_JACKET", parent=FTR)

FS = D.get("GIRL_SCARF_CTRL")
if FS is not None:
    b = MB("GIRL_SCARF_KNOT")
    b.sphere(SCARF, (0.150, 0.0, -0.020), 1.0, scale=(0.055, 0.062, 0.048), u=14, v=10)
    b.cube(SCARF, (0.030, 0.100, 0.24), (0.192, 0.014, -0.125), rot=(0.0, -0.35, 0.05))
    b.cube(SCARF, (0.026, 0.080, 0.16), (0.184, -0.038, -0.100), rot=(-0.08, -0.30, -0.06))
    b.finish(CC, "GIRL_SCARF_KNOT", parent=FS)

# ---------------- 4. ALLOSAURUS ----------------
DH = D.get("D_HEAD") and D.get("DINO_HEAD_CTRL")
DHEAD = D.get("DINO_HEAD_CTRL")
DJAW = D.get("DINO_JAW_CTRL")

def ztop(x):
    if x <= 0.70:
        return 0.315 + (0.250 - 0.315) * (x - 0.28) / 0.42
    return 0.250 + (0.190 - 0.250) * (x - 0.70) / 0.32

def swap_mesh(obname, mb, newname):
    ob = D.get(obname)
    new = mb.finish(CD, newname)
    if ob is None: return
    old = ob.data
    ob.data = new.data
    ob.data.name = obname + "_MESH"
    bpy.data.objects.remove(new, do_unlink=True)
    try:
        if old.users == 0: bpy.data.meshes.remove(old)
    except Exception:
        pass

# --- head (same local space as before, relative to DINO_HEAD_CTRL) ---
hb = MB("DINO_HEAD_NEW")
hb.sphere(SKINF, (0.20, 0, 0.155), 1.0, scale=(0.33, 0.265, 0.245), u=20, v=12)
hb.box8(SKINF, [(0.28, -0.205, 0.035), (0.28, 0.205, 0.035), (0.28, 0.205, 0.315), (0.28, -0.205, 0.315),
                (0.70, -0.135, 0.050), (0.70, 0.135, 0.050), (0.70, 0.135, 0.250), (0.70, -0.135, 0.250)])
hb.box8(SKINF, [(0.70, -0.135, 0.050), (0.70, 0.135, 0.050), (0.70, 0.135, 0.250), (0.70, -0.135, 0.250),
                (1.02, -0.080, 0.092), (1.02, 0.080, 0.092), (1.02, 0.080, 0.188), (1.02, -0.080, 0.188)])
hb.sphere(SKINF, (1.00, 0, 0.140), 1.0, scale=(0.075, 0.085, 0.052), u=14, v=8)
# nasal ridge + serrations climbing towards the eyes
hb.cone(CREST, (0.97, 0, 0.188), (0.40, 0, 0.300), 0.030, 0.055, 8)
for k in range(7):
    u = k / 6.0
    x = 0.97 - 0.55 * u
    zb = ztop(x) - 0.015
    h = 0.055 + 0.075 * u
    hb.cone(CREST, (x, 0, zb), (x - 0.055 - 0.020 * u, 0, zb + h), 0.036, 0.005, 7)
    hb.sphere(CREST, (x, 0, zb), 0.036)
for sy in (-1, 1):
    hb.cone(CREST, (0.31, sy * 0.185, 0.272), (0.15, sy * 0.245, 0.500), 0.072, 0.006, 8)
    hb.sphere(CREST, (0.31, sy * 0.185, 0.272), 0.070)
    hb.cone(CREST, (0.22, sy * 0.205, 0.252), (0.04, sy * 0.235, 0.415), 0.046, 0.005, 8)
    hb.cone(CREST, (0.34, sy * 0.212, 0.238), (0.24, sy * 0.248, 0.298), 0.042, 0.016, 8)
    hb.sphere(EYE, (0.335, sy * 0.220, 0.196), 0.058, u=16, v=10)
    hb.sphere(PUP, (0.357, sy * 0.252, 0.198), 0.023, u=12, v=8)
    hb.sphere(DDARK, (0.955, sy * 0.058, 0.160), 0.019, u=10, v=6)
    hb.cone(DDARK, (0.315, sy * 0.200, 0.040), (1.00, sy * 0.084, 0.086), 0.018, 0.011, 7)
    for k in range(8):
        u = k / 7.0
        x = 0.37 + 0.62 * u
        if x <= 0.70:
            t = (x - 0.28) / 0.42
            yb = 0.205 + (0.135 - 0.205) * t
            zb = 0.035 + (0.050 - 0.035) * t
        else:
            t = (x - 0.70) / 0.32
            yb = 0.135 + (0.080 - 0.135) * t
            zb = 0.050 + (0.092 - 0.050) * t
        hb.cone(TEETH, (x, sy * (yb - 0.010), zb + 0.022), (x + 0.006, sy * (yb - 0.012), zb - 0.075), 0.025, 0.004, 6)
swap_mesh("DINO_HEAD", hb, "DINO_HEAD_BUILD")

# --- jaw ---
jb = MB("DINO_JAW_NEW")
jb.sphere(SKINF, (0.0, 0, -0.020), 1.0, scale=(0.13, 0.185, 0.10), u=16, v=10)
jb.box8(SKINF, [(-0.02, -0.185, -0.095), (-0.02, 0.185, -0.095), (-0.02, 0.185, 0.050), (-0.02, -0.185, 0.050),
                (0.45, -0.115, -0.030), (0.45, 0.115, -0.030), (0.45, 0.115, 0.055), (0.45, -0.115, 0.055)])
jb.box8(SKINF, [(0.45, -0.115, -0.030), (0.45, 0.115, -0.030), (0.45, 0.115, 0.055), (0.45, -0.115, 0.055),
                (0.86, -0.075, -0.005), (0.86, 0.075, -0.005), (0.86, 0.075, 0.048), (0.86, -0.075, 0.048)])
jb.sphere(TONGUE, (0.42, 0, 0.010), 1.0, scale=(0.32, 0.080, 0.024), u=14, v=8)
for sy in (-1, 1):
    for k in range(6):
        u = k / 5.0
        x = 0.26 + 0.56 * u
        if x <= 0.45:
            yb = 0.185 + (0.115 - 0.185) * ((x + 0.02) / 0.47)
        else:
            yb = 0.115 + (0.075 - 0.115) * ((x - 0.45) / 0.41)
        jb.cone(TEETH, (x, sy * (yb - 0.008), 0.030), (x, sy * (yb - 0.010), 0.105), 0.023, 0.004, 6)
swap_mesh("DINO_JAW", jb, "DINO_JAW_BUILD")

# --- neck crest rows ---
def neck_spikes(name, parent_name, axis, r0, r1, n=4):
    par = D.get(parent_name)
    if par is None: return
    b = MB(name)
    ax = Vector(axis)
    for k in range(n):
        u = 0.22 + 0.76 * k / max(1, n - 1)
        r = r0 + (r1 - r0) * u
        p = ax * u
        base = p + Vector((0.0, 0.0, r * 0.90))
        b.cone(CREST, base, base + Vector((-0.085 - 0.030 * u, 0.0, 0.10 + 0.05 * u)), 0.050, 0.006, 7)
        b.sphere(CREST, base, 0.048)
        for sy in (-1, 1):
            q = p + Vector((0.0, sy * r * 0.70, r * 0.58))
            b.cone(CREST, q, q + Vector((-0.065, sy * r * 0.28, 0.085)), 0.040, 0.005, 7)
    b.finish(CD, name, parent=par)

neck_spikes("DINO_NECK1_CREST", "DINO_NECK1_CTRL", (0.60, 0.0, 0.42), 0.34, 0.27)
neck_spikes("DINO_NECK2_CREST", "DINO_NECK2_CTRL", (0.60, 0.0, 0.33), 0.27, 0.21)

print("PATCH_OK objects:", len(bpy.data.objects))
