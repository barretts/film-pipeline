"""Build the TakeFive object library in a new folder, using Blender in background mode."""

import argparse
import base64
import hashlib
from importlib import import_module
import json
from pathlib import Path
import sys
import tempfile
import uuid

import bpy

SOURCE = Path(__file__).resolve().parent
sys.path.insert(0, str(SOURCE))
sys.dont_write_bytecode = True


def catalog_id(label):
    return str(uuid.uuid5(uuid.NAMESPACE_URL, "takefive:props:" + label))


def describe(obj, item):
    # Centimetres in the index for writers, local metres in the file for Blender.
    def cm(values):
        return [round(f * 100, 4) for f in values]

    size = cm(obj.dimensions)
    anchors = {k[7:]: cm(obj[k]) for k in obj.keys() if k.startswith("anchor_")}
    surfaces = {k[8:]: cm(obj[k]) for k in obj.keys() if k.startswith("surface_")}
    clearance = {k[10:]: round(100 * obj[k], 4) for k in obj.keys() if k.startswith("clearance_")}
    obj["tf_id"] = item.id
    obj.asset_mark()
    info = obj.asset_data
    info.catalog_id = catalog_id(item.category)
    info.author = "TakeFive"
    info.description = " × ".join(f"{round(n, 2):g}" for n in size) + " cm (W × D × H)"
    if surfaces:
        info.description += ". Supports: " + ", ".join(surfaces)
    for tag in dict.fromkeys(["TakeFive", item.category, item.id, *item.tags.split()]):
        info.tags.new(tag)
    return dict(
        id=item.id,
        name=item.name,
        category=item.category,
        tags=item.tags.split(),
        size_cm=size,
        anchors_cm=anchors,
        surfaces_cm=surfaces,
        clearance_cm=clearance,
    )


def gallery(dest, manifest, previews, scene):
    def jpeg(path):
        return base64.b64encode(path.read_bytes()).decode("ascii")

    data = dict(manifest)
    data["assets"] = [dict(a, jpeg=jpeg(previews[a["id"]])) for a in manifest["assets"]]
    encoded = json.dumps(data, separators=(",", ":")).replace("<", "\\u003c")
    template = (SOURCE / "gallery.html").read_text(encoding="utf8")
    html = template.replace("@@SCENE@@", jpeg(scene)).replace("@@DATA@@", encoded)
    (dest / "index.html").write_text(html, encoding="utf8", newline="\n")


def assemble(dest, cache):
    from registry import assets
    from model import Model
    import photos
    import showcase
    from verify import import_library

    # Each catalog registers its builders through the @category decorators.
    for group in (
        "tableware",
        "stationery",
        "keepsakes",
        "electronics",
        "personal",
        "dressing",
        "furniture",
        "kitchen",
    ):
        import_module(group)
    dest.mkdir(parents=True, exist_ok=True)
    cache.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.scene.name = "TakeFive Library"
    bpy.context.scene.unit_settings.system = "METRIC"
    sc = photos.studio()
    meta, previews = [], {}
    version = (
        (SOURCE / "photos.py").read_bytes()
        + (SOURCE / "model.py").read_bytes()
        + bpy.app.version_string.encode()
    )
    for item in assets.values():
        m = Model()
        item.build(m)
        obj = m.finish(item.name)
        if obj.name != item.name or obj.data.validate():
            raise ValueError(f"Invalid or duplicate asset {item.id}")
        meta.append(describe(obj, item))
        stamp = hashlib.sha256(
            version + repr((m.verts, m.faces, m.shaders, m.smooth, item.turn, item.elevation)).encode()
        ).hexdigest()[:20]
        icon = cache / f"{item.id}-{stamp}.jpg"
        if not icon.exists():
            photos.photograph(sc, obj, item, icon)
        with bpy.context.temp_override(id=obj):
            bpy.ops.ed.lib_id_load_custom_preview(filepath=str(icon))
        if not obj.preview or obj.preview.image_size[0] < 128:
            raise RuntimeError(f"Missing thumbnail for {item.name}")
        previews[item.id] = icon
    bpy.data.scenes.remove(sc)
    bpy.data.orphans_purge(do_recursive=True)
    # No stage, scripts or external references. Open on the Asset Browser.
    for area in bpy.context.screen.areas:
        if area.type == "VIEW_3D":
            area.ui_type = "ASSETS"
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=str(dest / "TakeFive.blend"), compress=True)
    groups = sorted({a.category for a in assets.values()})
    cats = ["# TakeFive prop catalogs", "VERSION 1", ""]
    cats.extend(f"{catalog_id(c)}:{c}:{c}" for c in groups)
    (dest / "blender_assets.cats.txt").write_text("\n".join(cats) + "\n", encoding="utf8", newline="\n")
    manifest = dict(library="TakeFive.blend", blender=bpy.app.version_string, assets=meta)
    (dest / "catalog.json").write_text(
        json.dumps(manifest, indent=2, ensure_ascii=False) + "\n", encoding="utf8", newline="\n"
    )
    objects = import_library(dest)
    from fingerprint import publish
    publish(dest, objects)
    with tempfile.TemporaryDirectory() as temp:
        illustration = Path(temp) / "desk.jpg"
        showcase.photograph(objects, illustration)
        gallery(dest, manifest, previews, illustration)
    print(f"Saved {len(meta)} assets in {len(groups)} catalogs to {dest}", flush=True)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("folder", type=Path, help="Empty directory for the new library")
    cli.add_argument("--cache", type=Path, help="Reusable thumbnail cache")
    args = cli.parse_args(sys.argv[sys.argv.index("--") + 1 :])
    dest = args.folder.resolve()
    if dest.exists() and any(dest.iterdir()):
        cli.error("Use a new folder to keep existing library edits safe.")
    with tempfile.TemporaryDirectory() as tmp:
        assemble(dest, args.cache.resolve() if args.cache else Path(tmp))
