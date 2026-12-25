"""Last Gear: project the authored cameras into a single text direction request."""
from copy import deepcopy
from decimal import Decimal, InvalidOperation
import json
import os
import re
from pathlib import Path
import shutil
import time
import urllib.request
from uuid import uuid4

from direct_guide import MODEL, prepare_submission
from steering.openrouter_client import OpenRouter, safe_message, save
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


PARTS = "seat|wheel|tire|tyre|door|passenger|headlight|headlamp|taillight|fender|bumper|mirror|window"


def orientation_conflicts(text, views, ending=None):
    """Check camera claims without treating a seat or tire as a camera angle.

    A moving shot may also name the side its camera finishes on, so pass the ending views with motion.
    """
    conflicts = []
    for subject, view in views.items():
        side = view["camera_side"]
        # Whole words only. A "car" is not named by "scarf".
        named = re.compile(r"(?<!\w)"+re.escape(subject)+r"(?!\w)", re.IGNORECASE)
        if "-" not in side or not named.search(text):
            continue
        clauses = re.split(r"[.;\n]", text.lower())
        scoped = [c for i,c in enumerate(clauses) if named.search(c) or
                  (len(views)==1 and (i==0 or re.search(r"\b(camera|view|quarter|angle|perspective)\b", c)))]
        stated = {a+"-"+b for c in scoped for a,b in re.findall(
            r"\b(front|rear)[ ‐‑–-](left|right)\b(?! (?:"+PARTS+"))", c)}
        allowed = {side, (ending or {}).get(subject, view)["camera_side"]}
        if not stated or stated-allowed:
            conflicts.append(f"{subject} requires {' or '.join(sorted(allowed))}, prompt states {sorted(stated)}")
    return conflicts


MOTION = SKILL.parent.parent/"takefive-director/references/h3-motion.md"
REVIEW = MOTION.with_name("continuity-review.md")


def reading(result):
    """Return the JSON object a direction reply carries."""
    try:
        choice, = result["choices"]
        value = json.loads(choice["message"]["content"])
    except (KeyError, TypeError, ValueError):
        value = None
    if not isinstance(value, dict):
        error = result.get("error") if isinstance(result, dict) else None
        detail = error.get("message", error) if isinstance(error, dict) else error
        raise ValueError(safe_message(detail or "It holds no JSON object."))
    return value


def charged(folder):
    """USD already spent directing this production, counting replies that were set aside."""
    total = Decimal(0)
    for path in (*folder.glob("*-response.json"), *folder.glob("*-rejected-*.json")):
        saved = read_json(path)
        try:
            cost = Decimal(str(saved["usage"]["cost"]))
        except (KeyError, TypeError, InvalidOperation):
            cost = Decimal("NaN")
        if not cost.is_finite() or cost < 0:
            raise ValueError(f"Cannot apply --budget-usd. {path.name} records no cost.")
        total += cost
    return total


def ask(folder, stage, instructions, context, args):
    payload = dict(model=MODEL, provider={"allow_fallbacks":False},
                   response_format={"type":"json_object"},
                   messages=[dict(role="system",content=instructions.read_text(encoding="utf8")),
                             dict(role="user",content=json.dumps(context))])
    request = folder/f"{stage}-request.json"
    reply = folder/f"{stage}-response.json"
    answer = None
    if reply.exists():
        saved = read_json(request)
        # Spending caps vary between runs. The model and its messages identify the request.
        if any(saved.get(part) != payload[part] for part in ("model","messages","response_format")):
            raise ValueError(f"Changed {stage} inputs. Keep this production and choose a fresh --out.")
        result = read_json(reply)
        try:
            answer = reading(result)
        except ValueError:
            # Saved before replies were checked. Set it aside and ask again.
            os.replace(reply, folder/f"{stage}-rejected-{uuid4().hex[:8]}.json")
    if answer is None:
        save(request, payload)
        if not (args.direct_sequence or (stage=="photo" and args.direct_photos)):
            raise ValueError("Review photo-request.json. Use --direct-photos for a paid request.")
        router = OpenRouter(args.env_file)
        budget, tokens = args.budget_usd, args.max_output_tokens
        if budget is not None or tokens is not None:
            # --budget-usd covers the whole sequence, so each request gets what remains.
            if budget is not None:
                budget -= charged(folder)
            capped, reserve = prepare_submission(router.json("/models"), payload["messages"], budget, tokens)
            payload = dict(capped, response_format=payload["response_format"])
            save(request, payload)
            print(f"At most {payload['max_completion_tokens']:,} completion tokens."
                  + (f" Estimated ceiling USD {reserve}." if reserve is not None else ""), flush=True)
        print("Directing", stage, MODEL, flush=True)
        with router.open("/chat/completions", payload, timeout=420) as response:
            result = json.load(response)
        try:
            answer = reading(result)
        except ValueError as exc:
            # Keep the receipt out of the cache so the next run asks again.
            kept = folder/f"{stage}-rejected-{uuid4().hex[:8]}.json"
            save(kept, result)
            raise ValueError(f"DeepSeek returned an unusable {stage} reply. {exc} "
                             f"Saved as {kept.name}. Run again for a new one.") from None
        save(reply, result)
    print(stage, "DeepSeek USD", (result.get("usage") or {}).get("cost"), flush=True)
    return answer


def frozen_references(library, assets):
    """Read the library's frozen checksums and require one for every photograph this film uses."""
    frozen = read_json(library/"continuity.json")["references"]
    missing = sorted(set(assets)-frozen.keys())
    if missing:
        raise ValueError(f"{library} has no frozen photograph for {', '.join(missing)}. "
                         "Choose a --photo-library that covers this cast, props and sets.")
    return frozen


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
        from direct_guide_video import cut_beats
        plan = cut_beats(plan, [shot["id"] for shot in manifest["shots"]], args.sample)
        _, bindings, assets = episode_recipes(plan, {}, [], args.seed or 4101, args.style,
                                              args.preview, authored=True)
        # Find a missing reference here, before any paid direction.
        frozen_references(args.photo_library, assets)
        for shot in manifest["shots"]:
            name = shot["id"]
            binding = bindings["shots"][name]
            # H3 numbers every cast entry, including two that share a photograph.
            cast = zip(binding["cast"],binding["labels"][1:],strict=True)
            shots[name] = dict(seconds=shot["frames"]/manifest["fps"],
                               pictures={f"<Picture {i}>":desc for i,(_,desc) in enumerate(cast,1)})
    if args.reviewed_prompts:
        photos = read_json(args.reviewed_prompts/"prompts.json")
        motion = read_json(args.reviewed_prompts/"motion-prompts.json")
        # A missing key is reported by the completeness check below.
        photos = {k:photos[k] for k in frames if k in photos}
        motion = {k:motion[k] for k in shots if k in motion}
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
            ending = frames["end_"+name]["subject_views"] if stage=="motion" else None
            conflicts = orientation_conflicts(text, frames[name]["subject_views"], ending)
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


def follow(pid):
    """Wait for a Ume job. Return its history entry, or None once Ume no longer has it."""
    while not (result := api("history/"+pid).get(pid)):
        if not any(job[1]==pid for jobs in api("queue").values() for job in jobs):
            return api("history/"+pid).get(pid)
        time.sleep(4)
    return result


def photographs(folder, manifest, args, assets):
    recipe = read_json(args.flux3)
    library = args.photo_library
    frozen = frozen_references(library, assets)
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
        # An interrupted run leaves its job with Ume. Collect that one before asking for another.
        pid = prior.get("id") if prior.get("key")==key else None
        result = follow(pid) if pid else None
        if not result or result["status"]["status_str"]!="success":
            if any(api("queue").values()):
                raise RuntimeError("Ume is busy. Resume this run when idle.")
            print("FLUX.3", name, flush=True)
            pid = api("prompt", {"prompt":graph})["prompt_id"]
            save(record, dict(key=key, prompt=graph, id=pid))
            result = follow(pid)
            if not result:
                raise RuntimeError(f"Ume lost job {pid}")
        if result["status"]["status_str"]!="success":
            raise RuntimeError(f"Ume failed on {name}, job {pid}")
        try:
            image = result["outputs"]["16"]["images"][0]
        except (KeyError, IndexError):
            raise RuntimeError(f"Ume saved no image for {name}, job {pid}") from None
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
    # Publish only a finished encode. A cache hit trusts the file once it exists.
    draft = folder/"film-and-guide.partial.mp4"
    ffmpeg("-i",folder/"film.mp4",*inputs,"-filter_complex",";".join(filters),
           "-map","[v]","-map","0:a:0","-c:a","copy","-c:v","libx264","-crf",15,
           "-pix_fmt","yuv420p","-r",24,draft)
    os.replace(draft, folder/"film-and-guide.mp4")
