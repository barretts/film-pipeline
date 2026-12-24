import bpy, bmesh, math
from mathutils import Matrix, Vector

bm = bmesh.new()
bmesh.ops.create_cube(bm, size=1.0)
bmesh.ops.create_uvsphere(bm, u_segments=12, v_segments=6, radius=1.0)
bmesh.ops.create_icosphere(bm, subdivisions=2, radius=1.0)
bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=12, radius1=0.5, radius2=0.2, depth=2.0)
bm.faces.ensure_lookup_table()
print("SMOOTH_ATTR", hasattr(bm.faces[0], "smooth"), bm.faces[0].smooth)
bm.faces[0].smooth = True

me = bpy.data.meshes.new("t")
bm.to_mesh(me); bm.free()
print("POLY_SMOOTH", me.polygons[0].use_smooth)
me.update()

d = Vector((0.2, -0.5, -1)).normalized()
q = d.to_track_quat('-Z','Y')
print("QUAT", tuple(round(v,3) for v in q))
print("AXIS", tuple(round(v,3) for v in (q @ Vector((0,0,-1)))))

m = bpy.data.materials.new("x"); m.use_nodes = True
b = m.node_tree.nodes["Principled BSDF"]
for k in ("Base Color","Roughness","Metallic","Alpha","Emission Color","Emission Strength","Transmission Weight"):
    print("IN", k, k in b.inputs)
print("BLEND_METHOD", hasattr(m, "blend_method"), getattr(m, "surface_render_method", None))
print("EEVEE_ENGINE", 'BLENDER_EEVEE' in [i.identifier for i in bpy.types.RenderSettings.bl_rna.properties['engine'].enum_items])
print("LOOKS", [i.name for i in bpy.context.scene.view_settings.bl_rna.properties['look'].enum_items][:12])
