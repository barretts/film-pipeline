import bpy, os, sys, time
SC = bpy.context.scene
OUT = r"C:\code\jungle_chase\previews"
os.makedirs(OUT, exist_ok=True)
argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
frames = [int(a) for a in argv] if argv else [1, 30, 60, 61, 75, 90, 105, 126, 127, 145, 160, 170, 180, 186, 192]
SC.render.resolution_x, SC.render.resolution_y = 640, 360
SC.render.resolution_percentage = 100
try:
    SC.eevee.taa_render_samples = 12
except Exception as e:
    print("samples:", e)
mk = sorted([m for m in SC.timeline_markers if m.camera is not None], key=lambda m: m.frame)

def cam_for(f):
    c = None
    for m in mk:
        if m.frame <= f:
            c = m.camera
    return c

for f in frames:
    t0 = time.time()
    SC.frame_set(f)
    SC.camera = cam_for(f)
    SC.render.filepath = os.path.join(OUT, f"f{f:03d}.png")
    bpy.ops.render.render(write_still=True)
    print(f"RENDERED f{f:03d} cam={SC.camera.name} in {time.time()-t0:.1f}s")
print("PREVIEWS_DONE")
