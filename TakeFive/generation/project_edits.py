"""Apply named edits to a saved production, without invoking direction or changing the source."""
from pathlib import Path
import re
import shutil

from takefive import projects,stage_edits
from takefive.casting import cast, load_actor, read_json
from takefive.finishing import checksum
from takefive.script import ROOT, dump
from takefive.story_audio import VOICES,CUES

# User-facing changes attach to roles, original line IDs, and stable beats.
FILES = {"recording":(".wav",".mp3"), "portrait":(".png",), "opening":(".png",),
         "ending":(".png",), "sfx":(".wav",),"music":(".wav",".mp3"),"prop_photo":(".png",)}
ROLE = ("cast","voice","portrait","wardrobe","wardrobe_from","appearance")
LINE = ("recording","line","delivery","line_voice","pause","cut_before")
BEAT = ("motion_prompt","photo_prompt","ending_prompt","opening","ending","retake","restage",
        "lens","hold","cut_shift","sfx","sfx_time","crop","keep","sound",*stage_edits.SHOTS)
OTHER = ("music","gain",*stage_edits.PROPS,*stage_edits.FIXTURES)
FIELDS = (*ROLE,*LINE,*BEAT,*OTHER)


def options(cli):
    group = cli.add_argument_group("Edits to a saved production")
    for name in FIELDS:
        if name not in ("cast","voice","recording","retake","restage","keep"):
            group.add_argument("--"+name.replace("_","-"),action="append",default=[],metavar="NAME=VALUE")
    group.add_argument("--forget-edit",action="append",default=[],metavar="FIELD=NAME",
                       help="Return this selection to the director's original choice")
    group.add_argument("--forecast",action="store_true",help="Check effects through the voiced guide, without rendering new photos or video")


def lookup(plan):
    shots = {}
    lines = {}
    for shot in plan["shots"]:
        for alias in (shot["id"],shot["beat_id"]):
            shots[alias] = shot["id"]
            for i,line in enumerate(shot["lines"],1):
                lines[f"{alias}-l{i}"] = line["id"]
                lines[line["id"]] = line["id"]
    return shots,lines


def _value(field, value, folder, library):
    value = value.strip()
    if not value or len(value)>4000:
        raise ValueError("An edit needs a nonempty value up to 4000 characters")
    if field=="keep" and not re.fullmatch("[0-9a-f]{16}",value):
        raise ValueError("Choose a retained 16-character revision ID for this take")
    if field in ("voice","line_voice") and value not in VOICES:
        raise ValueError(f"Unknown voice {value}. Choose an installed voice.")
    if field=="cast":
        return load_actor(library,value)[0]
    if field=="gain":
        if not 0<=float(value)<=3:
            raise ValueError("Use gain between 0 and 3")
        return float(value)
    if field=="pause":
        if not 0<=float(value)<=8:
            raise ValueError("Use 0 to 8 seconds for a pause before a line")
        return float(value)
    if field=="cut_shift":
        if not re.fullmatch(r"[+-]?\d{1,3}",value):
            raise ValueError("Move the cut by a signed number of whole frames")
        return int(value)
    if field=="sound" and value not in CUES:
        raise ValueError("Choose a cue from "+", ".join(CUES))
    if field in FILES:
        if ".png" in FILES[field]:
            from PIL import Image
            with Image.open(value) as image:
                if image.format!="PNG" or getattr(image,"n_frames",1)!=1:
                    raise ValueError("Choose one PNG photograph")
                image.verify()
        return projects.attach(folder,Path(value),FILES[field])
    if field in ("retake","restage","lens"):
        lo,hi = (18,100) if field=="lens" else (0,2**48-1)
        if not value.isdigit() or not lo<=int(value)<=hi:
            raise ValueError(f"{field} must be an integer from {lo} to {hi}")
        return int(value)
    if field=="crop":
        row = [float(v) for v in value.split(",")]
        if len(row)!=4:
            raise ValueError("Supply left,top,width,height for the crop")
        x,y,w,h=row
        if not (0<=x<x+w<=1 and 0<=y<y+h<=1):
            raise ValueError("The crop must fit the picture")
        return row
    if field in ("sfx_time","hold"):
        low = .75 if field=="hold" else 0
        if not low<=float(value)<=15:
            raise ValueError(f"Choose a time between {low} and 15 seconds")
        return float(value)
    if field=="delivery" and value not in ("early","tight","after_beat"):
        raise ValueError("Choose early, tight, or after_beat")
    return stage_edits.setting(field,value)


def edit(folder,info,args,root=projects.PROJECTS):
    raw = [(f,a) for f in FIELDS if f!="keep" for a in getattr(args,f,[])]
    for item in getattr(args,"keep",[]):
        name,_,version = item.partition("@")
        if not version:
            if not info.get("published"):
                raise ValueError("Render a complete movie before keeping a take")
            version = projects.revision(folder,info,"published").name
        raw.append(("keep",name+"="+version))
    forget = getattr(args,"forget_edit",[])
    if not raw and not forget:
        return info
    plan = read_json(projects.revision(folder,info,"origin")/"director.json")
    shots,lines = lookup(plan)
    edits = {k:dict(v) for k,v in info["edits"].items()}

    def target(field,key):
        if field=="wardrobe_from":
            role,_,beat = key.rpartition("@")
            if role in plan["state"]["people"] and beat in shots:
                return role+"@"+shots[beat]
            raise ValueError("Change a costume from a chosen beat with --wardrobe-from ROLE@BEAT=OUTFIT")
        if field in ROLE and key in plan["state"]["people"]:
            return key
        if field in LINE and key in lines:
            return lines[key]
        if field in BEAT and key in shots:
            return shots[key]
        if field=="music" and key=="film" or field=="gain" and key in ("music","speech","effects"):
            return key
        production=plan.get("production",{})
        if field in stage_edits.PROPS and key in production.get("set",{}).get("objects",{}):
            return key
        if field in stage_edits.FIXTURES and key in production.get("room",{}).get("fixtures",{}):
            return key
        raise ValueError(f"Unknown {field} target {key}")
    for item in forget:
        field,_,key = item.partition("=")
        field = field.replace("-","_")
        name = target(field,key)
        if field in edits:
            edits[field].pop(name,None)
            if not edits[field]:
                del edits[field]
    for field,item in raw:
        key,_,value = item.partition("=")
        name = target(field,key)
        changed = _value(field,value,folder,args.library)
        if field=="crop":
            if "published" not in info:
                raise ValueError("Select a finished take before cropping it")
            selected = read_json(projects.revision(folder,info,"published")/"take-selection.json")
            take = selected["attempts"][name][selected["selected"][name]]
            changed = dict(crop=changed,for_take=take["sha256"])
        edits.setdefault(field,{})[name] = changed
    for name in edits.get("keep",{}):
        if any(name in edits.get(field,{}) for field in ("retake","restage")):
            raise ValueError(f"{name} is kept. Clear its keep or new seed first.")
    if set(edits.get("portrait",{})) & set(edits.get("cast",{})):
        raise ValueError("Choose a library actor or a new portrait for a role. Clear the other edit first.")
    if edits.get("cut_before"):
        for i,s in enumerate(plan["shots"]):
            for line in s["lines"]:
                k=line["id"]
                if k in edits["cut_before"]:
                    tail=edits["cut_before"][k]
                    if tail=="off":
                        continue
                    text=edits.get("line",{}).get(k,line["text"])
                    if (i+1==len(plan["shots"]) or line!=s["lines"][-1] or
                            line["speaker"] in plan["shots"][i+1]["visible"] or
                            len(text)<=len(tail) or not text.endswith(tail) or not text[-len(tail)-1].isspace()):
                        raise ValueError("Cut on the exact final words of a line followed by a listener angle")
    return projects.save_edits(folder,info,edits,root=root) if edits!=info["edits"] else info


def plan_for(args):
    from takefive.screenplay import tag
    origin,edits = args.saved_project,args.project_edits
    plan = read_json(origin/"director.json")
    state = plan["state"]
    voices = dict(edits.get("voice",{}))
    # Recasting is independent of the character's speaking voice.
    for name in edits.get("cast",{}):
        voices.setdefault(name,state["people"][name]["voice"])
    sources = cast(plan,args.library,edits.get("cast",{}),voices,origin)
    for name,text in edits.get("appearance",{}).items():
        state["people"][name]["appearance"] = text
        for key in list(sources):
            if key.startswith(("look_"+tag(name)+"_","angle_"+tag(name)+"_")):
                del sources[key]
        if name not in edits.get("cast",{}):
            sources.pop(state["people"][name]["portrait"],None)
            state["people"][name].pop("actor",None)
        state["people"][name].pop("views",None)
    for name,key in edits.get("prop_photo",{}).items():
        sources["prop_"+tag(name)]=projects.imported(args.work_folder,key)
    for name in edits.get("prop_description",{}):
        if name not in edits.get("prop_photo",{}):
            sources.pop("prop_"+tag(name),None)
    for role,asset in edits.get("portrait",{}).items():
        person = state["people"][role]
        person.pop("actor",None)
        person.pop("views",None)
        for key in list(sources):
            if key.startswith(("look_"+tag(role)+"_","angle_"+tag(role)+"_")):
                del sources[key]
        sources[person["portrait"]] = projects.imported(args.work_folder,asset)
    state["references"] = {key:checksum(file) for key,file in sources.items()}
    costumes = dict(edits.get("wardrobe",{}))
    for shot in plan["shots"]:
        key = shot["id"]
        for item,value in edits.get("wardrobe_from",{}).items():
            role,_,start = item.rpartition("@")
            if key==start:
                costumes[role] = value
        for role,value in costumes.items():
            state["people"][role]["wardrobe"] = value
            for group in ("wardrobe","costumes"):
                if role in shot.get(group,{}):
                    shot[group][role] = value
            if shot.get("partner")==role:
                shot["foreground"] = value
        if key in edits.get("lens",{}):
            if plan.get("production"):
                shot["manual_lens"]=True
            shot.setdefault("direction",{})["lens"] = str(edits["lens"][key])
        if key in edits.get("hold",{}):
            shot["seconds"] = edits["hold"][key]
        if key in edits.get("sfx_time",{}):
            shot["sfx_time"] = edits["sfx_time"][key]
        if key in edits.get("sound",{}):
            cue=edits["sound"][key]
            if shot.get("effects"):
                shot["effects"][0]["cue"]=cue
            elif shot.get("interval"):
                shot["effects"]=[dict(event=shot["interval"],cue=cue)]
            else:
                shot["cue"]=cue
        for line in shot["lines"]:
            ident = line["id"]
            if ident in edits.get("line_voice",{}):
                line["voice"]=edits["line_voice"][ident]
            if ident in edits.get("pause",{}):
                line["pause"]=edits["pause"][ident]
            cut=edits.get("cut_before",{}).get(ident)
            if cut=="off":
                line.pop("cut_before",None)
                line["delivery"]="early"
                shot["seconds"]=edits.get("hold",{}).get(key,shot.get("uncut_seconds",shot["seconds"]))
            elif cut:
                line.update(delivery="across_cut",cut_before=cut)
                shot["seconds"]=.75
            if ident in edits.get("line",{}):
                text = edits["line"][ident]
                if line.get("cut_before") and not text.endswith(line["cut_before"]):
                    raise ValueError("Change the reaction cut to the new final words or set it to off first.")
                line["text"] = text
                line.pop("spoken_text",None)
            if ident in edits.get("delivery",{}):
                if line.get("cut_before"):
                    raise ValueError("Keep the timed reaction cut for this line")
                line["delivery"] = edits["delivery"][ident]
    stage_edits.apply(plan,edits)
    plan["editable_inputs"] = edits
    for shot in plan["shots"]:
        if ("sfx_time" in shot and not shot.get("effects") and shot["cue"]=="none"
                and shot["id"] not in edits.get("sfx",{})):
            raise ValueError("Choose a sound before editing its start time")
    return plan,sources


def apply_pictures(project, args, stills, motion):
    """Keep camera bindings intact when the user changes the photographic or acting direction."""
    edits = args.project_edits
    for target,prefix in (("photo_prompt",""),("ending_prompt","end_")):
        for name,text in edits.get(target,{}).items():
            image = prefix+name
            if image not in stills["shots"]:
                raise ValueError(f"No such photograph {image}. Supply a replacement image instead.")
            stills["shots"][image]["prompt"] += "\nDirector's changes: "+text
    for name,text in edits.get("motion_prompt",{}).items():
        take = motion["shots"][name]
        take["prompt"] += "\nPerformance direction: "+text
        if take.get("speech_retry"):
            take["speech_retry"] += "\nPerformance direction: "+text
    for target,prefix in (("opening",""),("ending","end_")):
        for name,asset in edits.get(target,{}).items():
            source = projects.imported(args.work_folder,asset)
            image = prefix+name
            if image not in stills["shots"]:
                raise ValueError(f"{image} is not present. Choose a shot with an ending photograph.")
            stills["shots"][image]["import_sha256"] = source.stem
            shutil.copyfile(source,project/"looks"/(image+".png"))


def endpoint_warnings(project, source=None):
    """Advise on imported pairs in a locked view. Keep the user's selections intact."""
    recipes = project/"opening-frames.json"
    if not recipes.is_file() or not (project/"motion.json").is_file():
        return []
    stills = read_json(recipes)["shots"]
    if not any(photo.get("import_sha256") for photo in stills.values()):
        return []
    from physical_photos import photo_difference
    issues = []
    for name,take in read_json(project/"motion.json")["shots"].items():
        keys = (name,"end_"+name)
        if not take.get("locked_camera") or any(k not in stills for k in keys):
            continue
        if not any(stills[k].get("import_sha256") for k in keys):
            continue
        images = []
        preview = False
        for k in keys:
            path = project/"looks"/(k+".png")
            if source and not path.is_file() and not stills[k].get("import_sha256"):
                path = source/"looks"/path.name
                preview = True
            if path.is_file():
                images.append(path)
        if len(images)!=2:
            continue
        diff = photo_difference(*images)
        # A hand crossing a large area is normal. Only flag a broad, strong change.
        if float(diff.mean())>=60 and float((diff>30).mean())>=.65:
            message = "Possible jump in a locked shot. Check the framing and lighting of both photos in Picture."
            if preview:
                message += " Compared with the previous photo until its replacement renders."
            issues.append(dict(shot=name,issue=message))
    return issues


def earlier_eyelines(project,source):
    """Check older unsigned face reports before promising reuse. Keep the earlier cut read-only."""
    import subprocess
    from takefive.production import staging
    runtime=ROOT/"runtime"
    path=source/"visible-faces.json"
    if (source==project or not path.is_file() or not (source/"production.json").is_file()
            or not (runtime/"sync/python.exe").is_file()):
        return {}
    if not any("turn" in f and "signed_turn" not in f for f in read_json(path).values()):
        return {}
    import performance
    try:
        with staging(project) as tmp:
            faces=performance.check_openings(source,runtime,report=tmp/"previous-faces.json")
    except (OSError,subprocess.CalledProcessError):
        print("Previous face check incomplete. The new opening photos will be checked at render time.",flush=True)
        return {}
    images=read_json(project/"opening-frames.json")["shots"]
    return {n:r["direction_warning"] for n,r in faces.items() if r.get("direction_warning")
            and n in images and not images[n].get("import_sha256")}


def pending_scale_checks(project,source):
    from physical_photos import scale_candidate
    report=source/"transfer-review.json"
    if not report.is_file() or not (project/"blocking.json").is_file():
        return set()
    earlier=read_json(report)
    recipes=read_json(project/"opening-frames.json")["shots"]
    return {s["id"] for s in read_json(project/"blocking.json")["shots"]
            if s["id"] in earlier and scale_candidate(s["id"],s.get("physical",{}),earlier[s["id"]],recipes)}


def forecast(project, source, protected=()):
    from inspect_take import early_speech
    from takefive.reuse import checked_take
    comparison = read_json(project/"changes.json")
    rows = comparison["shots"]
    run = read_json(source/"run.json") if (source/"run.json").is_file() else {}
    selected = read_json(source/"take-selection.json") if (source/"take-selection.json").is_file() else {}
    times,unverified = {},[]
    eyelines=earlier_eyelines(project,source) if run else {}
    sizes=pending_scale_checks(project,source).difference(protected)
    motion=read_json(project/"motion.json")["shots"] if (project/"motion.json").is_file() else {}
    for name,row in rows.items():
        if row["action"] in ("omit","keep"):
            continue
        old=comparison.get("previous_names",{}).get(name,name)
        index=selected.get("selected",{}).get(old)
        attempts=selected.get("attempts",{}).get(old,[])
        take=attempts[index] if type(index) is int and 0<=index<len(attempts) else {}
        if take.get("seconds"):
            times[name]=take["seconds"]
        if row["action"] in ("reuse","edit only"):
            # A rehearsal can have identical inputs but no footage. A sample can
            # cover just one shot. Never promise a prior take we cannot verify.
            if not take.get("sha256") or not checked_take(selected,index,old,take["sha256"],source):
                unverified.append(name)
                row["action"]="check render cache"
                row.setdefault("why",[]).append("no verified prior take")
            elif old in eyelines and old==name:
                row["action"]="check render cache"
                row.setdefault("why",[]).append(eyelines[name])
                print("Check",name,eyelines[name],flush=True)
            elif old==name and name in sizes:
                row["action"]="check render cache"
                row.setdefault("why",[]).append("compare resting object size against Blender")
                print("Check",name,row["why"][-1],flush=True)
            else:
                first=attempts[0]
                check=first.get("inspection",{})
                if ((len(attempts)==1 or "first_voiced" not in check.get("dialogue",{}))
                        and early_speech(motion.get(name,{}),check,forecast=True)):
                    row["action"]="check render cache"
                    row.setdefault("why",[]).append("recheck early speech against the recorded lead")
                    print("Check",name,row["why"][-1],flush=True)
    affected = [n for n,r in rows.items() if r["action"] not in ("reuse","keep","omit","edit only")]
    count = len(rows)
    estimate = sum(times[n] for n in affected) if all(n in times for n in affected) else None
    warnings = endpoint_warnings(project,source)
    for warning in warnings:
        print("Check",warning["shot"],warning["issue"],flush=True)
    details = dict(shots=rows,possible_motion=affected,unverified_motion=unverified,
                   prior_motion_seconds=estimate,photo_warnings=warnings,
                   baseline=source.name,previous_render_seconds=run.get("seconds_to_render"))
    dump(project/"forecast.json",details)
    if unverified:
        print("No verified prior take for",", ".join(unverified)+". Matching cached clips can still be reused.",flush=True)
    print(f"Motion to check: {len(affected)} of {count} shots",flush=True)
    if estimate is not None:
        print(f"Previous motion for those shots took {estimate:.1f}s. Cached work may be faster.",flush=True)
    return details


def render(folder,info,args):
    import episodes
    origin = projects.revision(folder,info,"origin")
    settings = info["settings"]
    edits = info["edits"]
    args.work_folder,args.saved_project,args.project_edits = folder,origin,edits
    args.edit_reference = projects.revision(folder,info,"published" if "published" in info else "latest")
    args.series,args.episode = info["series"],info["episode"]
    args.out = ROOT/"output"/"series"
    args.previous_revision = projects.revision(folder,info,"previous") if info.get("previous") else None
    args.defer_publication = True
    args.director_model = None
    args.scene_director = args.studio = False
    args.seed,args.preview = settings["seed"],settings["preview"]
    args.lip_sync = settings["lip_sync"]
    args.style = settings.get("style",args.style)
    if projects.changed_stage(folder,info):
        args.blend = folder/"stage.blend"
    key = projects.edit_key(folder,info)
    previous_run = read_json(origin/"run.json") if (origin/"run.json").is_file() else {}
    pins = edits.get("keep",{})
    args.keep = [f"{k}@{v}" for k,v in pins.items()]
    for field in ("retake","restage"):
        values = {**previous_run.get(field+"s",{}),**edits.get(field,{})}
        values = {k:v for k,v in values.items() if k not in pins}
        setattr(args,field,[f"{k}={v}" for k,v in values.items()])
    recordings = {k:projects.imported(folder,v) for k,v in edits.get("recording",{}).items()}
    for item in read_json(origin/"dialogue.json"):
        if item["source"]=="recording":
            recordings.setdefault(item["id"],origin/"voices"/(item["id"]+".wav"))
    args.recording = [f"{k}={v}" for k,v in recordings.items()]
    args.sounds = {k:projects.imported(folder,v) for k,v in edits.get("sfx",{}).items()}
    if "music" in edits:
        args.sounds["music"]=projects.imported(folder,edits["music"]["film"])
    if "gain" in edits:
        args.sounds["gain"]=edits["gain"]
    if args.forecast:
        args.through = "guides"
    result = episodes.run((origin/"input.txt").read_text(encoding="utf8"),args)
    if args.sample or args.forecast:
        print(result)
        return result
    projects.accept(folder,info,args.render_folder,key)
    return result
