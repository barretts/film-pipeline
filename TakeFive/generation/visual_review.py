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
    recipe = digest(SYSTEM,question,fields,model.signature,list(hashes.items()))
    cache.mkdir(parents=True,exist_ok=True)
    reply = cache/(recipe+".json")
    data = [{"type":"text","text":question}]
    if not reply.is_file():
        for image in images:
            kind = "image/png" if image.suffix==".png" else "image/jpeg"
            url = f"data:{kind};base64,"+b64encode(image.read_bytes()).decode("ascii")
            data.append({"type":"image_url","image_url":{"url":url}})
    response = model.ask(SYSTEM,data,fields,217,230,reply)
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
