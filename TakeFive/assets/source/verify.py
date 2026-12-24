"""Check the published folder by reading the catalog and importing the actual assets."""

from itertools import product
import json
from math import isfinite
from pathlib import Path
import sys

import bmesh
import bpy
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree


def require(ok, message):
    if not ok:
        raise ValueError(message)


def check_object(o, record, catalogs):
    name = o.name
    info = o.asset_data
    require(info and catalogs[info.catalog_id] == record["category"], name + " catalog")
    require({record["id"], *record["tags"]} <= {t.name for t in info.tags}, name + " tags")
    require(o.preview and min(o.preview.image_size) >= 128, name + " preview")
    require(o.get("tf_id") == record["id"], name + " ID")
    require(o.type == "MESH" and o.parent is None and o.matrix_world == Matrix.Identity(4), name + " transform")
    mesh = o.data
    require(mesh.materials and all(m and m.node_tree for m in mesh.materials), name + " materials")
    require(not mesh.validate(), name + " mesh")
    coords = [v.co for v in mesh.vertices]
    require(all(isfinite(v) for p in coords for v in p), name + " coordinates")
    lo, hi = [Vector(tuple(op(p[i] for p in coords) for i in range(3))) for op in (min, max)]
    require(abs(lo.z) < 1e-6 and (lo + hi).xy.length < 1e-5, name + " origin")
    require(((hi - lo) * 100 - Vector(record["size_cm"])).length < 0.001, name + " dimensions")
    bm = bmesh.new()
    bm.from_mesh(mesh)
    require(
        all(e.is_contiguous for e in bm.edges) and bm.calc_volume(signed=True) > 0,
        name + " normals or open edges",
    )
    for prefix, key, length in (("anchor_", "anchors_cm", 3), ("surface_", "surfaces_cm", 5)):
        props = {k[len(prefix) :]: o[k] for k in o.keys() if k.startswith(prefix)}
        require(props.keys() == record[key].keys(), name + " placement data")
        for label, values in props.items():
            cm = record[key][label]
            require(
                len(cm) == len(values) == length and all(abs(a * 100 - b) < 0.001 for a, b in zip(values, cm)),
                name + " " + label,
            )
    limits = {k[10:]: round(100 * o[k], 4) for k in o.keys() if k.startswith("clearance_")}
    require(
        limits == record["clearance_cm"] and limits.keys() <= record["surfaces_cm"].keys(),
        name + " clearance data",
    )
    if record["surfaces_cm"]:
        tree = BVHTree.FromBMesh(bm)
        for label in record["surfaces_cm"]:
            x, y, z, w, d = o["surface_" + label]
            require(w > 0 and d > 0, name + " usable area")
            clearance = limits.get(label, 100 * hi.z) / 100
            for u, v in product([i / 8 for i in range(-4, 5)], repeat=2):
                start = Vector((x + u * w, y + v * d, z + 0.002))
                hit, normal, _, dist = tree.ray_cast(start, Vector((0, 0, -1)), 0.004)
                require(
                    hit is not None and abs(dist - 0.002) < 1e-5 and normal.z > 0.999,
                    f"{name} {label} has no flat support at {tuple(start)}",
                )
                above = tree.ray_cast(start, Vector((0, 0, 1)), clearance - 0.00201)[0]
                require(above is None, f"{name} {label} obstructed above {tuple(start)}")
    bm.free()


def check_dock(handset, base):
    contact = Vector(base["anchor_dock"]) - Vector(handset["anchor_dock"])
    require(abs(contact.z - base["surface_dock"][2]) < 1e-6, handset.name + " dock height")

    def tree(o, offset):
        return BVHTree.FromPolygons(
            [v.co + offset for v in o.data.vertices], [tuple(p.vertices) for p in o.data.polygons]
        )

    fixed = tree(base, Vector())
    # Lifting a fraction clears the base. Lowering by the same amount must intersect it.
    lift = Vector((0, 0, 0.0001))
    require(not fixed.overlap(tree(handset, contact + lift)), handset.name + " cradle collision")
    require(fixed.overlap(tree(handset, contact - lift)), handset.name + " floating above cradle")


def import_library(folder):
    data = json.loads((folder / "catalog.json").read_text(encoding="utf8"))
    records = {a["name"]: a for a in data["assets"]}
    require(
        len(records) == len(data["assets"]) == len({a["id"] for a in records.values()}),
        "Duplicate ID or asset name",
    )
    cats = (folder / "blender_assets.cats.txt").read_text(encoding="utf8").splitlines()
    catalogs = {s.split(":")[0]: s.split(":")[1] for s in cats if s.count(":") == 2}
    require(
        "VERSION 1" in cats and set(catalogs.values()) == {a["category"] for a in records.values()},
        "Catalog list mismatch",
    )
    library = str(folder / data["library"])
    # Check the source before appending. Blender records the import path on local copies.
    bpy.ops.wm.open_mainfile(filepath=library, use_scripts=False, load_ui=False)
    require(
        not bpy.data.libraries and not bpy.data.texts and not bpy.utils.blend_paths(),
        "Unexpected external dependency",
    )
    require(set(bpy.data.objects.keys()) == records.keys(), "Unexpected scene objects")
    bpy.ops.wm.read_factory_settings(use_empty=True)
    with bpy.data.libraries.load(library, link=False, assets_only=True) as (src, dst):
        require(set(src.objects) == records.keys() and records, "Blender asset list mismatch")
        dst.objects = list(src.objects)
    for o in dst.objects:
        bpy.context.scene.collection.objects.link(o)
    bpy.context.view_layer.update()
    for o in dst.objects:
        require(o.library is None and o.data.library is None, o.name + " still linked")
        check_object(o, records[o.name], catalogs)
    surfaces = sum(len(r["surfaces_cm"]) for r in records.values())
    anchors = sum(len(r["anchors_cm"]) for r in records.values())
    objects = {o["tf_id"]: o for o in dst.objects}
    check_dock(objects["radio"], objects["radio_dock"])
    check_dock(objects["handset"], objects["phone_base"])
    pairs = [
        ("ring_box", "open_ring_box"),
        ("invitation", "open_invitation"),
        ("laptop", "laptop_closed"),
        ("phone_up", "phone_down"),
        ("cake", "cut_cake"),
        ("journal", "open_journal"),
    ]
    for a, b in pairs:
        for obj in (objects[a], objects[b]):
            require(abs(obj["anchor_base"][2]) < 1e-5, obj.name + " base point")
    print(
        f"Verified {len(records)} Blender assets, {len(catalogs)} catalogs, "
        f"{anchors} anchors, {surfaces} support surfaces, two docks and {len(pairs)} state pairs."
    )
    return objects


if __name__ == "__main__":
    import_library(Path(sys.argv[sys.argv.index("--") + 1]).resolve())
