import bpy, math, sys
from mathutils import Vector
from bpy_extras.object_utils import world_to_camera_view

SC = bpy.context.scene
VL = bpy.context.view_layer
print("VERIFY file:", bpy.data.filepath)
print("fps:", SC.render.fps, "frames:", SC.frame_start, SC.frame_end, "engine:", SC.render.engine)
cams = [o for o in bpy.data.objects if o.type == 'CAMERA']
print("cameras:", [(c.name, round(c.data.lens, 1)) for c in cams])
mk = sorted(SC.timeline_markers, key=lambda m: m.frame)
print("markers:", [(m.name, m.frame, m.camera.name if m.camera else None) for m in mk])

keyed = [o for o in bpy.data.objects if o.animation_data and o.animation_data.action]
print("objects total:", len(bpy.data.objects), "keyed:", len(keyed))

def cam_for(f):
    c = None
    for m in mk:
        if m.frame <= f and m.camera is not None:
            c = m.camera
    return c

D = bpy.data.objects
FRAMING = ["M_JEEP_CENTER", "M_JEEP_FRONT", "M_JEEP_REAR", "M_GUY_HEAD", "M_GIRL_HEAD",
           "M_DINO_HIPS", "M_DINO_HEAD", "M_DINO_SNOUT", "M_DINO_TAIL"]
shots = {"S1": range(1, 61), "S2": range(61, 127), "S3": range(127, 193)}
uv = {s: {n: [9, -9, 9, -9] for n in FRAMING} for s in shots}
clear_min = (9e9, None)
ankle_min = (9e9, None)
hipz = {s: [9e9, -9e9] for s in shots}
rootz = {s: [9e9, -9e9] for s in shots}
mouth = []
jaw = {}
tail_min_z = (9e9, None)
cam_cuts = []
clear_log = []
prev_cam = None
for f in range(SC.frame_start, SC.frame_end + 1):
    SC.frame_set(f)
    VL.update()
    c = cam_for(f)
    if c is None or c != SC.camera:
        pass
    if prev_cam is not None and c.name != prev_cam:
        cam_cuts.append((f, prev_cam, c.name))
    prev_cam = c.name
    s = "S1" if f <= 60 else ("S2" if f <= 126 else "S3")
    # framing: world_to_camera_view needs the scene camera set to c
    if SC.camera != c:
        SC.camera = c
    for n in FRAMING:
        p = D[n].matrix_world.translation
        co = world_to_camera_view(SC, c, p)
        r = uv[s][n]
        r[0] = min(r[0], co.x); r[1] = max(r[1], co.x); r[2] = min(r[2], co.y); r[3] = max(r[3], co.y)
    # clearance: dino snout and head vs jeep rear-most extent (spare tire at local x=-2.6)
    jr = D["JEEP_ROOT"].matrix_world
    jri = jr.inverted()
    for n in ("M_DINO_SNOUT", "M_DINO_HEAD"):
        lp = jri @ D[n].matrix_world.translation
        # jeep occupies x in [-2.62, 2.35], y in [-1.0, 1.0], z in [0.2, 2.1]
        dx = lp.x - (-2.62)
        dy = max(0.0, abs(lp.y) - 1.0)
        dz = max(0.0, max(lp.z - 2.1, 0.2 - lp.z))
        if dx > 0.0:
            dist = math.sqrt(dy * dy + dz * dz)          # beside/above the jeep footprint
        else:
            dist = -math.sqrt(dx * dx + dy * dy + dz * dz)   # behind the rear plane: gap to jeep box
        if dist < clear_min[0]:
            clear_min = (dist, (f, n, round(lp.x, 2), round(lp.y, 2), round(lp.z, 2)))
        if f in (160, 170, 178, 182, 184, 185, 186, 187, 188, 190, 192) and n == "M_DINO_SNOUT":
            clear_log.append((f, round(dist, 2), round(lp.x, 2), round(lp.z, 2)))
    az = min(D["DINO_ANKLE_L"].matrix_world.translation.z, D["DINO_ANKLE_R"].matrix_world.translation.z)
    if az < ankle_min[0]:
        ankle_min = (az, f)
    hz = D["DINO_HIPS"].matrix_world.translation.z
    rz = D["DINO_ROOT"].matrix_world.translation.z
    hipz[s][0] = min(hipz[s][0], hz); hipz[s][1] = max(hipz[s][1], hz)
    rootz[s][0] = min(rootz[s][0], rz); rootz[s][1] = max(rootz[s][1], rz)
    tz = D["M_DINO_TAIL"].matrix_world.translation.z
    if tz < tail_min_z[0]:
        tail_min_z = (tz, f)
    mouth.append((f, round(D["GIRL_MOUTH"].scale.z, 2)))
    jaw[f] = round(D["DINO_JAW_CTRL"].rotation_euler.y, 3)

print("\n--- FRAMING (u_min,u_max,v_min,v_max) per shot; 0..1 = in frame ---")
for s in shots:
    print(s)
    for n in FRAMING:
        r = uv[s][n]
        flag = "" if (r[0] >= 0.0 and r[1] <= 1.0 and r[2] >= 0.0 and r[3] <= 1.0) else "  <-- OUT"
        print(f"   {n:14s} u[{r[0]:.2f},{r[1]:.2f}] v[{r[2]:.2f},{r[3]:.2f}]{flag}")
print("\ncamera cuts:", cam_cuts)
print("min snout/head clearance to jeep box (m):", clear_min)
print("snout clearance log (frame, dist, local_x, local_z):", clear_log)
print("min ankle z:", ankle_min, " (target 0.40 + lunge lift)")
print("hips z range per shot:", {k: (round(v[0], 2), round(v[1], 2)) for k, v in hipz.items()})
print("root z range per shot:", {k: (round(v[0], 2), round(v[1], 2)) for k, v in rootz.items()})
print("tail tip min z:", tail_min_z)
print("girl mouth scale.z by frame (selected):", [m for m in mouth if m[0] in (1, 100, 126, 140, 146, 150, 160, 180, 192)])
print("jaw rot by frame:", {f: jaw[f] for f in (1, 66, 71, 77, 80, 102, 107, 113, 117, 150, 160, 167, 175, 182, 185, 186, 187, 188, 190, 192)})
print("active scene camera:", SC.camera.name, "frame:", SC.frame_current)
print("VERIFY_DONE")
