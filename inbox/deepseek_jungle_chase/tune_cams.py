import bpy, math
from mathutils import Vector, Quaternion
from bpy_extras.object_utils import world_to_camera_view

SC = bpy.context.scene
VL = bpy.context.view_layer
D = bpy.data.objects
FRAMING = ["M_JEEP_FRONT", "M_JEEP_REAR", "M_JEEP_CENTER", "M_GUY_HEAD", "M_GIRL_HEAD",
           "M_DINO_HIPS", "M_DINO_HEAD", "M_DINO_SNOUT", "M_DINO_TAIL"]
FR = list(range(1, 193))
DATA = {}
for f in FR:
    SC.frame_set(f)
    VL.update()
    DATA[f] = {n: D[n].matrix_world.translation.copy() for n in FRAMING}
    DATA[f]["JX"] = D["JEEP_ROOT"].matrix_world.translation.x
    DATA[f]["JY"] = D["JEEP_ROOT"].matrix_world.translation.y

def clamp(x, a, b): return max(a, min(b, x))
def lerp(a, b, t): return a + (b - a) * t

def test(name, lens, f0, f1, fn):
    cd = bpy.data.cameras.new("TMP"); cd.lens = lens; cd.sensor_width = 36.0; cd.clip_start = 0.1; cd.clip_end = 300
    co = bpy.data.objects.new("TMP", cd); SC.collection.objects.link(co); co.rotation_mode = 'QUATERNION'
    SC.camera = co
    uv = {n: [9, -9, 9, -9] for n in FRAMING}
    worst = None
    for f in range(f0, f1 + 1):
        t = (f - 1) / 24.0
        pos, target, roll = fn(t, f, DATA[f])
        q = (target - pos).to_track_quat('-Z', 'Y')
        if roll: q = q @ Quaternion((0, 0, 1), roll)
        co.location = pos; co.rotation_quaternion = q
        VL.update()
        for n in FRAMING:
            c = world_to_camera_view(SC, co, DATA[f][n])
            r = uv[n]
            r[0] = min(r[0], c.x); r[1] = max(r[1], c.x); r[2] = min(r[2], c.y); r[3] = max(r[3], c.y)
    print(f"== {name} ==")
    for n in FRAMING:
        r = uv[n]
        flag = "" if (r[0] >= 0.0 and r[1] <= 1.0 and r[2] >= 0.0 and r[3] <= 1.0) else "  <-- OUT"
        print(f"   {n:14s} u[{r[0]:.2f},{r[1]:.2f}] v[{r[2]:.2f},{r[3]:.2f}]{flag}")
    bpy.data.objects.remove(co, do_unlink=True)

# ---------------- shot 1 candidates (45mm) ----------------
def c1a(t, f, d):
    u = clamp((f - 1) / 59.0, 0, 1)
    target = 0.36 * d["M_JEEP_CENTER"] + 0.64 * d["M_DINO_HIPS"] + Vector((-0.6, 0.2, 0.0))
    off = Vector((lerp(-8.0, -5.4, u), lerp(-7.4, -5.8, u), lerp(28.5, 23.0, u)))
    return target + off, target, lerp(-0.05, 0.03, u)
def c1b(t, f, d):
    u = clamp((f - 1) / 59.0, 0, 1)
    target = 0.34 * d["M_JEEP_CENTER"] + 0.66 * d["M_DINO_HIPS"] + Vector((-0.9, 0.3, 0.0))
    off = Vector((lerp(-8.6, -6.0, u), lerp(-7.2, -5.6, u), lerp(30.0, 24.5, u)))
    return target + off, target, lerp(-0.05, 0.03, u)
def c1c(t, f, d):
    u = clamp((f - 1) / 59.0, 0, 1)
    target = 0.38 * d["M_JEEP_CENTER"] + 0.62 * d["M_DINO_HIPS"] + Vector((-0.5, 0.2, 0.0))
    off = Vector((lerp(-7.0, -4.6, u), lerp(-8.6, -6.8, u), lerp(29.0, 23.5, u)))
    return target + off, target, lerp(-0.05, 0.03, u)

# ---------------- shot 2 candidates (26mm) ----------------
def c2a(t, f, d):
    u = clamp((f - 61) / 65.0, 0, 1)
    pos = Vector((d["JX"] - lerp(17.4, 16.6, u), lerp(-2.9, -3.5, u), lerp(5.3, 4.6, u)))
    target = 0.50 * d["M_DINO_HEAD"] + 0.38 * d["M_JEEP_CENTER"] + 0.12 * d["M_DINO_SNOUT"] + Vector((0.2, 0.3, -0.35))
    return pos, target, 0.0
def c2b(t, f, d):
    u = clamp((f - 61) / 65.0, 0, 1)
    pos = Vector((d["JX"] - lerp(18.0, 17.0, u), lerp(-2.6, -3.3, u), lerp(5.6, 4.9, u)))
    target = 0.52 * d["M_DINO_HEAD"] + 0.36 * d["M_JEEP_CENTER"] + 0.12 * d["M_DINO_SNOUT"] + Vector((0.0, 0.4, -0.45))
    return pos, target, 0.0
def c2c(t, f, d):
    u = clamp((f - 61) / 65.0, 0, 1)
    pos = Vector((d["JX"] - lerp(17.0, 16.0, u), lerp(-3.2, -3.9, u), lerp(5.0, 4.4, u)))
    target = 0.55 * d["M_DINO_HEAD"] + 0.33 * d["M_JEEP_CENTER"] + 0.12 * d["M_DINO_SNOUT"] + Vector((0.2, 0.2, -0.3))
    return pos, target, 0.0

# ---------------- shot 2, alternative: behind-left of the jeep (sees girl's face, dino mid, jeep ahead)
def c2g(t, f, d):
    u = clamp((f - 61) / 65.0, 0, 1)
    pos = Vector((d["JX"] - lerp(12.5, 11.3, u), lerp(3.7, 4.3, u), lerp(4.0, 3.5, u)))
    target = 0.45 * d["M_DINO_HEAD"] + 0.45 * d["M_JEEP_CENTER"] + 0.10 * d["M_DINO_SNOUT"] + Vector((0.3, -0.1, -0.1))
    return pos, target, 0.0
def c2h(t, f, d):
    u = clamp((f - 61) / 65.0, 0, 1)
    pos = Vector((d["JX"] - lerp(13.2, 12.2, u), lerp(3.2, 3.9, u), lerp(4.3, 3.7, u)))
    target = 0.48 * d["M_DINO_HEAD"] + 0.42 * d["M_JEEP_CENTER"] + 0.10 * d["M_DINO_SNOUT"] + Vector((0.3, 0.0, -0.25))
    return pos, target, 0.0
def c2i(t, f, d):
    u = clamp((f - 61) / 65.0, 0, 1)
    pos = Vector((d["JX"] - lerp(11.6, 10.6, u), lerp(4.2, 4.8, u), lerp(3.6, 3.2, u)))
    target = 0.42 * d["M_DINO_HEAD"] + 0.48 * d["M_JEEP_CENTER"] + 0.10 * d["M_DINO_SNOUT"] + Vector((0.3, -0.3, 0.0))
    return pos, target, 0.0

def dist_report(name, f0, f1, fn):
    dmin = {}
    for f in range(f0, f1 + 1):
        t = (f - 1) / 24.0
        pos, target, roll = fn(t, f, DATA[f])
        for n in ("M_DINO_TAIL", "M_DINO_HIPS", "M_DINO_HEAD", "M_GIRL_HEAD", "M_JEEP_CENTER"):
            dd = (DATA[f][n] - pos).length
            if n not in dmin or dd < dmin[n][0]:
                dmin[n] = (round(dd, 2), f)
    print(f"-- {name} min camera distance:", dmin)

for nm, fn in (("S2-G", c2g), ("S2-H", c2h), ("S2-I", c2i)):
    test(nm, 26, 61, 126, fn)
    dist_report(nm, 61, 126, fn)
print("TUNE_DONE")
