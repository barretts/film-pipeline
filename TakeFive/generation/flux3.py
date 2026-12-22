"""Last Gear: project the authored cameras into a single text direction request."""
from copy import deepcopy
import json
import re
from pathlib import Path
import shutil
import time
import urllib.request

from direct_guide import MODEL
from steering.openrouter_client import OpenRouter, save
from takefive.casting import read_json
from takefive.finishing import checksum
from takefive.production import ffmpeg
from takefive.script import ROOT, digest

SKILL = ROOT.parent/".agents/skills/takefive-flux3/SKILL.md"
UME = Path("E:/ume")


def endpoints(manifest):
    for shot in manifest["shots"]:
        yield shot["id"], shot["opening"], shot["first"], shot["label"]
        yield "end_"+shot["id"], shot["ending"], shot["last"], shot["label"]


def orientation_conflicts(text, views):
    """Check camera claims without treating a seat or tire as a camera angle."""
    conflicts = []
    for subject, view in views.items():
        side = view["camera_side"]
        if "-" not in side or subject.casefold() not in text.casefold():
            continue
        clauses = re.split(r"[.;\n]", text.lower())
        scoped = [c for c in clauses if subject.casefold() in c or
                  (len(views)==1 and re.search(r"\b(camera|view|quarter|angle|perspective)\b", c))]
        stated = {a+"-"+b for c in scoped for a,b in re.findall(
            r"\b(front|rear)[ ‐‑–-](left|right)\b(?! (?:seat|wheel|tire|door|passenger))", c)}
        if stated != {side}:
            conflicts.append(f"{subject} requires {side}, prompt states {sorted(stated)}")
    return conflicts


def direct(folder, manifest, story, args):
    recipe = read_json(args.flux3)
    path = folder/"prompts.json"
    frames = {name: dict(view=label, **pose) for name, _, pose, label in endpoints(manifest)}
    if not path.exists():
        request = dict(script=story, approved_example=recipe["example"],
                       references=dict(enumerate(["Blender layout", *recipe["references"]])),
                       endpoints=frames)
        payload = dict(model=MODEL, provider={"allow_fallbacks":False},
                       response_format={"type":"json_object"},
                       messages=[dict(role="system",content=SKILL.read_text(encoding="utf8")),
                                 dict(role="user",content=json.dumps(request))])
        save(folder/"photo-request.json", payload)
        reply = folder/"photo-response.json"
        if not reply.exists():
            if not args.direct_photos:
                raise ValueError("Review photo-request.json. Use --direct-photos for a paid request.")
            print("Directing endpoints with", MODEL, flush=True)
            with OpenRouter(args.env_file).open("/chat/completions", payload, timeout=420) as response:
                save(reply, json.load(response))
        result = read_json(reply)
        print("DeepSeek USD", result.get("usage",{}).get("cost"), flush=True)
        prompts = json.loads(result["choices"][0]["message"]["content"])
    else:
        prompts = read_json(path)
    for name in frames:
        text = prompts.get(name)
        if not isinstance(text,str) or any(f"<ref_image_{i}>" not in text for i in range(6)):
            raise ValueError(f"Review missing direction or reference tags for {name} in {path}")
        conflicts = orientation_conflicts(text, frames[name]["subject_views"])
        if conflicts:
            raise ValueError(f"{name}: {' / '.join(conflicts)}. Stopped before FLUX.")
    if not path.exists():
        save(path, prompts)
    return prompts


def api(route, body=None):
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request("http://127.0.0.1:8188/"+route, data, {"Content-Type":"application/json"})
    with urllib.request.urlopen(req, timeout=30) as response:
        return json.loads(response.read() or b"{}")


def photographs(folder, manifest, args, assets):
    recipe = read_json(args.flux3)
    library = args.photo_library
    frozen = read_json(library/"continuity.json")["references"]
    looks = folder/"looks"
    for name in assets:
        photo = library/"looks"/(name+".png")
        if checksum(photo) != frozen[name]:
            raise ValueError(f"Changed source photograph {photo}")
        shutil.copyfile(photo, looks/photo.name)
    receipts = {}
    for name, guide, _, _ in endpoints(manifest):
        graph = deepcopy(recipe["graph"])
        graph["4"]["inputs"]["text"] = args.endpoints[name]
        graph["16"]["inputs"]["filename_prefix"] = folder.name+"/"+name
        images = [folder/guide, *[looks/(key+".png") for key in recipe["references"]]]
        for i, source in enumerate(images, 6):
            target = UME/"input"/"TakeFive"/folder.name/source.name
            target.parent.mkdir(parents=True, exist_ok=True)
            if not target.exists() or checksum(source)!=checksum(target):
                shutil.copyfile(source,target)
            graph[str(i)]["inputs"]["image"] = target.relative_to(UME/"input").as_posix()
        key = digest(graph, [checksum(p) for p in images])
        record = folder/(name+".json")
        prior = read_json(record) if record.exists() else {}
        dest = looks/(name+".png")
        if prior.get("key")==key and dest.exists() and prior.get("sha256")==checksum(dest):
            receipts[name] = prior
            continue
        if any(api("queue").values()):
            raise RuntimeError("Ume is busy. Resume this run when idle.")
        print("FLUX.3", name, flush=True)
        pid = api("prompt", {"prompt":graph})["prompt_id"]
        save(record, dict(key=key, prompt=graph, id=pid))
        while not (result := api("history/"+pid).get(pid)):
            time.sleep(4)
            if not any(job[1]==pid for jobs in api("queue").values() for job in jobs):
                result = api("history/"+pid).get(pid)
                if not result:
                    raise RuntimeError(f"Ume lost job {pid}")
                break
        if result["status"]["status_str"]!="success":
            raise RuntimeError(f"Ume failed on {name}, job {pid}")
        image = result["outputs"]["16"]["images"][0]
        shutil.copyfile(UME/"output"/image["subfolder"]/image["filename"], dest)
        receipts[name] = dict(key=key, id=pid, prompt=graph, sha256=checksum(dest))
        save(record, receipts[name])
    save(folder/"opening-takes.json", receipts)
    if not any(api("queue").values()):
        api("free", dict(unload_models=True, free_memory=True))
        time.sleep(4)


def compare(folder, manifest):
    inputs, filters, labels = [], [], []
    for i, shot in enumerate(manifest["shots"], 1):
        inputs.extend(["-i",folder/"guides"/(shot["id"]+".mp4")])
        labels.append(f"[g{i}]")
        filters.append(f"[{i}:v]trim=end_frame={shot['frames']},setpts=PTS-STARTPTS[g{i}]")
    filters.append("".join(labels)+f"concat=n={len(labels)}:v=1:a=0,setsar=1[g]")
    filters.append("[0:v][g]vstack=inputs=2:shortest=1[v]")
    ffmpeg("-i",folder/"film.mp4",*inputs,"-filter_complex",";".join(filters),
           "-map","[v]","-map","0:a:0","-c:a","copy","-c:v","libx264","-crf",15,
           "-pix_fmt","yuv420p","-r",24,folder/"film-and-guide.mp4")
