import bpy, bmesh, math
from mathutils import Matrix, Vector

bm = bmesh.new()
r = bmesh.ops.create_cube(bm, size=1.0, matrix=Matrix.Translation((1,2,3)))
print("CUBE_VERTS", len(r['verts']), "FACES", len(bm.faces))
r = bmesh.ops.create_uvsphere(bm, u_segments=12, v_segments=6, radius=1.0, matrix=Matrix.Translation((0,0,5)))
print("SPHERE_VERTS", len(r['verts']), "FACES", len(bm.faces))
r = bmesh.ops.create_icosphere(bm, subdivisions=2, radius=1.0, matrix=Matrix.Translation((0,0,8)))
print("ICO_VERTS", len(r['verts']), "FACES", len(bm.faces))
r = bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=12, radius1=0.5, radius2=0.2, depth=2.0, matrix=Matrix.Translation((0,0,10)))
print("CONE_VERTS", len(r['verts']), "FACES", len(bm.faces))
print("SMOOTH_ATTR", hasattr(bm.faces[0], "smooth"), bm.faces[0].smooth)

me = bpy.data.meshes.new("t")
bm.to_mesh(me); bm.free()
print("POLY_SMOOTH", me.polygons[0].use_smooth)
me.update()

# quaternion look
d = Vector((0.2, -0.5, -1)).normalized()
q = d.to_track_quat('-Z','Y')
print("QUAT", tuple(round(v,3) for v in q))
print("AXIS", tuple(round(v,3) for v in (q @ Vector((0,0,-1)))))

# check material input names
m = bpy.data.materials.new("x"); m.use_nodes = True
b = m.node_tree.nodes["Principled BSDF"]
for k in ("Base Color","Roughness","Metallic","Alpha","Emission Color","Emission Strength","Transmission Weight"):
    print("IN", k, k in b.inputs)
print("BLEND_METHOD", hasattr(m, "blend_method"), getattr(m, "surface_render_method", None))
print("SHADING", hasattr(bpy.context.scene.display.shading, "color_type"))
print("EEVEE_ENGINE", 'BLENDER_EEVEE' in [i.identifier for i in bpy.types.RenderSettings.bl_rna.properties['engine'].enum_items])
