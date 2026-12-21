"""Render an English short film from a paragraph using the installed local models."""
import argparse
from contextlib import contextmanager
from copy import deepcopy
import os
from pathlib import Path
import re
import shutil
import sys
import time

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0,str(ROOT))
import h3
import opening_frames
from inspect_take import concerns, defects, early_speech, inspect, rank
from story_pictures import STYLE, recipes, seed_for
from takefive.director import draft
from takefive.finishing import checksum, finish
from takefive.production import staging, verify_film
from takefive.screenplay import is_screenplay
from takefive.script import WORK, binary, digest, dump, file_stamp
from takefive.story_audio import write_audio


@contextmanager
def exclusive(project):
    """Let a second launch of the same job wait or reuse its result. OS releases on exit."""
    import msvcrt
    with (project/".lock").open("a+b") as handle:
        if handle.tell()==0:
            handle.write(b"0")
            handle.flush()
        handle.seek(0)
        waiting = False
        while True:
            try:
                msvcrt.locking(handle.fileno(),msvcrt.LK_NBLCK,1)
                break
            except OSError:
                if not waiting:
                    print("Waiting for the local GPU. Another TakeFive job is using it." if project==WORK/"story-gpu"
                          else "Waiting for the other instance working on this film.",flush=True)
                    waiting = True
                time.sleep(2)
        try:
            yield
        finally:
            handle.seek(0)
            msvcrt.locking(handle.fileno(),msvcrt.LK_UNLCK,1)


def inputs_signature(runtime):
    source = [Path(__file__),*(HERE/f for f in ("story_pictures.py","inspect_take.py","opening_frames.py",
              "h3.py","voice_stem.py","shot_graph.py","local_engine.py","media_cache.py","setup_h3.py","machine.json")),
              *(ROOT/"takefive"/f for f in ("director.py","story_audio.py","audio.py","script.py","production.py","finishing.py"))]
    photos = ["diffusion_models/flux-2-klein-4b-fp8.safetensors","text_encoders/qwen_3_4b.safetensors",
              "vae/flux2-vae.safetensors"]
    model = Path(os.environ.get("TAKEFIVE_MODEL",runtime/"planner.gguf"))
    files = [model,*(runtime/"h3-models"/p for p in h3.WEIGHTS),
             *(runtime/"generation-models"/p for p in photos),*sorted((runtime/"voices").glob("*.onnx*")),
             *(Path(binary(name)) for name in ("llama-completion","piper","ffmpeg","ffprobe"))]
    return digest({p.name:checksum(p) for p in source},[file_stamp(p) for p in files],h3.WEIGHTS)


def compile_story(story, count, seed, style, project):
    print("Planning cast, locations, action and dialogue on the CPU.",flush=True)
    plan = draft(story,count,seed,WORK/"story-plans")
    names = [f"shot{i:02}" for i in range(1,len(plan["shots"])+1)]
    dump(project/"director.json",plan)
    print(f"Synthesizing the dialogue and scheduling {len(names)} shots.",flush=True)
    timing = write_audio(plan,names,project,WORK/"story-voices",seed)
    scene = {k:plan[k] for k in ("title","people","places")}
    scene["shots"] = []
    for key,s in zip(names,plan["shots"],strict=True):
        dialogue = ([{"speaker":s["speaker"],"text":s["line"],
                      "source":"on_screen" if s["mode"]=="onscreen" else s["mode"]}] if s["line"] else [])
        scene["shots"].append({"id":key,**s,"dialogue":dialogue})
    dump(project/"scene.json",scene)
    dump(project/"render.json",{"format":1,"renderer":"Unattended local text film","width":1280,
                                "timing":timing,"shot_keys":{}})
    (project/"edit.ffconcat").write_text("ffconcat version 1.0\n"+"".join(f"file shots/{n}.mp4\n" for n in names),
                                         encoding="ascii")
    stills,direction = recipes(plan,names,timing,seed,style)
    dump(project/"opening-frames.json",stills)
    dump(project/"motion.json",direction)
    return direction, timing


def retry_shot(take,check,seed,name):
    speech = check.get("dialogue",{})
    if ("mouth_flash_frame" in speech and not speech.get("direction_retry")
            and take.get("photo_retry") and take.get("guide")
            and not any(k in take for k in ("adapter","refmod","end_frame"))):
        # Changing seeds can reproduce a defect on exactly the same guided
        # syllable. Keep the seed, photo and dry voice and change only the
        # motion source. This still consumes just the one native retry.
        print(name,"retrying from the opening photo and voice",flush=True)
        take.pop("guide")
        take.pop("speech_retry",None)
        take.update(take.pop("photo_retry"))
        return
    # A different seed can make the same speaker anticipate the same line.
    # When timing alone is suspect and there is a quiet lead, anchor the rest
    # pose once before speech. Leave the voice, seed and Blender guide intact.
    if early_speech(take,check):
        print(name,"holding the opening pose through frame 8 before speaking",flush=True)
        take["photo_frames"]=[0,8,take["photo_frames"][-1]]
        return
    take["seed"] = seed_for(seed,"second-take",take.get("seed_id",name))
    if (speech.get("speech_warning") or "speech timing" in concerns(check)) and take.get("speech_retry"):
        take["prompt"] = take["speech_retry"]
    if speech.get("direction_retry") and take.get("guide"):
        side=speech["guide_side"]
        take["prompt"]=(
            f"S1 keeps the same three-quarter profile as in <Picture 1> for the entire line. "
            f"Nose and gaze stay pointed to screen {side} at the other person throughout. "
            "The same cheek stays in view. Natural blinks, small nods and expressive speech. "
            +take["prompt"])


def choose_takes(project, runtime, direction, seed, only=None):
    with h3.RenderSession() as session:
        sharing = {"session":session} if direction.get("engine")=="batch" else {}
        return _choose_takes(project,runtime,direction,seed,only,sharing)


def _choose_takes(project,runtime,direction,seed,only,sharing):
    from performance import check_dialogue_takes
    looks = project/"looks"
    keys = [only] if only else list(direction["shots"])
    jobs = WORK/"story-motion"
    models, nodes = runtime/"h3-models", runtime/"h3-nodes"
    machine = h3.read(HERE/"machine.json")
    job, plan = h3.prepare(project,looks,direction,jobs,machine)
    activity = {}
    pins = project/"kept.json"
    kept = h3.read(pins)["takes"] if pins.is_file() else {}
    pending = [name for name in keys if name not in kept]
    takes = h3.render_takes(job,plan,models,nodes,pending,activity=activity,**sharing) if pending else {}
    for name in keys:
        if name not in kept:
            continue
        path = project/"kept"/(name+".mp4")
        if checksum(path)!=kept[name]["sha256"]:
            raise ValueError(f"Changed locked take for {name}")
        takes[name] = path
        activity[name] = {"source":"kept","seconds":0}
    attempts = {}
    selected = {}
    def assess(name, path, receipt, dialogue):
        shot = receipt["shots"][name]
        inspection = inspect(path,shot["frames"])
        if name in dialogue:
            inspection["dialogue"] = {k:v for k,v in dialogue[name].items() if k!="camera"}
            if "camera" in dialogue[name]:
                inspection["camera"] = dialogue[name]["camera"]
            if reason := dialogue[name].get("speech_warning"):
                print(name,reason,flush=True)
        inspection["review"] = concerns(inspection)
        recipe = receipt["direction"]["shots"][name]
        return {"seed":recipe["seed"],"graph_key":shot["key"],"model":recipe.get("model","ref2va"),
                "locked_camera":bool(recipe.get("locked_camera") or "Locked tripod camera." in recipe.get("prompt","")),
                "sha256":checksum(path),"inspection":inspection,**activity[name]}
    # A pinned take may have been recovered from a photograph. Review
    # its actual camera without changing the recipe for any other take.
    review = deepcopy(direction) if kept else direction
    for name in kept.keys() & takes.keys():
        if "locked_camera" in kept[name]:
            review["shots"][name]["locked_camera"] = kept[name]["locked_camera"]
    dialogue = check_dialogue_takes(project,runtime,review,takes)
    for name,path in takes.items():
        attempts[name] = [assess(name,path,plan,dialogue)]
        selected[name] = 0
        if name in kept:
            attempts[name][0].update({k:kept[name][k] for k in ("seed","graph_key","model","locked_camera")
                                      if k in kept[name]})
    flagged = [name for name in pending if any(rank(attempts[name][0]["inspection"]))]
    plans = [job]
    if flagged:
        print("Checking alternate takes, reusing saved footage where available for",", ".join(flagged),flush=True)
        alternate = deepcopy(direction)
        for name in flagged:
            retry_shot(alternate["shots"][name],attempts[name][0]["inspection"],seed,name)
        altjob, altplan = h3.prepare(project,looks,alternate,jobs,machine)
        plans.append(altjob)
        retries = h3.render_takes(altjob,altplan,models,nodes,flagged,activity=activity,correcting=True,**sharing)
        dialogue = check_dialogue_takes(project,runtime,alternate,retries)
        for name,path in retries.items():
            choice = assess(name,path,altplan,dialogue)
            attempts[name].append(choice)
            if rank(choice["inspection"]) < rank(attempts[name][0]["inspection"]):
                takes[name], selected[name] = path, 1
    report = {"plans":[str(p/"plan.json") for p in plans],"attempts":attempts,"selected":selected,
              "flagged_after_selection":[n for n in keys if any(defects(attempts[n][selected[n]]["inspection"]))]}
    dump(project/"take-selection.json",report)
    return takes


def make(story, label, seed, count, style, output):
    runtime = ROOT/"runtime"
    signature = inputs_signature(runtime)
    key = digest(story,seed,count,style,signature)
    slug = re.sub(r"[^A-Za-z0-9_-]+","-",label).strip("-")[:60] or "film"
    project = output/(slug+"-"+key[:12])
    project.mkdir(parents=True,exist_ok=True)
    movie, receipt = project/"film.mp4", project/"run.json"
    with exclusive(project):
        if movie.is_file() and receipt.is_file():
            previous = h3.read(receipt)
            if previous["key"]==key and checksum(movie)==previous["sha256"]:
                verify_film(movie,previous["media"]["frames"],1280)
                print("Verified existing film. Reusing the finished render.",flush=True)
                return movie
        begin = time.monotonic()
        (project/"input.txt").write_text(story,encoding="utf-8")
        direction,timing = compile_story(story,count,seed,style,project)
        gpu_queue = WORK/"story-gpu"
        gpu_queue.mkdir(parents=True,exist_ok=True)
        with exclusive(gpu_queue):
            print("Generating local cast portraits, locations and opening frames.",flush=True)
            opening_frames.render(project,runtime)
            print("Rendering audio-conditioned MiniMax H3 footage.",flush=True)
            takes = choose_takes(project,runtime,direction,seed)
        cut = finish(project,project/"edits",takes,"Automatically directed local MiniMax H3 / Piper film")
        with staging(project) as temporary:
            ready = temporary/"film.mp4"
            shutil.copyfile(cut/"film.mp4",ready)
            media = verify_film(ready,timing["frames"],1280)
            os.replace(ready,movie)
            shutil.copyfile(cut/"board.jpg",project/"board.jpg")
            dump(temporary/"run.json",{"key":key,"sha256":checksum(movie),"input_sha256":checksum(project/"input.txt"),
                 "seed":seed,"style":style,"implementation":signature,"media":media,"shots":len(takes),
                 "seconds_to_render":round(time.monotonic()-begin,1),"edit":str(cut.relative_to(project)),
                 "take_selection":"take-selection.json","dialogue":"dialogue.json","opening_frames":"opening-takes.json"})
            os.replace(temporary/"run.json",receipt)
    return movie


def main():
    import episodes
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("story",nargs="?",type=Path,help="UTF-8 story, or a completed revision to export again")
    cli.add_argument("--seed",type=int,help="Repeatable starting seed (default 41)")
    cli.add_argument("--episode-files",type=Path,nargs="*",help=argparse.SUPPRESS)
    cli.add_argument("--shots",type=int,help="Number of camera shots, 1 to 16")
    cli.add_argument("--style",default=STYLE,help="Visual direction applied consistently across the film")
    cli.add_argument("--out",type=Path)
    episodes.options(cli)
    import editable
    editable.options(cli)
    args = cli.parse_args()
    if args.project or args.editable or args.from_cut or args.run_director or args.render_changes or args.continue_from:
        return editable.start(args)
    if args.episode_files is not None:
        from episode_start import start
        return start(args)
    if args.seed is None:
        args.seed = 41
    if args.list_actors or (not args.story and args.save_actor and args.series):
        args.out = args.out or ROOT/"output"/"series"
        episodes.library_action(args)
        return
    if not 0 <= args.seed <= 2147483647:
        cli.error("--seed must be between 0 and 2147483647")
    if args.story and args.story.is_dir():
        if not (args.score or args.social) or not (args.story/"run.json").is_file():
            cli.error("For an export, supply a completed episode revision and --score or --social")
        from takefive.social import export
        project = args.story.resolve()
        number = re.fullmatch(r"e([0-9]{2,4})",project.parent.name)
        print(export(project,int(number[1]) if number else args.episode,overlay=args.social),flush=True)
        return
    if args.story:
        story, label = args.story.read_text(encoding="utf-8-sig"), args.story.stem
    elif sys.stdin.isatty():
        reply = input("Paste a story paragraph or enter its text file path:\n").strip().strip('"')
        try:
            file = Path(reply).is_file()
        except OSError:
            file = False
        story,label = (Path(reply).read_text(encoding="utf-8-sig"),Path(reply).stem) if file else (reply,"film")
    else:
        story,label = sys.stdin.read(),"film"
    if not story.strip():
        cli.error("Supply a nonempty film brief")
    if (args.scene_director or args.follow_blender or args.bookends or args.director_model or args.vertical or args.series or args.extend or args.preview or args.social or args.score or args.sample
            or args.through!="film" or args.cast or args.save_actor
            or args.guide or args.blocking or args.blend or args.retake or args.restage or args.voice or args.recording
            or args.episode!=1 or args.lip_sync!="auto" or args.framing or args.studio
            or args.keep or args.refmod or args.turnaround or args.actor_view or args.gpu_layers
            or args.speech_handles or args.reuse_direction or args.reuse_unchanged or args.engine
            or args.align_words or args.classic_timing or args.quiet_guide or args.guided_quality!="standard"
            or args.sample_lora
            or is_screenplay(story)):
        args.out = args.out or ROOT/"output"/"series"
        print(episodes.run(story,args),flush=True)
    else:
        print(make(story,label,args.seed,args.shots,args.style,(args.out or ROOT/"output"/"text-films").resolve()),flush=True)


if __name__ == "__main__":
    main()
