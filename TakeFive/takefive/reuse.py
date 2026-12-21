"""Explain likely edits before the GPU starts and record the actual selected takes."""
from .casting import read_json
from .finishing import checksum
from .script import digest, dump


def selected_revision(episode,version,name,origin=None):
    """A copy made with --from-cut can retain its verified source across series."""
    if origin is not None and version==origin.name:
        source=origin
    else:
        source=episode/version
        if source.resolve().parent!=episode.resolve() or source.name!=version:
            raise ValueError(f"Choose a take from this episode for {name}")
    if not (source/"run.json").is_file():
        raise ValueError(f"No finished {source.name} revision for {name} in this episode")
    return source


def checked_take(selection, index, name, expected, project):
    """Locate a recorded take without trusting arbitrary paths in old JSON."""
    from pathlib import Path
    from .script import WORK
    if not isinstance(index,int) or index<0 or index>=len(selection.get("plans",[])):
        return None
    attempts = selection.get("attempts",{}).get(name,[])
    if index<len(attempts) and attempts[index].get("source")=="kept":
        path = (project/"kept"/(name+".mp4")).resolve()
        root = project.resolve()
    else:
        path = (Path(selection["plans"][index]).parent/"accepted"/"picture"/(name+".mp4")).resolve()
        root = (WORK/"story-motion").resolve()
    if path.is_relative_to(root) and path.is_file() and checksum(path)==expected:
        return path
    return None


def incompatible_keep(name,reason):
    return ValueError(f"{name} changed {reason}. Revert the edit or the kept take in Studio. "
                      f"For a saved project use --forget-edit keep={name}. For a single run remove --keep.")


def keep_from(previous, plan, names):
    """An explicit keep can survive changes to the renderer, never an actor or line change."""
    saved = read_json(previous/"director.json")
    choices = read_json(previous/"take-selection.json")
    receipt = previous/"run.json"
    hashes = read_json(receipt).get("voice_sha256",{}) if receipt.is_file() else {}
    before = {s.get("beat_id",s["id"]):s for s in saved["shots"]}
    now = {s["id"]:s for s in plan["shots"]}
    pins = {}
    for name in names:
        if name not in now:
            raise ValueError(f"Unknown shot to keep: {name}")
        shot = now[name]
        old = before.get(shot.get("beat_id",name))
        def identity(s,production):
            state=production["state"]
            roles = set(s["visible"])
            if s.get("partner"):
                roles.add(s["partner"])
            if s.get("camera")=="insert" and s.get("interval"):
                clip=next((c for c in production.get("production",{}).get("intervals",[])
                           if c["id"]==s["interval"]),None)
                if clip:
                    roles.add(clip["actor"])
                    if clip["op"]=="give":
                        roles.add(clip["target"])
            scene = {k:s.get(k) for k in ("action","opening","visible","wardrobe","props","camera","lens","view",
                     "cue","end_frame_note","partner","coverage","performance","foreground","direction","stage_direction","seats","up")}
            people = {n:state["people"][n].get("actor") or state["people"][n]["appearance"] for n in roles}
            costumes = {n:s.get("costumes",{}).get(n) for n in roles}
            lines = [{k:v for k,v in line.items() if k!="id"} for line in s["lines"]]
            props = {n:[state["props"][n].get(k) for k in ("appearance","size_cm","size_asset")]
                     for n in {*s["props"],*s.get("objects",{})}}
            room = state["places"][s["place"]]
            return {"dialogue or voice":digest(lines),"cast or wardrobe":digest(people,costumes),
                    "objects":digest(props,s.get("objects")),
                    "location":digest(s["place"],room["appearance"],room.get("furniture")),
                    "action or framing":digest(scene)}
        if not old:
            raise incompatible_keep(name,"its source beat")
        original,edited=identity(old,saved),identity(shot,plan)
        for reason in original:
            if original[reason]!=edited[reason]:
                raise incompatible_keep(name,reason)
        source = old["id"]
        index = choices.get("selected",{}).get(source)
        attempts = choices.get("attempts",{}).get(source,[])
        if type(index) is not int or not 0<=index<len(attempts):
            raise ValueError(f"Missing selected take for {name}")
        row = attempts[index]
        clip = checked_take(choices,index,source,row.get("sha256"),previous)
        if not clip:
            raise ValueError(f"Cannot verify the selected take for {name}")
        # Identity already checked the line contents and speaker in order.
        # A named beat can have a different shot and line number in this cut.
        voices={}
        for prior,current in zip(old["lines"],shot["lines"],strict=True):
            key=prior["id"]
            path=(previous/"voices"/(key+".wav")).resolve()
            if (path.parent!=(previous/"voices").resolve() or not path.is_relative_to(previous.resolve())
                    or key in hashes and (not path.is_file() or checksum(path)!=hashes[key])):
                raise incompatible_keep(name,"saved recording")
            if path.is_file():
                voices[current["id"]]=path
        pins[name] = dict(clip=clip,old=source,row=row,previous=previous,voices=voices)
    return pins


def stage_kept(project, pins, timing, plan):
    import shutil
    from .casting import verified
    current = read_json(project/"render.json")
    sources = {}
    for source in {p["previous"] for p in pins.values()}:
        spec = read_json(source/"render.json")
        prior = read_json(source/"scene.json")["shots"]
        lengths = {s["id"]:f for s,f in zip(prior,spec["timing"]["lengths"],strict=True)}
        sources[source] = spec,lengths,read_json(source/"opening-takes.json")
    folder = project/"kept"
    folder.mkdir(exist_ok=True)
    copies,rows = {},{}
    for shot,frames in zip(plan["shots"],timing["lengths"],strict=True):
        name = shot["id"]
        if name not in pins:
            continue
        pin = pins[name]
        old = pin["old"]
        source = pin["previous"]
        spec,old_frames,meta = sources[source]
        if (any(spec[k]!=current[k] for k in ("width","height")) or old_frames[old]!=frames or
                checksum(source/(old+"-camera.wav"))!=checksum(project/(name+"-camera.wav"))):
            raise incompatible_keep(name,"duration, recording or resolution")
        clip = folder/(name+".mp4")
        shutil.copyfile(pin["clip"],clip)
        verified(clip,pin["row"]["sha256"])
        rows[name] = dict(pin["row"],source="kept",seconds=0,revision=source.name,shot=old)
        for prefix in ("","end_"):
            key = prefix+old
            if key not in meta:
                continue
            record = dict(meta[key],seconds=0)
            photo = verified(source/"looks"/(key+".png"),record["sha256"])
            shutil.copyfile(photo,project/"looks"/(prefix+name+".png"))
            copies[prefix+name] = record
    dump(project/"kept.json",dict(images=copies,takes=rows))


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
    for model in (project/"looks").glob("model_*.png"):
        references[model.stem] = checksum(model)
    for key,record in recipe["shots"].items():
        # A --through plan run stops before the CPU product studio.
        for ref in record["references"]:
            if ref.startswith("model_") and ref not in references and not (project/"prop-views.json").exists():
                references[ref] = digest("planned",ref)
        references[key] = digest({k:v for k,v in record.items() if k!="references"},
                                 [references[name] for name in record["references"]])
    settings = {k:v for k,v in camera.items() if k not in ("cast_crops","shots","engine","guided_quality")}
    result = {}
    for shot in plan["shots"]:
        name = shot["id"]
        direction = camera["shots"][name]
        result[name] = {
            "wardrobe":shot["wardrobe"],"location":shot["place"],"prop":shot["props"],
            "prop staging":shot.get("objects"),"furniture":plan["state"]["places"][shot["place"]].get("furniture"),
            "seats":shot.get("seats"),
            "framing":[shot["camera"],shot.get("view"),shot.get("lens") or ""],
            "cast and prop references":{k:references[k] for k in direction["cast"]},
            "ending picture":references.get("end_"+name),"opening picture":references[name],"motion seed":direction["seed"],
            "motion guide":direction.get("guide"),"photo frames":direction.get("photo_frames",[0]),
            "performance direction":direction["prompt"],"H3 model":direction.get("model","ref2va"),
            "RefMod":references.get(direction.get("refmod")),
            "sample adapter":direction.get("adapter"),
            "visible speech":checksum(project/(name+"-camera.wav")),"duration":lengths[name],
            "camera settings":settings,
            "mix changes":[plan.get("editable_inputs",{}).get(field,{}).get(name)
                           for field in ("sfx","sfx_time")],
            "post crop":plan.get("editable_inputs",{}).get("crop",{}).get(name),
            "cut shift":plan.get("editable_inputs",{}).get("cut_shift",{}).get(name),
            "guided quality":camera.get("guided_quality","standard") if direction.get("guide") and direction.get("model")=="ref2va" else None,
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
        picture = set(changed)-{"soundtrack","location","wardrobe","framing","prop","mix changes","post crop","cut shift"}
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
    before = dependencies(previous) if previous else {}
    mapping = {}
    if previous:
        old = read_json(previous/"director.json").get("shots",[])
        lookup = {s["beat_id"]:s["id"] for s in old if "beat_id" in s}
        if lookup:
            shots = read_json(project/"director.json")["shots"]
            mapping = {s["id"]:lookup[s["beat_id"]] for s in shots if s.get("beat_id") in lookup}
            renamed = {v:k for k,v in mapping.items()}
            before = {renamed.get(k,"removed:"+k):v for k,v in before.items()}
    rows = changes(before,dependencies(project))
    if (project/"kept.json").is_file():
        for name in read_json(project/"kept.json")["takes"]:
            rows[name] = {"action":"keep","why":["locked to a verified take"]}
    dump(project/"changes.json",{"compared_to":previous.name if previous else None,
                                 "retained_shots":retained,"previous_names":mapping,"shots":rows})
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
        old = report.get("previous_names",{}).get(name,name)
        if row["action"]=="keep" or old not in before or name not in after or "opening picture" in row["why"]:
            continue
        if before[old]["sha256"]!=after[name]["sha256"]:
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


def guide_compatible(prior,stage,old,shot):
    if any(prior.get(k)!=stage.get(k) for k in ("width","height","fps","clay_mouth_flap")):
        return False
    def comparable(item):
        local = {k:v for k,v in item.items() if k not in ("id","beat_id","seed_id")}
        local["dialogue"] = [{k:v for k,v in line.items() if k!="id"} for line in item["dialogue"]]
        return local
    if comparable(old)!=comparable(shot):
        return False
    for group,keys in (("sets",[shot["set"]]),("cast",[*shot["actors"],*shot.get("hands",[])]),
                       ("props",{*shot["props"],*shot.get("objects",{})})):
        if any(stage[group].get(k)!=prior[group].get(k) for k in keys):
            return False
    return True


def stable_guides(previous,stage,generated,project):
    """Only reuse verified guides on unchanged shots with the same voice, cast and set."""
    if not previous or previous==project or not (previous/"blocking.json").exists():
        return {}
    prior = read_json(previous/"blocking.json")
    old = {s.get("beat_id",s["id"]):s for s in prior["shots"]}
    manifest = read_json(previous/"blocking"/"guides.json")["shots"]
    from pathlib import Path
    earlier = previous/"equivalent-guides.json"
    inherited = read_json(earlier) if earlier.exists() else {}
    chosen = {}
    for shot in stage["shots"]:
        name = shot["id"]
        before = old.get(shot.get("beat_id",name) if prior["shots"][0].get("beat_id") else name)
        if name not in generated or not before or not guide_compatible(prior,stage,before,shot):
            continue
        source = before["id"]
        ref = manifest[source]
        path = previous/"blocking"/ref["picture"]
        expected = ref["picture_sha256"]
        if source in inherited:
            prior_path = Path(inherited[source]["path"]).resolve()
            if prior_path.is_relative_to(previous.parent.resolve()) and prior_path.is_file():
                path,expected = prior_path,inherited[source]["sha256"]
        if (path.exists() and expected==checksum(path)
                and checksum(previous/(source+"-camera.wav"))==checksum(project/(name+"-camera.wav"))
                and expected!=checksum(generated[name])
                and same_guide(path,generated[name],shot["frames"])):
            chosen[name] = path
    if chosen:
        print("Reusing equivalent guides",", ".join(chosen),flush=True)
        dump(project/"equivalent-guides.json",{n:{"path":str(v),"sha256":checksum(v)} for n,v in chosen.items()})
    return chosen
