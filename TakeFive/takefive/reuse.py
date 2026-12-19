"""Explain likely edits before the GPU starts and record the actual selected takes."""
from .casting import read_json
from .finishing import checksum
from .script import digest, dump


def dependencies(project):
    plan = read_json(project/"director.json")
    camera = read_json(project/"motion.json")
    recipe = read_json(project/"opening-frames.json")
    timing = read_json(project/"render.json")["timing"]
    scene = read_json(project/"scene.json")
    lengths = {s["id"]:f for s,f in zip(scene["shots"],timing["lengths"],strict=True)}
    references = dict(plan["state"]["references"])
    for layout in (project/"looks").glob("blocking_*.png"):
        references[layout.stem] = checksum(layout)
    for key,record in recipe["shots"].items():
        references[key] = digest(record,[references[name] for name in record["references"]])
    settings = {k:v for k,v in camera.items() if k not in ("cast_crops","shots")}
    result = {}
    for shot in plan["shots"]:
        name = shot["id"]
        direction = camera["shots"][name]
        result[name] = {
            "wardrobe":shot["wardrobe"],"location":shot["place"],"prop":shot["props"],
            "framing":[shot["camera"],shot.get("view"),shot.get("lens") or ""],
            "cast and prop references":{k:references[k] for k in direction["cast"]},
            "ending picture":references.get("end_"+name),"opening picture":references[name],"motion seed":direction["seed"],
            "motion guide":direction.get("guide"),"photo frames":direction.get("photo_frames",[0]),
            "performance direction":direction["prompt"],"H3 model":direction.get("model","ref2va"),
            "visible speech":checksum(project/(name+"-camera.wav")),"duration":lengths[name],
            "camera settings":settings,
            "soundtrack":[checksum(project/"voices"/(line["id"]+".wav")) for line in shot["lines"]]
        }
    return result


def changes(before, after):
    result = {}
    for name,shot in after.items():
        if name not in before:
            result[name] = {"action":"new shot","why":["new shot"]}
            continue
        changed = [field for field,value in shot.items() if value!=before[name].get(field)]
        picture = set(changed)-{"soundtrack","location","wardrobe","framing","prop"}
        action = "check render cache" if picture else "edit only" if changed else "reuse"
        result[name] = {"action":action,"why":changed}
    for name in before.keys()-after.keys():
        result[name] = {"action":"omit","why":["removed from script"]}
    return result


def compare(project, previous, base=None):
    previous = previous if previous and (previous/"director.json").exists() else None
    retained = []
    if base:
        retained = [shot["id"] for shot in base[2]["shots"]]
        # Only compare appended shots with a revision extending the same cut.
        if previous and (not (previous/"extension.json").is_file() or
                         read_json(previous/"extension.json")["film_sha256"] != base[0]["sha256"]):
            previous = None
    rows = changes(dependencies(previous) if previous else {},dependencies(project))
    dump(project/"changes.json",{"compared_to":previous.name if previous else None,
                                 "retained_shots":retained,"shots":rows})
    if previous:
        for name,row in rows.items():
            if row["action"]!="reuse":
                print(name,row["action"],", ".join(row["why"]),flush=True)
    return rows


def check_openings(project, previous):
    """A preflight alternate can change the accepted picture after planning."""
    if previous is None or not (previous/"opening-takes.json").is_file():
        return
    report = read_json(project/"changes.json")
    if report["compared_to"]!=previous.name:
        return
    before = read_json(previous/"opening-takes.json")
    after = read_json(project/"opening-takes.json")
    for name,row in report["shots"].items():
        if name not in before or name not in after or "opening picture" in row["why"]:
            continue
        if before[name]["sha256"]!=after[name]["sha256"]:
            row["action"] = "check render cache"
            row["why"].append("selected opening")
            print(name,"selected opening changed in preflight",flush=True)
    dump(project/"changes.json",report)


def selected(project):
    decisions = read_json(project/"take-selection.json")
    photos = read_json(project/"opening-takes.json")
    path = project/"performances.json"
    speech = read_json(path) if path.is_file() else {}
    rows = {}
    for name,index in decisions["selected"].items():
        take = decisions["attempts"][name][index]
        rows[name] = {"picture":"generated" if photos[name]["seconds"] else "reused",
                      "motion":take["source"],"take":index+1,"video_sha256":take["sha256"],
                      "speech":speech.get(name,{}).get("action","native")}
    dump(project/"reuse.json",rows)
    print(f"Selected {len(rows)} clips, {sum(r['motion']!='generated' for r in rows.values())} existing.",flush=True)
    return rows


def same_guide(first, second, frames):
    """Ignore subpixel encoding noise after an earlier cut changes duration."""
    import subprocess
    import numpy as np
    from .script import binary
    def decode(path):
        data = subprocess.check_output([binary("ffmpeg"),"-v","error","-i",str(path),
            "-vf","scale=108:192","-pix_fmt","rgb24","-f","rawvideo","-"])
        return np.frombuffer(data,dtype=np.uint8).reshape(-1,192,108,3)
    a,b = decode(first),decode(second)
    if len(a)!=frames or a.shape!=b.shape:
        return False
    delta = np.abs(a.astype(np.int16)-b)
    return delta.mean((1,2,3)).max()<.5 and (delta>15).mean((1,2,3)).max()<.001


def stable_guides(previous,stage,generated,project):
    """Only reuse verified guides on unchanged shots with the same voice, cast and set."""
    if not previous or previous==project or not (previous/"blocking.json").exists():
        return {}
    prior = read_json(previous/"blocking.json")
    if any(prior.get(k)!=stage.get(k) for k in ("sets","cast","props","width","height","fps")):
        return {}
    old = {s["id"]:s for s in prior["shots"]}
    manifest = read_json(previous/"blocking"/"guides.json")["shots"]
    from pathlib import Path
    earlier = previous/"equivalent-guides.json"
    inherited = read_json(earlier) if earlier.exists() else {}
    chosen = {}
    for shot in stage["shots"]:
        name = shot["id"]
        if name not in generated or shot!=old.get(name) or name not in manifest:
            continue
        ref = manifest[name]
        path = previous/"blocking"/ref["picture"]
        expected = ref["picture_sha256"]
        if name in inherited:
            prior_path = Path(inherited[name]["path"]).resolve()
            if prior_path.is_relative_to(previous.parent.resolve()) and prior_path.is_file():
                path,expected = prior_path,inherited[name]["sha256"]
        voice = name+"-camera.wav"
        if (path.exists() and expected==checksum(path)
                and checksum(previous/voice)==checksum(project/voice)
                and expected!=checksum(generated[name])
                and same_guide(path,generated[name],shot["frames"])):
            chosen[name] = path
    if chosen:
        print("Reusing equivalent guides",", ".join(chosen),flush=True)
        dump(project/"equivalent-guides.json",{n:{"path":str(v),"sha256":checksum(v)} for n,v in chosen.items()})
    return chosen
