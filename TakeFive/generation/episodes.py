"""Portrait episodes through Make-Film. One immutable output per set of creative inputs."""
from pathlib import Path
import os
import re
import shutil
import time

import opening_frames
import performance
import h3
from steering import episode as blocking
from render_cost import measure
from takefive import reuse
from story_pictures import episode_recipes, match_blocking, SERIAL_STYLE, STYLE
from takefive.casting import assign_views, cast, freeze, load_actor, materialize, read_json, save_actor
from takefive.director import draft, reverse_views
from takefive.extension import prefix, prepend
from takefive.finishing import checksum, finish, sample, write_shot_list
from takefive.production import staging, verify_film
from takefive.screenplay import casting_notes, from_draft, prose_input, screenplay, tag
from takefive.script import ROOT, WORK, digest, dump
from takefive.story_audio import write_performances


def options(cli):
    group = cli.add_argument_group("Vertical episodes")
    group.add_argument("--studio",action="store_true",
                       help="Direct locally with speech handles and installed word timing")
    group.add_argument("--align-words",action="store_true",help="Time word cuts and caption phrases with local Whisper")
    group.add_argument("--engine",choices=["safe","batch"],help="Group H3 jobs with batch (preview default), or release between shots with safe")
    group.add_argument("--guided-quality",choices=["standard","detail"],default="standard",help="Six-step guided dialogue experiment")
    group.add_argument("--classic-timing",action="store_true",help="Replay original Piper pacing and ordinal seeds")
    group.add_argument("--quiet-guide",action="store_true",help="Keep proxy lips at rest in Blender steering")
    group.add_argument("--bookends",action="store_true",
                       help="Use both Blender camera endpoints for each shot, including local-only runs")
    group.add_argument("--director-model",choices=["local","deepseek/deepseek-v4-flash-0731","qwen/qwen3.8-flash"],
                       help="Use local Qwen, or a budgeted OpenRouter model for text direction")
    group.add_argument("--gpu-layers",type=int,default=0,help="Layers to offload in a GPU-enabled llama-completion build")
    group.add_argument("--production-director",action="store_true",
                       help="Plan the physical performance and layout from prose. Included in --editable.")
    group.add_argument("--scene-director",action="store_true",help="Plan acting, coverage and pacing from screenplay beats")
    group.add_argument("--follow-blender",action="store_true",
                       help="Use Blender cameras, projected eyelines and motion guides for all new shots")
    group.add_argument("--director-budget",type=float,default=0.,help="Cumulative USD limit for scene direction including prior camera receipts")
    group.add_argument("--sample-lora",type=Path,help="Compare one local H3 .safetensors adapter on --sample only")
    group.add_argument("--keep",action="append",default=[],metavar="BEAT[@REVISION]",
                       help="Keep a verified performance from this episode, defaulting to its current revision")
    group.add_argument("--refmod",action="append",default=[],metavar="BEAT",
                       help="Experiment with a compressed portrait on a single-actor REF2VA shot")
    group.add_argument("--speech-handles",action="append",default=[],metavar="SHOT",
                       help="Render extra animation around native dialogue and trim to the edit. Use a shot, beat or all.")
    group.add_argument("--reuse-unchanged",action="store_true",help="Keep matching saved decisions and replan affected beats locally")
    group.add_argument("--reuse-direction",type=Path,help="Keep lenses and pose notes from a previous director.json with matching cuts")
    group.add_argument("--director-key-file",type=Path,help="OpenRouter key or env file")
    group.add_argument("--vertical", action="store_true",help="Direct a paragraph as a portrait episode")
    group.add_argument("--series",help="Series name. Reuse the preceding episode's cast and sets.")
    group.add_argument("--episode",type=int,default=1,help="Episode number, starting at 1")
    group.add_argument("--extend",type=Path,metavar="REVISION",help="Append this script to a finished revision")
    group.add_argument("--preview",action="store_true",help="Generate at 352x640, master at 360x640")
    group.add_argument("--score",action="store_true",help="Deliver the stereo phone mix without text on the picture")
    group.add_argument("--social",action="store_true",help="Also deliver phone captions and an original suspense score")
    group.add_argument("--lip-sync",choices=["auto","native","musetalk"],default="auto",
                       help="Use native H3 dialogue by default. Select musetalk for the legacy mouth pass.")
    group.add_argument("--through",choices=["plan","guides","frames","film"],default="film",
                       help="Stop after planning, the voiced Blender cut, stills or final export")
    group.add_argument("--blocking",type=Path,help="Use an edited blocking.json for shot lengths, actor marks and poses")
    group.add_argument("--framing",type=Path,help="Apply take-specific crop, moving_region or reaction_lead edits")
    group.add_argument("--blend",type=Path,help="Use an edited stage.blend with matching camera cuts")
    group.add_argument("--sample",metavar="shot001",
                       help="Render one shot with the production sound. Do not publish a new episode.")
    group.add_argument("--library",type=Path,default=ROOT/"output"/"actors")
    group.add_argument("--list-actors",action="store_true")
    group.add_argument("--turnaround",action="append",metavar="ROLE",default=[],
                       help="Generate missing three-quarter portraits for one role or all")
    for flag,example in [("cast","Role=performer[@version]"),("save-actor","Role=performer"),
                         ("actor-view","Role.left=portrait.png"),
                         ("guide","BEAT=blender|off|steering.mp4"),
                         ("voice","Role=voice"),("recording","shot001-l1=audio.wav"),
                         ("retake","shot001=seed"),("restage","shot001=seed")]:
        group.add_argument("--"+flag,action="append",default=[],metavar=example)


def pairs(values):
    result = {}
    for value in values:
        key,sep,val = value.partition("=")
        if not sep or not key or not val or key in result:
            raise ValueError(f"Expected one assignment per key, got {value!r}")
        result[key]=val
    return result


def episode_root(args):
    if not 1<=args.episode<=9999:
        raise ValueError("Episode numbers start at 1 and go up to 9999")
    return args.out.resolve()/tag(args.series or "standalone")/f"e{args.episode:02}"


def current(folder):
    pointer = folder/"current.json"
    if not pointer.exists():
        raise ValueError(f"No completed episode in {folder}")
    version = read_json(pointer)["version"]
    if not re.fullmatch(r"[0-9a-f]{16}",version):
        raise ValueError("Invalid episode revision")
    return folder/version


def publish(project):
    with staging(project.parent) as temp:
        dump(temp/"current.json",{"version":project.name})
        os.replace(temp/"current.json",project.parent/"current.json")


def deliver(project, args):
    path = project/"film.mp4"
    if args.through=="film":
        if args.social or args.score:
            from takefive.social import export
            path = export(project,args.episode,overlay=args.social)
        if (project/"scene.json").exists():
            from takefive.review import review
            from takefive.dailies import write
            print("Checking picture, voices and timing.",flush=True)
            report = review(path)
            if report["picture_warnings"]:
                raise ValueError(f"Check these frames before sharing the film: {report['picture_warnings']}")
            # The episode launcher adds verified cast selectors to the review
            # after it saves the actors, before it publishes the Watch link.
            if not getattr(args,"defer_publication",False):
                print("Review",write(project,path),flush=True)
        if not getattr(args,"defer_publication",False):
            publish(project)
    return path


def library_action(args, project=None):
    if args.list_actors:
        for path in sorted(args.library.glob("*/current.json")):
            print(f'{path.parent.name}@{read_json(path)["version"]}')
    for role,actor in pairs(args.save_actor).items():
        print("Saved",save_actor(project or current(episode_root(args)),args.library,role,actor))


def compile_script(story, args, previous, offset=0):
    prior = read_json(previous/"continuity.json") if previous else None
    story,requested,portraits = casting_notes(story)
    assigned, voices = {**requested,**pairs(args.cast)}, pairs(args.voice)
    prose = prose_input(story,prior)
    performers = {}
    for role in (assigned if prose is not None else requested):
        try:
            version,info,_ = load_actor(args.library,assigned[role])
        except FileNotFoundError as exc:
            raise ValueError(f"Cannot find the saved actor {assigned[role]} for {role}. Run Make-Film.cmd --list-actors.") from exc
        assigned[role] = version
        performers[role] = {k:info[k] for k in ("appearance","voice")}
    if prose is None:
        if getattr(args,"floor_plan",None):
            raise ValueError("Attach a floor plan to a prose script with --editable. A marked screenplay already owns its staging.")
        plan = screenplay(story,prior,offset=offset,performers=performers)
        for role in requested:
            voices.setdefault(role,plan["state"]["people"][role]["voice"])
        # Old saved direction includes the original ordinal-dependent default lens.
        saved = read_json(args.reuse_direction).get("scene_direction",{}) if getattr(args,"reuse_direction",None) else {}
        if not getattr(args,"classic_timing",False) and (not saved or (saved.get("version",1)>1 and not saved.get("legacy_seeds"))):
            for shot in plan["shots"]:
                if not shot.get("camera_lock") and any(l["mode"]=="onscreen" for l in shot["lines"]):
                    shot["camera"] = "medium" if int(digest(shot["beat_id"])[:4],16)%3==1 else "close"
    elif getattr(args,"production_director",False):
        from takefive.production_plan import direct
        story,prior = prose
        plan = direct(story,args,prior,performers,voices)
    else:
        story,prior = prose
        context = None if not prior else {k:prior[k] for k in ("people","places","history","props")}
        if context:
            context["history"] = context["history"][-2:]
            context["props"] = {n:{k:p[k] for k in ("appearance","owner")} for n,p in context["props"].items()}
            # A stored camera plate is not an extra location or a script fact.
            context["places"] = {k:{"appearance":v["appearance"]} for k,v in context["places"].items()}
        for role,voice in voices.items():
            performers.setdefault(role,{})["voice"] = voice
        planned = draft(story,args.shots,args.seed,WORK/"story-plans",continuity=context or {},performers=performers)
        plan = from_draft(planned,prior,offset=offset)
    if "production" not in plan:
        reverse_views(plan,args.seed,WORK/"story-plans",use_planner=prose is not None)
    sources = cast(plan,args.library,assigned,voices,previous)
    assign_views(plan,sources,getattr(args,"turnaround",[]) or portraits,pairs(getattr(args,"actor_view",[])))
    if previous:
        # A selective retake can change the preceding edit while leaving its
        # continuity state identical. Keep the lineage in the episode key,
        # outside the individual picture, motion and voice cache keys.
        plan["continued_from"] = previous.name
    return plan,sources


def bind_shots(plan,args):
    """Translate beat names once. Keep numeric names for existing files and editors."""
    aliases = {s["beat_id"]:s["id"] for s in plan["shots"]}
    def resolve(label):
        return aliases.get(label.removeprefix("beat:"),label)
    for field in ("retake","restage","guide","recording"):
        resolved = []
        for key,value in pairs(getattr(args,field,[])).items():
            if field=="recording" and (m:=re.fullmatch(r"(.+)(-l\d+)",key)):
                key = resolve(m[1])+m[2]
            else:
                key = resolve(key)
            resolved.append(key+"="+value)
        setattr(args,field,resolved)
    if args.sample:
        args.sample = resolve(args.sample)
    args.speech_handles = [resolve(k) for k in getattr(args,"speech_handles",[])]
    args.keep_sources = {}
    for item in getattr(args,"keep",[]):
        token,sep,version = item.partition("@")
        name = resolve(token)
        if name in args.keep_sources or sep and not re.fullmatch("[0-9a-f]{16}",version):
            raise ValueError("Use one --keep BEAT or --keep BEAT@REVISION per shot")
        args.keep_sources[name] = version
    args.keep = list(args.keep_sources)
    # The same shot controls work on an Explorer drop. Explicit CLI trials
    # take precedence and kept takes retain their own original inputs.
    supplied = {k:pairs(getattr(args,k)) for k in ("guide","restage","retake")}
    if plan.get("follow_blender") or getattr(args,"follow_blender",False):
        if any(v!="blender" for v in supplied["guide"].values()):
            raise ValueError("--follow-blender conflicts with an external or disabled --guide")
        plan["follow_blender"] = True
        for shot in plan["shots"]:
            name = shot["id"]
            if name not in args.keep_sources and name not in supplied["guide"]:
                args.guide.append(name+"=blender")
                supplied["guide"][name] = "blender"
    for shot in plan["shots"]:
        name = shot["id"]
        for option,value in shot.pop("production",{}).items():
            if name not in args.keep_sources and name not in supplied[option]:
                getattr(args,option).append(name+"="+value)
    args.refmod = [resolve(k) for k in getattr(args,"refmod",[])]
    framing = {}
    if getattr(args,"framing",None):
        import json
        raw = json.loads(args.framing.read_text(encoding="utf-8-sig"))
        if not isinstance(raw,dict):
            raise ValueError("Framing needs an object keyed by shot or beat")
        for key,row in raw.items():
            shot = resolve(key)
            if (shot not in aliases.values() or shot in framing or not isinstance(row,dict)
                    or not re.fullmatch("[0-9a-f]{64}",str(row.get("for_take","")))
                    or not set(row)<={"for_take","crop","moving_region","reaction_lead"}):
                raise ValueError(f"Check framing and for_take SHA-256 for {key}")
            framing[shot] = row
    return framing


def seeds(values, names):
    result = {key:int(value) for key,value in pairs(values).items()}
    for key, value in result.items():
        if key not in names or not 0<=value<2**48:
            raise ValueError(f"Use a known shot and a nonnegative 48-bit seed. Received {key}={value}")
    return result


def camera_notes(plan,args):
    from steering.openrouter_client import OpenRouter, CloudPlanner
    from takefive.director import record,choice,TEXT
    import json
    director = CloudPlanner(OpenRouter(args.director_key_file),args.director_model)
    fields,beats = {},[]
    for shot in plan["shots"]:
        lenses = {"wide":["31","32","35"],"medium":["40","44","48"],
                  "close":["52","56","58"],"insert":["39","41","43"]}
        fields[shot["id"]] = record(lens=choice(lenses[shot["camera"]]),ending=TEXT)
        beats.append({k:shot.get(k) for k in ("id","place","visible","camera","view","lens","action")})
    def check(data):
        if any(not 3<=len(row["ending"])<=420 for row in data.values()):
            raise ValueError("Expected a concise physical end pose for each cut")
    prompt = ("Direct this vertical drama for Blender. Return a focal length in mm and one short visual sentence "
              "describing the final pose for each cut. Keep lenses constant on returning angles. Preserve positions, "
              "background landmarks, clothing, skin tones and eyelines, only the camera changes sides. "
              "Use only visible people. Inserts show hands and object only. No dialogue or camera instructions in ending.")
    text = json.dumps({"shots":beats,"locations":{k:v["appearance"] for k,v in plan["state"]["places"].items()}})
    result = director.ask(prompt,text,record(**fields),args.seed,WORK/"camera-notes",2048,check,
                          budget=getattr(args,"director_budget",0.))
    print("Camera plan usage",director.receipts[-1]["usage"].get("cost"),flush=True)
    return result


def saved_direction(plan, path):
    previous = read_json(path)["shots"]
    def layout(shots):
        return [(s["id"],s["camera"],s["place"],s["visible"]) for s in shots]
    if layout(previous)!=layout(plan["shots"]) or not all(s.get("direction") for s in previous):
        raise ValueError("Reuse direction requires a directed episode with matching shots, views, places and cast")
    return {s["id"]:{k:s["direction"][k] for k in ("ending","lens")} for s in previous}


def studio_options(args):
    """Use the normal episode path and make local direction a single opt-in choice."""
    from copy import copy
    from takefive import alignment
    opts = copy(args)
    opts.scene_director = True
    if opts.director_model and opts.director_model!="local":
        raise ValueError("The studio preset uses local direction. Remove --studio to select a remote director.")
    if not opts.reuse_direction or opts.reuse_unchanged:
        opts.director_model = "local"
    if not opts.speech_handles and opts.lip_sync!="musetalk":
        opts.speech_handles = ["all"]
    if not opts.align_words:
        opts.align_words = (alignment.HOME/"base.en.pt").is_file()
    print("Studio director",opts.director_model or "saved","/ word timing",
          "Whisper" if opts.align_words else "reference reading",flush=True)
    return opts


def run(story,args):
    from takefive.director import acceleration
    from takefive import allowance
    if getattr(args,"studio",False):
        args = studio_options(args)
    with acceleration(getattr(args,"gpu_layers",0)),allowance.enable(args,story):
        try:
            return produce(story,args)
        finally:
            project=getattr(args,"render_folder",None)
            if project and not (project/"run.json").is_file():
                allowance.snapshot(project)


def photo_candidates(stage, explicit):
    """Only automatically guided, stationary singles may drop the guide on retry."""
    result = set()
    for shot in stage["shots"]:
        camera = shot["camera"]
        if (shot["id"] in explicit or not shot["use_guide"] or shot["props"]
                or camera["view"] not in ("medium","close") or camera["move"]!="still"
                or len(shot["actors"])!=1):
            continue
        actor = next(iter(shot["actors"].values()))
        if actor["action"]=="talk" and actor["from"]==actor["to"] and not actor.get("typing"):
            result.add(shot["id"])
    return result


def planning_uses_gpu(args,layers):
    """Only raster floor plans can ask the vision model for help during direction."""
    if layers:
        return True
    if not getattr(args,"production_director",False):
        return False
    if os.environ.get("TAKEFIVE_DIRECTION_DEVICE","").lower()!="cpu":
        return True
    sketch = getattr(args,"floor_plan",None)
    return (bool(sketch) and Path(sketch).suffix.lower()!=".json" and
            os.environ.get("TAKEFIVE_VISION") not in ("cpu","no","off","0"))


def same_anchored_guide(previous,take):
    """A manual Blender edit owns the pose unless this exact clip already used anchors."""
    source=take.get("guide",{}).get("source")
    return bool(source and source==previous.get("guide",{}).get("source") and
                len(previous.get("photo_frames",()))>1)


def produce(story, args):
    from contextlib import nullcontext
    from takefive.director import LAYERS
    from episode_guides import episode_guides
    from make_film import choose_takes, exclusive, inputs_signature
    # Direction and rehearsal can take a long time. Load the cooperating
    # photo modules together, before a change on disk can split their versions.
    from takefive import prop_photos
    from physical_photos import dress, review_transfers
    started = time.monotonic()
    runtime = ROOT/"runtime"
    folder = episode_root(args)
    width,height = (360,640) if args.preview else (576,1024)
    if args.extend:
        previous = args.extend.resolve()
        base = prefix(previous,width,height)
    elif hasattr(args,"previous_revision"):
        previous,base = args.previous_revision,None
    else:
        previous = current(folder.parent/f"e{args.episode-1:02}") if args.episode>1 else None
        base = None
    if getattr(args,"director_model",None)=="local":
        args.scene_director = True
    if getattr(args,"reuse_unchanged",False) and not args.reuse_direction:
        args.reuse_direction = current(folder)/"director.json"
    def planning_slot():
        if not planning_uses_gpu(args,LAYERS.get()):
            return nullcontext()
        queue = WORK/"story-gpu"
        queue.mkdir(parents=True,exist_ok=True)
        return exclusive(queue)
    saved = getattr(args,"saved_project",None)
    if saved:
        import project_edits
        plan,sources = project_edits.plan_for(args)
        args.align_words = plan.get("align_words",False)
        args.guided_quality = plan.get("guided_quality","standard")
        args.engine = args.engine or plan.get("engine")
    else:
        with planning_slot():
            plan, sources = compile_script(story,args,previous,len(base[2]["shots"]) if base else 0)
    framing = bind_shots(plan,args)
    if saved:
        framing.update(args.project_edits.get("crop",{}))
    if plan.get("follow_blender"):
        args.scene_director = True
    written_ends = {s["id"] for s in plan["shots"] if "end_frame_note" in s}
    plan["engine"] = getattr(args,"engine",None) or ("batch" if args.preview and not getattr(args,"classic_timing",False) else "safe")
    plan["align_words"] = getattr(args,"align_words",False)
    plan["guided_quality"] = getattr(args,"guided_quality","standard")
    if getattr(args,"reuse_unchanged",False) and not args.scene_director:
        raise ValueError("--reuse-unchanged requires --scene-director and --reuse-direction")
    if saved:
        notes = {s["id"]:s.get("direction",dict(ending=s["action"],override="free"))
                 for s in plan["shots"]} if any(s.get("direction") for s in plan["shots"]) else {}
        original = read_json(saved/"motion.json")["shots"]
        written_ends = {s for s in written_ends if len(original[s]["photo_frames"])<2}
        for shot in plan["shots"]:
            name = shot["id"]
            if name in args.project_edits.get("ending",{}) or name in args.project_edits.get("ending_prompt",{}):
                if not notes:
                    notes = {q["id"]:dict(ending=q["action"],override="free") for q in plan["shots"]}
                notes[name].pop("override",None)
                notes[name].setdefault("ending",shot["action"])
                shot.pop("end_frame_note",None)
                written_ends.add(name)
    elif "production" in plan:
        notes = {s["id"]:s["direction"] for s in plan["shots"]}
    elif getattr(args,"scene_director",False):
        from takefive.scene_director import direct
        if args.reuse_direction and args.director_model and args.director_model!="local":
            raise ValueError("Choose saved direction or a model")
        with planning_slot():
            notes = direct(plan,args)
    elif getattr(args,"reuse_direction",None):
        if getattr(args,"director_model",None):
            raise ValueError("Choose either --reuse-direction or --director-model")
        notes = saved_direction(plan,args.reuse_direction)
    else:
        notes = camera_notes(plan,args) if getattr(args,"director_model",None) else {}
    if getattr(args,"classic_timing",False):
        plan["legacy_seeds"] = True
    if getattr(args,"quiet_guide",False):
        plan["quiet_guide"] = True
    from takefive import voices
    if any(l["voice"] in voices.ENGLISH and l["id"] not in pairs(args.recording) for s in plan["shots"] for l in s["lines"]):
        plan["voice_runtime"] = voices.signature()
    for shot in plan["shots"]:
        shot["seed_id"] = shot["id"] if plan.get("legacy_seeds") else shot["beat_id"]
        if plan.get("legacy_seeds"):
            shot["classic"] = True
    if notes:
        for shot in plan["shots"]:
            shot["direction"] = notes[shot["id"]]
    elif getattr(args,"bookends",False) or any(s.get("end_frame_note") for s in plan["shots"]):
        notes = {s["id"]:{"ending":s["action"]} for s in plan["shots"]}
        plan["bookends"] = True
    for shot in plan["shots"]:
        if shot.get("end_frame_note"):
            notes[shot["id"]]["override"] = shot["end_frame_note"]
    edited = read_json(args.blocking) if args.blocking else None
    if edited is not None:
        blocking.apply_cuts(plan,edited)
    # Resolve physical state before validating reuse or starting audio and Blender.
    from takefive.prop_tracks import endpoints, stage_objects
    if not saved and "production" not in plan:
        with planning_slot():
            stage_objects(plan,args)
        endpoints(plan,notes,written_ends)
    names = [s["id"] for s in plan["shots"]]
    if args.sample and args.sample not in names:
        raise ValueError(f"Choose a shot from this script to sample. Received {args.sample}")
    if getattr(args,"sample_lora",None):
        if not args.sample:
            raise ValueError("--sample-lora needs a single --sample shot")
        plan["sample_lora"] = h3.stage_adapter(runtime/"h3-models",args.sample,args.sample_lora)
    for name in getattr(args,"speech_handles",[]):
        if name=="all":
            for shot in plan["shots"]:
                if any(line["mode"]=="onscreen" for line in shot["lines"]):
                    shot["speech_handles"] = True
            continue
        if name not in names:
            raise ValueError(f"Unknown speech shot {name}")
        plan["shots"][names.index(name)]["speech_handles"] = True
    retakes, restages = seeds(args.retake,names), seeds(args.restage,names)
    recordings = {k:Path(v).resolve() for k,v in pairs(args.recording).items()}
    requests = pairs(args.guide)
    if args.refmod:
        for name in args.refmod:
            if name not in names or len(plan["shots"][names.index(name)]["visible"])!=1:
                raise ValueError(f"RefMod needs exactly one visible actor in {name}")
            if name in args.keep:
                raise ValueError("Remove --keep when changing RefMod conditioning")
        h3.check_refmod(runtime/"h3-nodes")
        plan["refmod"] = dict(shots=sorted(set(args.refmod)),files=h3.REFMOD_FILES)
    pins = {}
    kept_voices = {}
    if args.keep:
        if set(args.keep) & (set(retakes)|set(restages)|set(requests)) or args.sample in args.keep:
            raise ValueError("A kept shot cannot also be a retake, restage, guide change or sample")
        pin_groups = {}
        for name,version in args.keep_sources.items():
            source = reuse.selected_revision(folder,version,name,saved) if version else current(folder)
            pin_groups.setdefault(source,[]).append(name)
        for source,names_to_keep in pin_groups.items():
            pins.update(reuse.keep_from(source,plan,names_to_keep))
        plan["kept"] = {name:pin["row"]["sha256"] for name,pin in pins.items()}
        kept_voices = {k:path for pin in pins.values() for k,path in pin["voices"].items()}
    forced = {k for k,v in requests.items() if v=="blender"}
    disabled = {k for k,v in requests.items() if v=="off"}
    if disabled:
        plan["disabled_guides"] = sorted(disabled)
    if set(requests)-set(names):
        raise ValueError("Unknown guide shots: "+", ".join(sorted(set(requests)-set(names))))
    guides = {k:Path(v).resolve() for k,v in requests.items() if k not in forced|disabled}
    guide_hashes = {k:checksum(path) for k,path in guides.items()}
    style = args.style if args.style != STYLE else SERIAL_STYLE
    sync = performance.resolve(runtime,args.lip_sync)
    dialogue_model = None if sync else ("fl2va" if h3.installed_fl2va(runtime/"h3-models") else "ref2va")
    review_faces = bool(sync) or (runtime/"sync"/"python.exe").is_file()
    signature = digest(inputs_signature(runtime),checksum(Path(__file__)),checksum(Path(performance.__file__)),sync,
                       dialogue_model, [checksum(p) for p in (performance.REVIEW,performance.REVIEW.with_name("review_camera.py"))] if review_faces else None,
                       checksum(Path(__file__).with_name("episode_guides.py")),
                       [checksum(ROOT/"takefive"/file) for file in ("screenplay.py","casting.py","extension.py","voices.py","alignment.py",
                            "prop_library.py","placement.py","prop_tracks.py","prop_direction.py","prop_photos.py")])
    if saved:
        signature = digest(signature,checksum(Path(project_edits.__file__)),checksum(saved/"director.json"),
                           checksum(ROOT/"takefive/stage_edits.py"),checksum(ROOT/"takefive/handles.py"))
    if plan.get("production"):
        signature = digest(signature,[checksum(ROOT/file) for file in (
            "takefive/production_plan.py","takefive/choreography.py","takefive/workshop.py","steering/production_stage.py",
            "steering/production_blender.py","steering/physical_sets.py","takefive/acting.py","generation/physical_photos.py",
            "generation/visual_review.py","takefive/floorplan.py","takefive/layout_view.py","takefive/layout.html",
            "takefive/sightlines.py")])
    key = digest("episode-v1",story,plan,args.seed,style,args.preview,signature,retakes,restages,guide_hashes,
                 blocking.version(),edited,checksum(args.blend) if args.blend else None,sorted(forced),
                 base[0]["sha256"] if base else None,
                 {k:checksum(path) for k,path in recordings.items()},
                 {k:checksum(path) for k,path in kept_voices.items()},framing)
    project = folder/key[:16]
    args.render_folder = project
    project.mkdir(parents=True,exist_ok=True)
    print("Episode",project,flush=True)
    movie,receipt = project/"film.mp4",project/"run.json"
    with exclusive(project):
        if receipt.exists() and movie.exists():
            prior = read_json(receipt)
            if prior["key"]==key and checksum(movie)==prior["sha256"]:
                verify_film(movie,prior["media"]["frames"],width,height)
                print("Reused verified film. No generation required.",flush=True)
                library_action(args,project)
                if args.through=="guides":
                    return project/"blocking"/"preview.mp4"
                if args.through=="plan":
                    return project/"scene.json"
                if args.through=="frames":
                    return project/"looks"
                if args.sample:
                    return sample(project,args.sample,project/prior["edit"]/"shots"/(args.sample+".mp4"))
                return deliver(project,args)
        (project/"input.txt").write_text(story,encoding="utf-8")
        materialize(project,sources)
        dump(project/"director.json",plan)
        if "production" in plan:
            dump(project/"production.json",plan["production"])
            if plan["production"].get("layout"):
                dump(project/"layout.json",plan["production"]["layout"])
                from takefive.layout_view import write as write_layout
                write_layout(project,plan["production"])
        if "scene_direction" in plan:
            from takefive.scene_director import shot_list
            (project/"direction.md").write_text(shot_list(plan),encoding="utf8")
        timing,events = write_performances(plan["shots"],project,WORK/"story-voices",args.seed,recordings,
                                           align_words=plan["align_words"],sounds=getattr(args,"sounds",None),
                                           kept_voices=kept_voices)
        shots = [{**shot,"dialogue":[{"speaker":line["speaker"],"text":line["text"],
                   "source":"on_screen" if line["mode"]=="onscreen" else line["mode"]} for line in shot["lines"]]}
                 for shot in plan["shots"]]
        dump(project/"scene.json",{"title":plan["title"],"shots":shots,"people":plan["state"]["people"],
                                   "places":plan["state"]["places"]})
        dump(project/"render.json",{"format":1,"renderer":"TakeFive portrait","width":width,
                                    "height":height,"timing":timing,"shot_keys":{}})
        write_shot_list(project, names, timing["lengths"])
        if pins:
            reuse.stage_kept(project,pins,timing,plan)
        stage = blocking.revise(blocking.stage_plan(plan,timing,events),edited)
        if stage.get("world"):
            from takefive.acting import check_contacts
            dump(project/"contacts.json",check_contacts(stage["world"],stage["shots"]))
        if plan.get("quiet_guide"):
            stage["clay_mouth_flap"] = False
        for shot in stage["shots"]:
            if shot["id"] in requests:
                shot["use_guide"] = shot["id"] in forced
        dump(project/"blocking.json",stage)
        guided = {s["id"] for s in stage["shots"] if s["use_guide"]}
        equivalents = {}
        if args.through!="plan":
            print("Building the voiced Blender edit on CPU.",flush=True)
            generated = blocking.render(project,stage,args.blend,
                                        previous_mix=args.edit_reference/"mix.wav" if saved else None)
            if saved or (not args.blend and not edited and (folder/"current.json").exists()):
                manifest = read_json(project/"blocking"/"guides.json")["shots"]
                pictures = {k:project/"blocking"/v["picture"] for k,v in manifest.items()}
                compare_to = args.edit_reference if saved else current(folder)
                if (compare_to/"blocking"/"guides.json").is_file():
                    equivalents = reuse.stable_guides(compare_to,stage,pictures,project)
                generated = {k:equivalents.get(k,v) for k,v in generated.items()}
            for source,staged in zip(plan["shots"],stage["shots"],strict=True):
                if staged["camera"].get("fallback"):
                    source["coverage"] = "angled"
                    source["fallback"] = staged["camera"]["fallback"]
                    dump(project/"director.json",plan)
            # Even an edited .blend can contribute the opening layout while
            # the writer asks H3 to perform a short line without a motion clip.
            guided.update(generated.keys()-disabled)
            for name,path in generated.items():
                if name not in guides and name not in disabled:
                    guides[name] = path
                    guide_hashes[name] = checksum(path)
        timeline = project/"blocking"/"timeline.json"
        projections = read_json(timeline) if args.through!="plan" and timeline.is_file() else {}
        photo_retries = set()
        if ("scene_direction" in plan and not args.blend and edited is None
                and not plan.get("quiet_guide") and plan["guided_quality"]=="standard"
                and not plan.get("sample_lora") and not plan.get("legacy_seeds")):
            photo_retries = photo_candidates(stage,set(requests)|set(args.refmod))
        stills,direction,assets = episode_recipes(plan,timing,events,args.seed,style,args.preview,retakes,
                              dialogue_model=dialogue_model,guided=guided|guides.keys(),projections=projections,
                              photo_retries=photo_retries)
        direction.update(engine=plan["engine"],guided_quality=plan["guided_quality"])
        if args.through!="plan":
            prop_photos.render(project,plan,stage.get("world",{}).get("objects",{}),stills["shots"])
            match_blocking(project,stage,stills,notes,direction,equivalents,projections)
            if stage.get("world"):
                dress(stage,stills,direction,projections)
        episode_guides(project,direction,timing,guides,guide_hashes)
        if plan.get("follow_blender") and args.through!="plan":
            from story_pictures import follow_camera
            for shot in stage["shots"]:
                name = shot["id"]
                if name in pins:
                    continue
                take = direction["shots"][name]
                frames = projections.get(name,{}).get("projection",[])
                if not take.get("guide") or len(frames)!=3 or take.get("model")=="fl2va":
                    raise ValueError(f"{name} needs its Blender camera and motion guide before rendering")
                automatic=not args.blend and (saved or not edited)
                if args.blend and saved:
                    automatic=same_anchored_guide(original.get(name,{}),take)
                follow_camera(shot,frames,take,allow_anchor=name not in written_ends and bool(automatic))
        for name in args.refmod:
            role = plan["shots"][names.index(name)]["visible"][0]
            portrait = plan["state"]["people"][role]["portrait"]
            camera = direction["shots"][name]
            if camera.get("model")=="fl2va":
                raise ValueError(f"RefMod needs REF2VA. Use --guide {name}=blender.")
            direction["cast_crops"][portrait] = [0,0,1,1]
            camera["refmod"] = portrait
        if "sample_lora" in plan:
            direction["shots"][args.sample]["adapter"] = plan["sample_lora"]
        for name,value in restages.items():
            stills["shots"][name]["seed"] = value
        if saved and args.through!="plan":
            project_edits.apply_pictures(project,args,stills,direction)
        dump(project/"opening-frames.json",stills)
        dump(project/"motion.json",direction)
        baseline = args.edit_reference if saved else current(folder) if (folder/"current.json").exists() else None
        reuse.compare(project,baseline if baseline!=project else None,base)
        shifts=plan.get("editable_inputs",{}).get("cut_shift",{})
        if saved:
            project_edits.forecast(project,baseline)
            if shifts:
                from takefive import handles
                handles.cuts(names,timing,shifts,handles.retained(baseline))
        print(f'{len(names)} shots, {len(events)} lines, {timing["frames"]/24:.2f} seconds',flush=True)
        if args.through=="plan":
            return project/"scene.json"
        if args.through=="guides":
            from takefive.dailies import write
            print("Review",write(project),flush=True)
            return project/"blocking"/"preview.mp4"

        queue = WORK/"story-gpu"
        queue.mkdir(parents=True,exist_ok=True)
        from takefive import allowance
        watch = []
        editable = bool(getattr(args,"editable",False) or saved)
        with exclusive(queue):
            with measure(project,"stills") as photos:
                opening_frames.render(project,runtime)
                review = performance.restage(project,runtime,stills) if review_faces else []
                if stage.get("world"):
                    protected=set(pins)
                    if saved:
                        for field in ("ending","ending_prompt"):
                            protected.update(args.project_edits.get(field,{}))
                    watch.extend(review_transfers(project,runtime,stage,stills,projections,protected,opening_frames.render))
                if saved:
                    for warning in project_edits.endpoint_warnings(project):
                        print("Check",warning["shot"],warning["issue"],flush=True)
                        watch.append(warning)
            freeze(project,plan,assets)
            reuse.check_openings(project,baseline)
            library_action(args,project)
            if review:
                from takefive.dailies import write
                print("Review",write(project),flush=True)
                print("Check the opening faces for",", ".join(review),flush=True)
                if args.through=="film" and editable:
                    watch.extend(dict(shot=n,issue="Check the actor, wardrobe and visibility of the mouth") for n in review)
                elif args.through=="film" and (not args.sample or args.sample in review):
                    raise ValueError("Use a closer single or --restage for "+", ".join(review))
            if args.through=="frames":
                # Surface photo issues while the filmmaker can still change
                # an endpoint without paying for any motion.
                starts=dict(zip(names,timing["starts"],strict=True))
                dump(project/"review-flags.json",[dict(issue,frame=starts[issue["shot"]]) for issue in watch])
                return project/"looks"
            with measure(project,"motion") as motion:
                takes = choose_takes(project,runtime,direction,args.seed,only=args.sample)
            flagged = read_json(project/"take-selection.json")["flagged_after_selection"]
            if flagged:
                from takefive.dailies import write
                print("Review",write(project),flush=True)
                if not editable:
                    raise ValueError("Review the two saved takes and change --retake or --restage for "+", ".join(flagged))
                watch.extend(dict(shot=n,issue="Check motion and visible speech in both retained takes") for n in flagged)
            with measure(project,"speech") as acting:
                takes = performance.perform(project,takes,runtime,sync)
            stages = [photos,motion,acting]
            if plan.get("production"):
                from visual_review import check_performance
                with measure(project,"review") as critique:
                    print("Comparing staged action to retained video locally.",flush=True)
                    watch.extend(check_performance(project,takes))
                stages.append(critique)
            reuse.selected(project)
            costs = [stage["board_wh"] for stage in stages]
            energy = round(sum(costs),3) if None not in costs else None
            peak = max((stage["peak_mib"] or 0 for stage in stages)) or None
        if args.sample:
            return sample(project,args.sample,takes[args.sample])
        if watch:
            for issue in watch:
                issue["frame"]=timing["starts"][names.index(issue["shot"])]
            dump(project/"review-flags.json",watch)
            print("Draft for review. Check",", ".join(dict.fromkeys(i["shot"] for i in watch)),flush=True)
        allowance.snapshot(project)
        if base:
            timing = prepend(base,project,previous)
        for name,row in framing.items():
            if row["for_take"]!=checksum(takes[name]):
                raise ValueError(f"{name} changed. Check the selected take before applying framing.")
        if framing:
            dump(project/"framing.json",framing)
        handles_by_name={}
        if editable and not base:
            from takefive import handles
            handles_by_name=handles.material(takes,names,timing)
            dump(project/"handles.json",handles_by_name)
        cut = finish(project,project/"edits",takes,"TakeFive portrait episode / local H3",framing=framing,
                     shifts=shifts,handles=handles_by_name)
        if shifts:
            dump(project/"cut-timing.json",read_json(cut/"render.json")["timing"])
        shot_hashes = {p.stem:checksum(p) for p in (cut/"shots").glob("*.mp4")}
        if base:
            for old in base[2]["shots"]:
                name = old["id"]
                if shot_hashes[name]!=checksum(base[1]/"shots"/(name+".mp4")):
                    raise ValueError(f"Extension changed previously finished shot {name}")
        with staging(project) as temp:
            ready = temp/"film.mp4"
            shutil.copyfile(cut/"film.mp4",ready)
            media = verify_film(ready,timing["frames"],width,height)
            shutil.copyfile(cut/"board.jpg",project/"board.jpg")
            dump(temp/"run.json",{"key":key,"sha256":checksum(ready),"seed":args.seed,"style":style,
                "previous":previous.name if previous else None, "input_sha256":checksum(project/"input.txt"),
                "implementation":signature,"media":media,"gpu_board_wh":energy,"frames_seconds":photos["seconds"],
                "motion_seconds":motion["seconds"],"seconds_to_render":round(time.monotonic()-started,2),
                "performance_seconds":acting["seconds"],"lip_sync":"musetalk" if sync else "native",
                "peak_board_mib":peak,
                "shots":len(shot_hashes),"edit_sha256":shot_hashes,"edit":cut.relative_to(project).as_posix(),
                "voice_sha256":{e["id"]:checksum(project/"voices"/(e["id"]+".wav")) for e in events},
                "review_flags":watch,
                "retakes":retakes,"restages":restages})
            os.replace(ready,movie)
            os.replace(temp/"run.json",receipt)
        return deliver(project,args)
