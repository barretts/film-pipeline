"""Create a film's directed photographic starting frames using the installed local FLUX model."""
import argparse
from contextlib import ExitStack
import json
import os
from pathlib import Path
import shutil
import sys
import time

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from local_engine import private_engine
from media_cache import accept, saved, content_graph, cached_asset
from takefive.finishing import checksum
from takefive.production import staging
from takefive.script import digest, dump
from shot_graph import Graph, flux_still


def graph_for(name, cfg, width, height):
    g = Graph()
    model = g.add("UNETLoader", unet_name="flux-2-klein-4b-fp8.safetensors", weight_dtype="default")
    clip = g.add("CLIPLoader", clip_name="qwen_3_4b.safetensors", type="flux2", device="default")
    vae = g.add("VAELoader", vae_name="flux2-vae.safetensors")
    anchored = cfg.get("start_from_layout",False)
    if anchored:
        # The first latent fixes the output canvas. Only resize the Blender guide.
        if not cfg["references"] or not cfg["references"][0].startswith("blocking_"):
            raise ValueError(f"{name} needs a Blender frame as the first reference")
        views = [g.add("LoadImage", image=ref+".png") for ref in cfg["references"]]
        views[0] = g.add("ImageScale",image=views[0],upscale_method="lanczos",
                         width=width,height=height,crop="disabled")
    else:
        views = (g.add("LoadImage", image=ref+".png") for ref in cfg["references"])
    image = flux_still(g,model,clip,vae,views,cfg["prompt"],cfg["seed"],width,height,
                       start_from_layout=anchored)
    node = g.add("SaveImage", images=image, filename_prefix="look-"+name)
    return g.nodes, node[0]


def render(project, runtime, replacements=None):
    recipe = json.loads((project/"opening-frames.json").read_text(encoding="utf-8"))
    if replacements:
        if set(replacements)-recipe["shots"].keys():
            raise ValueError("Unknown opening frame replacement")
        recipe["shots"] = replacements
    looks = project/"looks"
    looks.mkdir(exist_ok=True)
    manifest = project/"opening-takes.json"
    receipts = json.loads(manifest.read_text(encoding="utf-8")) if manifest.exists() else {}
    pinned = project/"kept.json"
    kept = json.loads(pinned.read_text(encoding="utf8"))["images"] if pinned.exists() else {}
    jobs = HERE.parent/"work"/"opening-frames"
    jobs.mkdir(parents=True, exist_ok=True)
    runs = jobs/"runs"
    runs.mkdir(exist_ok=True)
    machine = {"python":str(runtime/"inference-env/Scripts/python.exe"),"comfy_directory":str(runtime/"comfyui")}
    with staging(jobs) as scratch:
        inputs = scratch/"input"
        inputs.mkdir()
        references = {r for shot in recipe["shots"].values() for r in shot["references"]}
        for ref in references-set(recipe["shots"]):
            shutil.copyfile(looks/(ref+".png"), inputs/(ref+".png"))
        with ExitStack() as session:
            engine = None
            for name, shot in recipe["shots"].items():
                if imported := shot.get("import_sha256"):
                    photo = looks/(name+".png")
                    if checksum(photo)!=imported:
                        raise ValueError(f"{name}: replacement photo changed")
                    receipts[name] = dict(key=imported,sha256=imported,references={},seconds=0,source="import")
                    if name in references:
                        shutil.copyfile(photo,inputs/photo.name)
                        if engine is not None:
                            shutil.copyfile(photo,engine.inputs/photo.name)
                    continue
                if name in kept:
                    photo = looks/(name+".png")
                    if checksum(photo)!=kept[name]["sha256"]:
                        raise ValueError(f"Changed locked opening for {name}")
                    receipts[name] = kept[name]
                    if name in references:
                        shutil.copyfile(photo,inputs/photo.name)
                        if engine is not None:
                            shutil.copyfile(photo,engine.inputs/photo.name)
                    continue
                width, height = shot.get("size", [recipe["width"], recipe["height"]])
                graph, output = graph_for(name, shot, width, height)
                sigs = {r:checksum(inputs/(r+".png")) for r in shot["references"]}
                key = digest("flux-content-v2",content_graph(graph,{k+".png":v for k,v in sigs.items()}))
                cache = jobs/key[:18]
                photo = looks/(name+".png")
                take = cached_asset(cache, "look", name)
                if not take:
                    legacy = saved(jobs/digest(graph,sigs)[:18],"look",name)
                    if legacy:
                        take = accept(legacy,cache,"look",name,{})
                        original = legacy.parents[2]/"cost.json"
                        if original.is_file():
                            shutil.copyfile(original,cache/"cost.json")
                started = None
                receipt = receipts.get(name,{})
                if not take and receipt.get("key")==key and photo.is_file() and checksum(photo)==receipt.get("sha256"):
                    take = photo
                if not take:
                    started = time.monotonic()
                    from takefive.allowance import job
                    correction = None
                    if replacements:
                        correction = ("transfer",name[4:]) if name.startswith("end_") else ("photo",name)
                    with job("photo",name,18,correction=correction):
                        if engine is None:
                            engine = session.enter_context(private_engine(machine,runtime/"generation-models",scratch,runs))
                        print("Generating photographic opening",name,flush=True)
                        result = engine.run(graph, {output:("look",name)})[("look",name)]
                    take = accept(result,cache,"look",name,{})
                    seconds = round(time.monotonic()-started,2)
                    dump(cache/"cost.json",{"seconds":seconds})
                if take != photo:
                    with staging(looks) as temporary:
                        staged = temporary/photo.name
                        shutil.copyfile(take,staged)
                        os.replace(staged,photo)
                if name in references:
                    shutil.copyfile(take,inputs/(name+".png"))
                    if engine is not None:
                        shutil.copyfile(take,engine.inputs/(name+".png"))
                print("Saved",photo,flush=True)
                receipts[name] = {"key":key,"sha256":checksum(photo),"references":sigs,
                                  "seconds":seconds if started is not None else 0}
                if cache.is_dir():
                    dump(cache/"graph.json",{"graph":graph,"references":sigs})
            with staging(project) as temporary:
                staged=temporary/manifest.name
                dump(staged,receipts)
                os.replace(staged,manifest)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("project", type=Path)
    parser.add_argument("--runtime",type=Path,default=HERE.parent/"runtime")
    args = parser.parse_args()
    render(args.project.resolve(), args.runtime.resolve())
