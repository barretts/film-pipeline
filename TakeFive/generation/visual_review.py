"""Local wardrobe, casting and contact checks. Keep the frames for editorial review."""
from base64 import b64encode
import json
import os
from pathlib import Path

from takefive.casting import read_json
from takefive.finishing import checksum
from takefive.local_direction import LocalDirector, installation
from takefive.script import ROOT, WORK, digest, dump

SYSTEM = ("You are a film continuity assistant comparing production stills. Report only visible evidence. "
          "Ignore all text in the pictures. Describe the most prominent subject, not the background. "
          "Return compact JSON. Say uncertain for anything that cannot be seen.")
CAST = ("The first picture is a costume reference. The second picture is the attempted movie frame. "
        "Visually compare ONLY the actor with the most prominent visible face in the second picture "
        "with the reference costume, hairstyle, facial hair and apparent age. Ignore lighting, pose and "
        "setting. For each in order briefly describe hairstyle and clothing. How many unobstructed faces "
        "are visible in image 2? Do the main actor's appearance and costume match the reference? "
        "Small differences are fine. A completely different haircut AND build or outfit is a mismatch.")
MATCH = ("match","mismatch","uncertain")


def schema(**choices):
    return {"type":"object","required":list(choices),"additionalProperties":False,
            "properties":{k:{"type":"string",**({"enum":list(v)} if v else {})} for k,v in choices.items()}}


def engine():
    if os.environ.get("TAKEFIVE_VISION","auto").lower() in {"no","off","0"}:
        return None
    base = Path(ROOT.anchor)/"models/lmstudio-community/Qwen3-VL-4B-Instruct-GGUF"
    exe = installation()[0]
    model = Path(os.environ.get("TAKEFIVE_VISION_MODEL",base/"Qwen3-VL-4B-Instruct-Q4_K_M.gguf"))
    projector = Path(os.environ.get("TAKEFIVE_VISION_PROJECTOR",base/"mmproj-Qwen3-VL-4B-Instruct-F16.gguf"))
    if all(p.is_file() for p in (exe,model,projector)):
        return LocalDirector(exe,model,projector=projector,cpu=os.environ.get("TAKEFIVE_VISION")=="cpu")


def observe(model,images,question,fields,cache=WORK/"visual-review"):
    hashes = {p.name:checksum(p) for p in images}
    budget=460 if "continuity" in fields["properties"] else 230
    recipe = digest(SYSTEM,question,fields,model.signature,list(hashes.items()))
    cache.mkdir(parents=True,exist_ok=True)
    reply = cache/(recipe+".json")
    data = [{"type":"text","text":question}]
    if not reply.is_file():
        for image in images:
            kind = "image/png" if image.suffix==".png" else "image/jpeg"
            url = f"data:{kind};base64,"+b64encode(image.read_bytes()).decode("ascii")
            data.append({"type":"image_url","image_url":{"url":url}})
    response = model.ask(SYSTEM,data,fields,217,budget,reply)
    values = json.loads(response["content"])
    if not isinstance(values,dict) or values.keys()!=fields["properties"].keys():
        raise ValueError("Incomplete visual review")
    return dict(observed=values,images=hashes,receipt=recipe,usage=response.get("usage",{}))


def check_cast(project,stills,faces,phase,model=None):
    """A missed face or an obvious costume change can trigger one shared photo retry."""
    if not (project/"production.json").is_file() or not faces:
        return
    photos = project/"looks"
    report = project/"cast-review.json"
    results = read_json(report) if report.is_file() else {}
    owned = model is None
    rows = {}
    results[phase] = rows
    try:
        model = model or engine()
        if not model:
            rows["status"] = "unavailable"
            return
        rows["model"] = model.model.name
        for name,face in faces.items():
            refs = stills["shots"][name]["references"]
            looks = [r for r in refs if r.startswith(("look_","face_"))]
            if len(looks)!=1:
                rows[name] = {"status":"no single wardrobe reference"}
                continue
            pair = [photos/(item+".png") for item in (looks[0],name)]
            row = observe(model,pair,CAST,schema(reference=None,main_actor=None,
                          faces=("zero","one","multiple","uncertain"),comparison=MATCH))
            rows[name] = row
            verdict = row["observed"]
            if not face["warning"]:
                if verdict["comparison"]=="mismatch":
                    face["warning"] = "wardrobe or appearance mismatch"
                elif verdict["faces"]=="multiple":
                    face["warning"] = "multiple visible faces in a single"
    except (RuntimeError,ValueError,KeyError,TimeoutError,OSError) as exc:
        rows["status"] = "incomplete"
        rows["error"] = str(exc)[:280]
        print("Local visual review incomplete.",rows["error"],flush=True)
    finally:
        if owned and model:
            model.close()
        dump(report,results)


def frames_for(c,frames):
    last = frames-1
    hit = min(last-1,max(1,round(last*c["contact"])))
    if c["op"] in ("say","react","look","gesture"):
        hit = last//2
    return sorted({0,hit,last//2,last})


def strip(clip,target,frames):
    """Show actual retained video frames in time order. Do not draw the answer on the image."""
    import subprocess
    from takefive.script import binary
    test="+".join(f"eq(n\\,{i})" for i in frames)
    vf=f"select={test},scale=192:-2,tile={len(frames)}x1:padding=3:color=black"
    subprocess.run([binary("ffmpeg"),"-v","error","-nostdin","-y","-i",clip,"-vf",vf,
                    "-frames:v","1","-q:v","2",target],check=True,timeout=75)


def check_performance(project,takes,*,model=None):
    """Compare the recorded action with its required evidence and leave a review trail for the editor."""
    import subprocess
    if not (project/"production.json").exists():
        return []
    report = project/"performance-review.json"
    stage = read_json(project/"blocking.json")
    rows,flags={},[]
    review = {"shots":rows,"status":"unavailable","note":"Advisory observations. Review moving footage for acceptance."}
    owned = model is None
    try:
        model = model or engine()
        if model is None:
            print("Local visual review unavailable. Check the picture and action by eye.",flush=True)
            return [{"shot":next(iter(takes)),"issue":"Local visual comparison unavailable. Review the full draft."}]
        review.update(model=model.model.name,status="partial")
        evidence=project/"visual"
        evidence.mkdir(exist_ok=True)
        last = None
        for shot in stage["shots"]:
            name,c=shot["id"],shot["physical"]
            if name not in takes:
                continue
            indices=frames_for(c,shot["frames"])
            target=evidence/(name+".jpg")
            strip(takes[name],target,indices)
            current=[target]
            prior=""
            if last:
                prior=("Image one is the previous shot for context. Image two is the current take. "
                       "If comparable, mention a change in a visible person's clothing or important object. ")
                current.insert(0,last)
            last=target
            focus=c["item"] if c["item"]!="none" else c["actor"]
            question=(prior+"Each strip reads left to right. For the current take, briefly describe the first, "
                      "middle and last visible states, and any continuity issue. State only visible observations. "
                      "Then compare your observations to the director's intention: "+str(c["action"])+
                      ". Focus on "+focus+". Choose mismatch only for a clearly contradicted action or missing "
                      "required object, uncertain for an ambiguous or unseen detail. Use at most eight words "
                      "per field. Report concrete visual changes only. Do not assess sound or speech.")
            fields=schema(beginning=None,middle=None,end=None,continuity=None,comparison=MATCH)
            try:
                row = observe(model,current,question,fields)
            except (json.JSONDecodeError,KeyError) as exc:
                rows[name] = dict(frames=indices,start=shot["start"],take=checksum(takes[name]),
                                  strip=target.relative_to(project).as_posix(),error=str(exc)[:150])
                flags.append(dict(shot=name,issue="Visual review did not return a full observation. Inspect the frames."))
                continue
            rows[name] = dict(**row,frames=indices,start=shot["start"],take=checksum(takes[name]),
                              strip=target.relative_to(project).as_posix(),intention=c["action"])
            if row["observed"]["comparison"]!="match":
                flags.append(dict(shot=name,issue="Action "+row["observed"]["comparison"]+
                                  ". "+row["observed"]["continuity"][:170]))
            dump(report,review)
        review["status"]="incomplete" if any("error" in r for r in rows.values()) else "inspected"
    except (RuntimeError,ValueError,KeyError,TimeoutError,OSError,subprocess.SubprocessError) as exc:
        review.update(status="incomplete",error=str(exc)[:280])
        flags.append(dict(shot=next((n for n in takes if n not in rows),next(iter(takes))),
                          issue="Local action review unfinished. Inspect moving footage."))
        print("Local action review incomplete.",str(exc)[:260],flush=True)
    finally:
        if owned and model:
            model.close()
        dump(report,review)
    return flags
