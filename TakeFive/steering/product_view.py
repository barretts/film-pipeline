"""CPU-only stills from the very same .blend meshes used in the animated edit."""

from importlib import import_module
import json
from pathlib import Path
import sys

import bpy

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE),str(HERE.parent),str(HERE.parent/"assets"/"source")]
sys.dont_write_bytecode = True
from prop_rig import append_assets
from registry import assets
import photos


def shoot(folder):
    jobs = json.loads((folder/"views.json").read_text(encoding="utf8"))
    for group in ("tableware","stationery","keepsakes","electronics","personal","dressing","kitchen"):
        import_module(group)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = photos.studio()
    scene.render.resolution_x = scene.render.resolution_y = 512
    scene.render.image_settings.file_format = "PNG"
    sources = append_assets({entry["asset"] for entry in jobs.values()})
    for key, spec in jobs.items():
        asset = spec["asset"]
        ob = sources[asset].copy()
        ob.data = ob.data.copy()
        if spec["scale"] != [1.,1.,1.]:
            from mathutils import Matrix,Vector
            ob.data.transform(Matrix.Diagonal(Vector((*spec["scale"],1.))))
            ob.data.update()
        photos.photograph(scene,ob,assets[asset],folder/(key+".png"))
        bpy.data.objects.remove(ob,do_unlink=True)


if __name__=="__main__":
    shoot(Path(sys.argv[sys.argv.index("--")+1]).resolve())
