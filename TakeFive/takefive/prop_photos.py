"""One clean, revisioned Blender reference per distinct model and scale."""

import re
import os
import shutil
import subprocess

from .finishing import checksum
from .placement import model
from .production import staging
from .prop_library import catalog, family
from .screenplay import tag
from .script import binary, digest, dump, ROOT, WORK

STUDIO = ROOT/"steering"/"product_view.py"


def reference(prop, pose):
    key = pose["asset"]
    spec = model(prop,key)
    revision = pose.get("revision",spec["revision"])
    return "model_"+digest("product-view-1",key,revision,spec["scale"])[:18]


def photo(name, prop, pose):
    """Keep the same on-screen identity when only the camera, hand or support changes."""
    if not pose:
        return "prop_"+tag(name)
    return f"prop_{tag(name)}_{pose['asset']}_{digest(reference(prop,pose),prop['appearance'])[:12]}"


def description(prop, pose):
    key = pose["asset"]
    title = catalog().get(key)["name"]
    if key=="open_ring_box":
        title += ", a raised lid revealing a single diamond engagement ring"
    if len(family(key)) == 1:
        return f"{title}. {prop['appearance']}"
    # Preserve colour and material while avoiding contradictions such as "closed, open".
    text = re.sub(r"\b(?:open(?:ed)?|closed|shut|sealed|unsealed|uncut|whole|cut|face[ -](?:up|down))\b",
                  "",prop["appearance"],flags=re.I)
    return f"{title}. {' '.join(text.split())}"


def inventory(plan):
    for shot in plan["shots"]:
        for name,obj in shot.get("objects",{}).items():
            for phase in ("start","end"):
                yield name,plan["state"]["props"][name],obj[phase]


def render(project, plan):
    views = {reference(prop,pose):dict(asset=pose["asset"],scale=model(prop,pose["asset"])["scale"])
             for _,prop,pose in inventory(plan)}
    if not views:
        return
    cache = WORK/"product-views"
    cache.mkdir(parents=True,exist_ok=True)
    pending = {}
    for key,spec in views.items():
        path = cache/(key+".png")
        sha = cache/(key+".sha256")
        if not (path.is_file() and sha.is_file() and checksum(path)==sha.read_text("ascii")):
            pending[key] = spec
    if pending:
        print("Photographing",len(pending),"Blender models on CPU.",flush=True)
        with staging(cache) as tmp:
            dump(tmp/"views.json",pending)
            command = [binary("blender"),"-b","--factory-startup","--disable-autoexec","-noaudio",
                       "--python-exit-code","1","--python",str(STUDIO),"--",str(tmp)]
            result = subprocess.run(command,env=dict(os.environ,CUDA_VISIBLE_DEVICES="-1",BLENDER_USER_RESOURCES=str(tmp)),
                                    stdout=subprocess.PIPE,stderr=subprocess.STDOUT,timeout=900)
            if result.returncode:
                raise RuntimeError(result.stdout.decode(errors="replace")[-2000:])
            for key in pending:
                path = tmp/(key+".png")
                sha = tmp/(key+".sha256")
                sha.write_text(checksum(path),encoding="ascii")
                path.replace(cache/path.name)
                sha.replace(cache/sha.name)
    for key in views:
        path = cache/(key+".png")
        dest = project/"looks"/path.name
        if dest.exists() and checksum(dest)!=checksum(path):
            raise ValueError(f"Changed product view {dest}. Rebuild from the screenplay.")
        if not dest.exists():
            shutil.copyfile(path,dest)
    dump(project/"prop-views.json",dict(views=views,images={k:checksum(cache/(k+".png")) for k in views}))
