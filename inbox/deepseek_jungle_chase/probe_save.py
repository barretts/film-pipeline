import bpy, os
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
sc.render.engine = 'BLENDER_EEVEE'
sc.render.resolution_x = 64
sc.render.resolution_y = 36
bpy.ops.mesh.primitive_cube_add(size=1)
camd = bpy.data.cameras.new("C"); cam = bpy.data.objects.new("C", camd)
sc.collection.objects.link(cam); cam.location = (0,-4,2); cam.rotation_euler = (1.2,0,0)
sc.camera = cam
p = r"\\localhost\C$\Users\barrett\Documents\Default Project\jungle_chase\unc_save_test.blend"
try:
    bpy.ops.wm.save_as_mainfile(filepath=p, check_existing=False)
    print("SAVE_OK", os.path.exists(p), os.path.getsize(p))
except Exception as e:
    print("SAVE_ERR", repr(e))
