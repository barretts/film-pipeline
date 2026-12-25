"""Open or render saved films, or take a new script to the Blender guide director."""
import argparse
from contextlib import contextmanager
from copy import deepcopy
from pathlib import Path
import os
import re
import sys
import time

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0,str(ROOT))
import h3
from inspect_take import concerns, defects, early_speech, inspect, rank
from story_pictures import STYLE, seed_for
from takefive.finishing import checksum
from takefive.script import WORK, binary, digest, dump, file_stamp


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



def retry_shot(take,check,seed,name):
    speech = check.get("dialogue",{})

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
    report = {"plans":[str(job/"plan.json")],"attempts":attempts,"selected":selected,
              "flagged_after_selection":[n for n in keys if any(defects(attempts[n][0]["inspection"]))]}
    dump(project/"take-selection.json",report)
    return takes


def main():
    import direct_guide
    import editable
    import episodes

    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("story", nargs="?", type=Path, help="UTF-8 script or a completed revision to export again")
    cli.add_argument("--seed", type=int, help="Seed for saved production edits")
    cli.add_argument("--episode-files", type=Path, nargs="*", help=argparse.SUPPRESS)
    cli.add_argument("--style", default=STYLE, help="Visual direction for a saved production")
    cli.add_argument("--out", type=Path)
    cli.add_argument("--flux3", type=Path, help="Last Gear six-reference Ume recipe")
    cli.add_argument("--reviewed-prompts", type=Path, help="Reuse a reviewed FLUX and H3 prompt folder without paid calls")
    cli.add_argument("--photo-library", type=Path, help="Prior production with frozen references")
    cli.add_argument("--direct-photos", action="store_true", help="Authorize one DeepSeek endpoint request on cache miss")
    cli.add_argument("--direct-sequence", action="store_true", help="Authorize DeepSeek photos, motion and one continuity review")
    cli.add_argument("--direction-only", action="store_true", help="Stop after text direction without rendering any frames")
    cli.add_argument("--blender", type=Path, help="Path to the installed Blender executable")
    cli.add_argument("--run-generated", action="store_true",
                     help="Authorize running the Blender Python that --submit returns, unreviewed, on this PC")
    episodes.options(cli)
    editable.options(cli)
    direct_guide.options(cli)
    args = cli.parse_args()
    if (args.direction_only or args.direct_sequence) and not (args.flux3 and args.blend and args.through=="film"):
        cli.error("Sequence direction requires --blend and --flux3 with the default film stage")

    if args.list_actors or (not args.story and not args.episode_files and args.save_actor and args.series):
        args.out = args.out or ROOT / "output" / "series"
        episodes.library_action(args)
        return

    if args.story and args.story.is_dir():
        if not (args.score or args.social) or not (args.story / "run.json").is_file():
            cli.error("For an export, supply a completed episode revision and --score or --social")
        from takefive.social import export
        project = args.story.resolve()
        number = re.fullmatch(r"e([0-9]{2,4})", project.parent.name)
        print(export(project, int(number[1]) if number else args.episode, overlay=args.social), flush=True)
        return

    if (args.project and not args.run_director) or args.from_cut or args.render_changes:
        if args.submit:
            cli.error("Use a new script or --run-director new to submit to DeepSeek")
        return editable.start(args)

    original = list(args.episode_files or ())
    if args.story:
        original.append(args.story)
    if args.run_director:
        if not args.project or args.run_director != "new":
            cli.error("Use --project and --run-director new to direct into a separate guide run")
        if not original:
            original = [args.project / "source.txt"]
    if args.floor_plan or args.floor_note or args.room_width is not None or args.continue_from:
        cli.error("Put scene and continuity directions directly in your script for the Blender director")
    if args.guide or args.blocking:
        cli.error("Use --blend for an editable Blender guide")
    if args.blend and args.submit:
        cli.error("Choose the saved Blender guide or submit the script for fresh direction")
    if args.submit and args.through != "plan" and not args.run_generated:
        # The reply is Python that Blender runs with this user's access. Decide before paying for it.
        cli.error("Building the guide runs the returned Blender Python on this PC. Add --run-generated to "
                  "authorize that. To review it first, use --through plan, then Build-Blender-Guide.cmd and --blend")
    if not original and args.episode_files is not None and sys.stdin.isatty():
        from episode_start import pick
        original = pick()
        if not original:
            return
    if len(original)>1:
        cli.error("Choose a single script for each guide request")
    if original:
        source = original[0]
        try:
            story = source.read_bytes().decode("utf-8")
        except (OSError, UnicodeError) as exc:
            cli.error(f"Could not read {source} as UTF-8. {exc}")
    else:
        story = input("Paste a script for the Blender director:\n") if sys.stdin.isatty() else sys.stdin.read()
    if not story.strip():
        cli.error("Supply a nonempty UTF-8 script.")
    try:
        if args.blend:
            blend = args.blend.resolve(strict=True)
            if blend.suffix.lower() != ".blend" or not blend.is_file():
                cli.error("Choose an existing .blend file")
            if args.through == "plan":
                cli.error("Use --through guides to stop at the editable Blender file")
        else:
            source = direct_guide.from_text(story, args, cli)
            if source is None or args.through == "plan":
                return
            from build_direct_guide import build
            blend = build(source, str(args.blender.resolve(strict=True)) if args.blender else binary("blender"))
        print(f"Editable guide {blend}", flush=True)
        if args.through == "guides":
            return
        from direct_production import finish_guide
        finish_guide(blend, story, args)
    except (OSError, RuntimeError, ValueError) as exc:
        cli.exit(1, f"{exc}\n")


if __name__ == "__main__":
    main()
