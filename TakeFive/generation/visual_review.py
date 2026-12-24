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
            if verdict["comparison"]=="mismatch":
                face["cast_warning"] = "wardrobe or appearance mismatch"
            elif verdict["faces"]=="multiple":
                face["cast_warning"] = "multiple visible faces in a single"
            if not face["warning"] and face.get("cast_warning"):
                face["warning"] = face["cast_warning"]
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


def action_question(c):
    focus=c["item"] if c["item"]!="none" else c["actor"]
    return ("These are movie frames from ONE shot in order from left to right. Briefly describe the beginning, "
            "middle and end in at most eight words each. Judge whether the main action is shown. "
            "Intended action is "+str(c["action"])+". Key subject is "+focus+". "
            "Choose match if the main action is visible even if minor details are uncertain. "
            "Choose mismatch for an unrelated subject, missing key object or visibly contradictory action. "
            "Choose uncertain only if the subject is present and the action is ambiguous. "
            "Ignore audio and words. Do not judge other shots.")


CUT=("Image one is the previous shot. Image two is the next shot. Look only for a recurring person or "
     "object clearly visible in BOTH shots. Compare wardrobe or object color and shape across this cut. "
     "Ignore angle, lighting, changes of pose and offscreen things. A cut to a different person or "
     "object is normal. If these shots have no common subject say 'No shared subject'. "
     "Use one sentence of at most fifteen words.")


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
                last=None
                continue
            indices=frames_for(c,shot["frames"])
            target=evidence/(name+".jpg")
            strip(takes[name],target,indices)
            # A preceding reaction can turn a correctly described action into a false mismatch.
            # Assess the actual take alone. Retain the cut comparison with a separate image receipt.
            previous,last=last,target
            row=rows[name]=dict(frames=indices,start=shot["start"],take=checksum(takes[name]),
                                strip=target.relative_to(project).as_posix(),intention=c["action"])
            try:
                row.update(observe(model,[target],action_question(c),
                                   schema(beginning=None,middle=None,end=None,comparison=MATCH)))
            except (ValueError,KeyError) as exc:
                row["error"]=str(exc)[:150]
                flags.append(dict(shot=name,issue="Visual review did not return a full observation. Inspect the frames."))
                continue
            seen=row["observed"]
            if seen["comparison"]!="match":
                flags.append(dict(shot=name,issue="Action "+seen["comparison"]+". "+seen["middle"][:170]))
            if previous:
                try:
                    cut=observe(model,[previous,target],CUT,schema(continuity=None))
                    row["transition"]=cut
                    seen["continuity"]=cut["observed"]["continuity"]
                except (ValueError,KeyError) as exc:
                    row["transition_error"]=str(exc)[:150]
                    flags.append(dict(shot=name,issue="Check the cut. Local continuity comparison incomplete."))
            dump(report,review)
        review["status"]="incomplete" if any("error" in r or "transition_error" in r for r in rows.values()) else "inspected"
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
