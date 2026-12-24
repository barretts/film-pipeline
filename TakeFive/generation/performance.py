"""Attach a speaking performance to the selected footage without replacing H3 takes."""
import os
import shutil
from pathlib import Path
import subprocess
import wave

from takefive.casting import read_json
from takefive.finishing import checksum
from takefive.production import probe, staging
from takefive.script import WORK, binary, digest, dump
import visual_review

WORKER = Path(__file__).with_name("sync_mouth.py")
REVIEW = Path(__file__).with_name("review_sync.py")


def check_openings(project, runtime, *, report=None):
    path = report or project/"visible-faces.json"
    subprocess.run([runtime/"sync"/"python.exe","-I","-B",REVIEW,project,"--openings","--report",path],
                   check=True,stdout=subprocess.DEVNULL)
    faces = read_json(path)
    for info in faces.values():
        if info.get("direction_warning") and not info["warning"]:
            info["warning"]=info["direction_warning"]
    return faces


def check_dialogue_takes(project, runtime, direction, takes):
    files = [path for name,path in takes.items() if (project/(name+"-camera.wav")).exists()]
    python = runtime/"sync"/"python.exe"
    if not files or not python.is_file() or not (project/"motion.json").is_file():
        return {}
    with staging(project) as folder:
        path = folder/"mouths.json"
        # A photo-driven retry has its own camera lock. Review the actual
        # attempt while keeping the initial motion plan intact.
        motion = folder/"motion.json"
        dump(motion,direction)
        subprocess.run([python,"-I","-B",REVIEW,project,"--takes",*files,"--motion",motion,"--report",path],
                       check=True,stdout=subprocess.DEVNULL)
        return read_json(path)


def opening_risk(face):
    """Prefer a visible actor in the right costume, looking at the listener, with readable lips."""
    warning=face["warning"]
    return (warning in ("no trackable face","mouth out of frame"),
            bool(face.get("cast_warning")) or warning in ("wardrobe or appearance mismatch",
                                                           "multiple visible faces in a single"),
            bool(face.get("direction_warning")),
            bool(warning),
            max(0.,face.get("turn",0.)-.58),
            -face.get("mouth_pixels",0.))


def restage(project,runtime,stills):
    """One shared attempt per speaker for a clear mouth, appearance and correct screen direction."""
    from opening_frames import render
    first = check_openings(project,runtime)
    if (project/"production.json").is_file():
        visual_review.check_cast(project,stills,first,"opening")
        dump(project/"visible-faces.json",first)
    pins = project/"kept.json"
    pinned = read_json(pins) if pins.is_file() else {}
    kept = set(pinned.get("takes",{})) | set(pinned.get("images",{}))
    alternate = {}
    for name,info in first.items():
        if not info["warning"] or name in kept or stills["shots"][name].get("import_sha256"):
            continue
        original = stills["shots"][name]
        portrait = ("Tight chest-up view. One actor fills most of the image. Keep the camera slightly "
                    "tilted and off to the same side as the guide. A gentle three-quarter face turn, "
                    "both eyes and unobstructed lips in focus. ")
        # The first pose may deliberately crop out a carried prop. Preserve
        # that crop when asking for a more readable face.
        if not original.get("upper_chest_crop"):
            portrait += "Hands below the chest. "
        variant="portrait"
        if info.get("direction_warning"):
            side=info["guide_side"]
            variant="eyeline-"+side
            portrait=(f"Three-quarter view. The nose points to the {side.upper()} edge of the picture. "
                      f"The chin, face and eyes turn toward the unseen listener offscreen {side}. "
                      f"The tip of the nose is to the {side} of the center of the face. Both eyes visible. "
                      "Match the foreground pose, camera tilt and background positions in image 1. ")
        alternate[name] = {**original,"prompt":portrait+original["prompt"],
                             "seed":int(digest(variant,original["seed"])[:8],16)}
        print("Checking an alternate opening for",name,info["warning"],flush=True)
    if not alternate:
        return []
    manifest=project/"opening-takes.json"
    first_receipts=read_json(manifest)
    retained={}
    with staging(project) as folder:
        # Opening frames can come from a previous project with no local cache.
        for name in alternate:
            file=project/"looks"/(name+".png")
            if file.is_file():
                shutil.copyfile(file,folder/file.name)
        render(project,runtime,replacements=alternate)
        second=check_openings(project,runtime)
        if (project/"production.json").is_file():
            visual_review.check_cast(project,stills,second,"selected")
        receipts=read_json(manifest)
        final=second.copy()
        for name in alternate:
            if opening_risk(second[name])<opening_risk(first[name]):
                continue
            if receipts[name]==first_receipts[name]:
                continue
            file=folder/(name+".png")
            if checksum(file)!=first_receipts[name]["sha256"]:
                raise ValueError(f"First opening changed during review of {name}")
            os.replace(file,project/"looks"/file.name)
            retained[name]=receipts[name]
            receipts[name]=first_receipts[name]
            final[name]=first[name]
        if retained:
            dump(folder/manifest.name,receipts)
            os.replace(folder/manifest.name,manifest)
            report=project/"cast-review.json"
            if report.is_file():
                cast=read_json(report)
                selected=cast.get("selected",{})
                cast["retry"]={n:selected[n] for n in retained if n in selected}
                for name in retained:
                    selected[name]=cast.get("opening",{}).get(name,{"status":"unavailable"})
                dump(report,cast)
    dump(project/"visible-faces.json",final)
    dump(project/"restaging.json",{"before":first,"after":final,"recipes":alternate,
                                  "replaced":{n:first_receipts[n] for n in alternate},
                                  "retained_first":retained,"retry":{n:second[n] for n in alternate}})
    return [name for name in alternate if final[name]["warning"]]


def resolve(runtime, choice):
    home = runtime/"sync"
    manifest = home/"installed.json"
    if choice in ("auto","native"):
        return None
    if not manifest.is_file() or not (home/"python.exe").is_file():
        raise ValueError("Run generation/setup_sync.py before using --lip-sync musetalk")
    weights = read_json(manifest)
    for file in weights:
        if not (home/"models"/file).is_file():
            raise FileNotFoundError(f"Missing performance model {file}")
    return digest("musetalk-1.5",weights,checksum(WORKER))


def voiced(path):
    with wave.open(str(path),"rb") as track:
        if track.getparams()[:3]!=(1,2,48000) or track.getnframes()%2000:
            raise ValueError(f"Incorrect camera recording format in {path}")
        return bool(track.readframes(track.getnframes()).strip(b"\0"))


def verify_clip(path, count):
    video = next(s for s in probe(path)["streams"] if s["codec_type"]=="video")
    if video["avg_frame_rate"]!="24/1" or int(video["nb_frames"])!=count:
        raise ValueError(f"Speech render changed frame count or speed in {path}")


def perform(project, takes, runtime, signature, cache=WORK/"performances"):
    if not signature:
        return takes
    home = runtime/"sync"
    cache.mkdir(exist_ok=True,parents=True)
    report,completed = {},dict(takes)
    with staging(cache) as temp:
        pending = []
        for name,path in takes.items():
            guide = project/(name+"-camera.wav")
            if not voiced(guide):
                report[name] = {"action":"original","reason":"no on-camera speech"}
                continue
            inputs = {"plate":checksum(path),"guide":checksum(guide),"engine":signature}
            key = digest(inputs)
            target = cache/key
            video,receipt = target/"picture.mp4",target/"receipt.json"
            completed[name] = video
            if video.is_file() and receipt.is_file():
                saved = read_json(receipt)
                if inputs==saved["inputs"] and saved["sha256"]==checksum(video):
                    verify_clip(video,saved["frames"])
                    report[name] = {"action":"reused",**saved}
                    continue
            pending.append({"name":name,"video":str(path),"guide":str(guide),"inputs":inputs,
                            "out":str(temp/(name+".mp4")),"report":str(temp/(name+".json"))})
        if pending:
            print(f"Performing {len(pending)} visible speaking shots.",flush=True)
            for name,expected in read_json(home/"installed.json").items():
                if checksum(home/"models"/name)!=expected:
                    raise ValueError(f"Speech model changed on disk. Check {name}")
            dump(temp/"batch.json",{"models":str(home/"models"),"ffmpeg":binary("ffmpeg"),"shots":pending})
            try:
                subprocess.run([home/"python.exe","-I","-B",WORKER,temp/"batch.json"],check=True,
                               env=dict(os.environ,HF_HOME=str(home/"hf"),HF_HUB_OFFLINE="1",
                                        TRANSFORMERS_OFFLINE="1",TF_CPP_MIN_LOG_LEVEL="2"))
            finally:
                # Keep completed performances even if another shot loses face tracking.
                for item in pending:
                    name = item["name"]
                    if not Path(item["report"]).exists():
                        continue
                    data = read_json(Path(item["report"]))
                    clip = Path(item["out"])
                    verify_clip(clip,data["frames"])
                    receipt = {**data,"inputs":item["inputs"],"sha256":checksum(clip)}
                    video = completed[name]
                    video.parent.mkdir(exist_ok=True)
                    clip.replace(video)
                    dump(temp/"save.json",receipt)
                    (temp/"save.json").replace(video.parent/"receipt.json")
                    report[name] = {"action":"rendered",**receipt}
                dump(project/"performances.json",report)
        for name,path in completed.items():
            if not path.exists() or name not in report:
                raise ValueError(f"No performance for {name}")
        dump(project/"performances.json",report)
    return completed
