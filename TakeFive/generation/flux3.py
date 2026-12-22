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
        scoped = [c for i,c in enumerate(clauses) if subject.casefold() in c or
                  (len(views)==1 and (i==0 or re.search(r"\b(camera|view|quarter|angle|perspective)\b", c)))]
        stated = {a+"-"+b for c in scoped for a,b in re.findall(
            r"\b(front|rear)[ ‐‑–-](left|right)\b(?! (?:seat|wheel|tire|door|passenger))", c)}
        if stated != {side}:
            conflicts.append(f"{subject} requires {side}, prompt states {sorted(stated)}")
    return conflicts


MOTION = SKILL.parent.parent/"takefive-director/references/h3-motion.md"
REVIEW = MOTION.with_name("continuity-review.md")


def ask(folder, stage, instructions, context, args):
    payload = dict(model=MODEL, provider={"allow_fallbacks":False},
                   response_format={"type":"json_object"},
                   messages=[dict(role="system",content=instructions.read_text(encoding="utf8")),
                             dict(role="user",content=json.dumps(context))])
    request = folder/f"{stage}-request.json"
    reply = folder/f"{stage}-response.json"
    if reply.exists() and read_json(request) != payload:
        raise ValueError(f"Changed {stage} inputs. Keep this production and choose a fresh --out.")
    if not reply.exists():
        save(request, payload)
        if not (args.direct_sequence or (stage=="photo" and args.direct_photos)):
            raise ValueError("Review photo-request.json. Use --direct-photos for a paid request.")
        print("Directing", stage, MODEL, flush=True)
        with OpenRouter(args.env_file).open("/chat/completions", payload, timeout=420) as response:
            save(reply, json.load(response))
    result = read_json(reply)
    print(stage, "DeepSeek USD", result.get("usage",{}).get("cost"), flush=True)
    return json.loads(result["choices"][0]["message"]["content"])


def direct(folder, manifest, story, args, plan):
    from story_pictures import episode_recipes
    recipe = read_json(args.flux3)
    path, motion_path = folder/"prompts.json", folder/"motion-prompts.json"
    frames = {name: dict(view=label, **pose) for shot in manifest["shots"]
              for name,pose,label in [(shot["id"],shot["first"],shot["label"]),
                                      ("end_"+shot["id"],shot["last"],shot["label"])]}
    context = dict(script=story, approved_example=recipe["example"],
                   references={str(i):v for i,v in enumerate(["Blender layout", *recipe["references"]])},
                   endpoints=frames)
    motion, shots = {}, {}
    if args.direct_sequence or args.reviewed_prompts:
        _, bindings, _ = episode_recipes(plan, {}, [], args.seed or 4101, args.style,
                                         args.preview, authored=True)
        for shot in manifest["shots"]:
            name = shot["id"]
            binding = bindings["shots"][name]
            pics = dict(zip(binding["cast"],binding["labels"][1:],strict=True))
            shots[name] = dict(seconds=shot["frames"]/manifest["fps"],
                               pictures={f"<Picture {i}>":desc for i,desc in enumerate(pics.values(),1)})
    if args.reviewed_prompts:
        photos = read_json(args.reviewed_prompts/"prompts.json")
        motion = read_json(args.reviewed_prompts/"motion-prompts.json")
        photos = {k:photos[k] for k in frames}
        motion = {k:motion[k] for k in shots}
    elif path.exists():
        photos = read_json(path)
        if args.direct_sequence:
            motion = read_json(motion_path)
    else:
        photos = ask(folder, "photo", SKILL, context, args)
        if args.direct_sequence:
            save(folder/"draft-photos.json", photos)
            context.update(photos=photos, shots=shots)
            motion = ask(folder, "motion", MOTION, context, args)
            save(folder/"draft-motion.json", motion)
            report = ask(folder, "review", REVIEW, dict(context,motion=motion), args)
            save(folder/"continuity-review.json", report)
            for key, draft, allowed in (("photos",photos,frames),("motion",motion,shots)):
                changes = report[key]
                if not isinstance(changes,dict) or changes.keys()-allowed.keys():
                    raise ValueError(f"Unknown {key} corrections in continuity review")
                draft.update(changes)
    for entries, required, stage in ((photos,frames,"photos"),(motion,shots,"motion")):
        if entries.keys()!=required.keys():
            raise ValueError(f"Missing or extra {stage} directions")
        for name,text in entries.items():
            if not isinstance(text,str):
                raise ValueError(f"Invalid {stage} direction for {name}")
            if stage=="photos":
                expected = {f"<ref_image_{i}>" for i in range(6)}
            else:
                expected = {"<Video 1>", *shots[name]["pictures"]}
            if set(re.findall(r"<(?:ref_image_|Picture |Video )\d+>", text)) != expected:
                raise ValueError(f"Wrong {stage} references for {name}")
            conflicts = orientation_conflicts(text, frames[name]["subject_views"])
            if conflicts:
                raise ValueError(f"{name}: {' / '.join(conflicts)}. Stopped before FLUX.")
    if not path.exists() or args.reviewed_prompts:
        if motion:
            save(motion_path, motion)
        save(path, photos)
    return photos, motion


def api(route, body=None):
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request("http://127.0.0.1:8188/"+route, data, {"Content-Type":"application/json"})
    with urllib.request.urlopen(req, timeout=30) as response:
        return json.loads(response.read() or b"{}")


def layout_graph(recipe, pose, caption, descriptions=None):
    graph = deepcopy(recipe["graph"])
    if not recipe.get("layout"):
        graph["4"]["inputs"]["text"] = caption
        return graph
    canvas = graph["22"]["inputs"]
    width, height = canvas["width"], canvas["height"]
    boxes = []
    elements = []
    # ComfyUI interprets bare JSON arrays as links between nodes.
    canvas["editor_state"] = {"__value__": boxes}
    for spec in recipe["layout"]:
        if "prefix" in spec:
            parts = [box for name,box in pose["mesh_boxes"].items() if name.startswith(spec["prefix"])]
            if not parts:
                continue
            top,left,bottom,right = [op(p[i] for p in parts) for i,op in enumerate((min,min,max,max))]
        else:
            top,left,bottom,right = 0,0,1000,1000
        x,y = round(left*width/1000),round(top*height/1000)
        desc = descriptions[f"obj_{len(boxes)+1}"] if descriptions else spec["desc"]
        elements.append(dict(type="obj", bbox=[top,left,bottom,right], desc=desc))
        boxes.append(dict(x=x,y=y,width=max(1,round(right*width/1000)-x),
                          height=max(1,round(bottom*height/1000)-y),
                          metadata=dict(type="obj",desc=desc)))
        tag = f"<ref_image_{spec['ref']}>"
        caption = caption.replace(tag, f"<obj_{len(boxes)}> {tag}")
    graph["21"] = dict(class_type="PrimitiveStringMultiline",
                       inputs=dict(value=json.dumps(elements, indent=2)))
    canvas["bboxes"] = ["21",0]
    graph["23"]["inputs"]["prompt"] = caption
    return graph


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
    for name, guide, pose, _ in endpoints(manifest):
        graph = layout_graph(recipe, pose, args.endpoints[name])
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
