"""Turn a screenplay or an edited stage plan into a CPU-rendered Blender animatic."""
import argparse
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys

import numpy as np
from PIL import Image, ImageDraw

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0,str(ROOT))
from steering.blocking import direct, validate
from steering.guide_bundle import export
from takefive.finishing import checksum
from takefive.production import ffmpeg, probe, staging
from takefive.script import binary, digest, dump


def encode(folder, dest, plan):
    total = sum(s["frames"] for s in plan["shots"])
    ffmpeg("-framerate",plan["fps"],"-start_number",0,"-i",folder/"frame-%04d.png","-frames:v",total,
           "-an","-c:v","libx264","-threads",4,"-preset","fast","-crf",12,"-pix_fmt","yuv420p",
           "-movflags","+faststart",dest)
    stream = next(s for s in probe(dest)["streams"] if s["codec_type"]=="video")
    if (int(stream["nb_frames"]),stream["width"],stream["height"],stream["avg_frame_rate"]) != (
            total,plan["width"],plan["height"],f"{plan['fps']}/1"):
        raise ValueError(f"Wrong frame count, dimensions or cadence in {dest}")
    subprocess.run([binary("ffmpeg"),"-v","error","-xerror","-i",str(dest),"-f","null","-"],check=True)


def audit(dest, plan):
    settings = json.loads((dest/"blender-settings.json").read_text())
    names = list(plan["cast"])
    if (set(settings["rigs"])!=set(names) or len(settings["rigs"])!=len(names) or
            settings["cycles_device"]!="CPU" or settings["compositor_device"]!="CPU"):
        raise ValueError(f"Unexpected scene devices or actor rigs: {settings}")
    report = {"settings":settings,"shots":[],"warnings":[]}
    tile = 240
    tile_h = round(tile*plan["height"]/plan["width"])
    board = Image.new("RGB",(3*tile,len(plan["shots"])*(tile_h+24)), "#1D2227")
    draw = ImageDraw.Draw(board)
    first = 0
    (dest/"keyframes").mkdir(exist_ok=True)
    for row,shot in enumerate(plan["shots"]):
        length = shot["frames"]
        visible, samples, stat = set(),[],{}
        for t in range(length):
            people = {}
            if names:
                with Image.open(dest/"ids"/f"frame-{first+t:04}.png") as img:
                    raw_ids = np.asarray(img)
                    peak = np.iinfo(raw_ids.dtype).max
                    ids = raw_ids.astype(np.int32)
                for i,name in enumerate(names,1):
                    code = round(peak*i/(len(names)+1))
                    ys,xs = np.where(abs(ids-code)<=1)
                    if len(xs)<24:
                        continue
                    visible.add(name)
                    people[name] = {"pixels":len(xs),"center_x":round(float(xs.mean())/ids.shape[1],4),
                                    "bounds":[int(xs.min()),int(ys.min()),int(xs.max()),int(ys.max())]}
            if t in (0,length//2,length-1) or t % 12==0:
                samples.append({"frame":t,"cast":people})
            if t==length//2:
                stat = people
        expected = set(shot["actors"])
        if visible-expected:
            raise ValueError(f"{shot['id']}: unexpected visible character IDs {visible-expected}")
        required = set(shot.get("expected",expected))
        if required-visible:
            report["warnings"].append(f"{shot['id']}: no visible pixels from {', '.join(sorted(required-visible))}")
        keyframes = {}
        for name,b in shot["actors"].items():
            for k in b["poses"]:
                keyframes.setdefault(k["frame"],[]).append([name,k["pose"]])
        for t in keyframes:
            shutil.copyfile(dest/"clay"/f"frame-{first+t:04}.png",dest/"keyframes"/f"{shot['id']}-{t:03}.png")
        report["shots"].append({"id":shot["id"],"start_frame":first,"frames":length,"visible":sorted(visible),
                                "midpoint":list(stat),"samples":samples,"keyframes":keyframes})
        for j,t in enumerate((length//8,length//2,length*7//8)):
            with Image.open(dest/"clay"/f"frame-{first+t:04}.png") as pic:
                board.paste(pic.convert("RGB").resize((tile,tile_h),Image.Resampling.LANCZOS),
                            (j*tile,row*(tile_h+24)+24))
        draw.text((8,row*(tile_h+24)+5),f"{shot['id']}   {shot['set']}   /   {shot['camera']['view']}   /   "
                  +", ".join(stat),fill="white")
        first += length
    board.save(dest/"storyboard.jpg",quality=91)
    report["media"] = {f:checksum(dest/f) for f in ("draft.mp4","depth.mp4","stage.blend","storyboard.jpg")}
    dump(dest/"verification.json",report)
    return report


def verified_take(folder, *, voiced=False):
    """Check the media, including the editable stage, before reusing a render."""
    try:
        report = json.loads((folder/"verification.json").read_text(encoding="utf8"))
        media = report["media"]
        required = {"stage.blend","draft.mp4","guides.json","timeline.json","storyboard.jpg","depth.mp4"}
        if voiced:
            required.add("preview.mp4")
        if not required <= media.keys():
            return None
        for name,expected in media.items():
            if Path(name).anchor or ".." in Path(name).parts:
                return None
            path = folder/name
            if not path.resolve().is_relative_to(folder.resolve()) or not path.is_file() or checksum(path)!=expected:
                return None
        return report
    except (OSError, ValueError, KeyError, TypeError, AttributeError):
        return None


def build(plan, out, blend=None, *, soundtrack=None, preflight=False, previous_mix=None):
    validate(plan)
    blender = binary("blender")
    version = subprocess.check_output([blender,"--version"],text=True).splitlines()[0]
    sources = [HERE/n for n in ("film.py","guide_bundle.py","sets.py","rooms.py","blender_film.py","blender_stage.py","prop_rig.py")]
    sources += [ROOT/"takefive"/n for n in ("stage.py","prop_library.py","placement.py")]
    if plan.get("world"):
        sources.extend([HERE/"production_blender.py",HERE/"physical_sets.py",ROOT/"takefive"/"acting.py",
                        ROOT/"takefive"/"choreography.py",ROOT/"takefive"/"workshop.py"])
    levels = {}
    if soundtrack:
        from takefive.audio import read_wav
        for shot in plan["shots"]:
            pcm,rate = read_wav(soundtrack.parent/(shot["id"]+"-camera.wav"))
            if rate!=48000 or len(pcm)!=shot["frames"]*2000:
                raise ValueError(f"{shot['id']}: dry recording does not match the Blender cut")
            energy = np.sqrt(np.mean(pcm.reshape(-1,2000)**2,axis=1))
            if plan.get("clay_mouth_flap",True):
                levels[shot["id"]] = np.clip((energy-.009)*5,0.,1.).round(3).tolist()
    # Probe the exact same picture inputs with the old music/effects mix. Changes to
    # the camera, timing, source files, manual edits or animated mouths miss this key.
    picture = digest(plan,version,[checksum(f) for f in sources],checksum(blend) if blend else "",levels)
    key = digest(picture,checksum(soundtrack) if soundtrack else "")[:16]
    takes = out/"takes"
    takes.mkdir(exist_ok=True,parents=True)
    dest = takes/key
    if report := verified_take(dest,voiced=bool(soundtrack)):
        return dest,report
    reuse = None
    if soundtrack and previous_mix and previous_mix.is_file():
        prior = takes/digest(picture,checksum(previous_mix))[:16]
        if prior!=dest:
            reuse = verified_take(prior,voiced=True)
    with staging(takes) as transaction, staging(out) as userdir:
        tmp = transaction/"take"
        tmp.mkdir()
        dump(tmp/"plan.json",plan)
        if soundtrack:
            shutil.copyfile(soundtrack,tmp/"mix.wav")
            dump(tmp/"levels.json",levels)
        env = dict(os.environ,CUDA_VISIBLE_DEVICES="-1",HIP_VISIBLE_DEVICES="-1",ROCR_VISIBLE_DEVICES="-1",
                   BLENDER_USER_RESOURCES=str(userdir),XDG_CACHE_HOME=str(userdir))
        cmd = [blender,"-b","-noaudio","--factory-startup","--disable-autoexec"]
        if reuse or blend:
            shutil.copyfile(prior/"stage.blend" if reuse else blend,tmp/"stage.blend")
            cmd.append(str(tmp/"stage.blend"))
        mode = "remix" if reuse else "existing" if blend else "build"
        cmd.extend(["--python-exit-code","1","--python",str(HERE/"blender_film.py"),
                    "--",str(tmp/"plan.json"),str(tmp),mode])
        if preflight:
            cmd.append("preflight")
        log = tmp/"blender.log"
        with log.open("wb") as stream:
            result = subprocess.run(cmd,cwd=userdir,env=env,stdout=stream,stderr=subprocess.STDOUT)
        if result.returncode:
            shutil.copyfile(log,out/"last-blender-error.log")
            raise RuntimeError(log.read_text(encoding="utf-8",errors="replace")[-3000:])
        if preflight and (tmp/"preflight.json").exists():
            return None,{"projection":json.loads((tmp/"preflight.json").read_text(encoding="utf8"))}
        if reuse:
            print("Reusing the Blender pictures and replacing the packed soundtrack.",flush=True)
            report = reuse
            report["pictures_from"] = prior.name
            for name in report["media"]:
                if name not in ("preview.mp4","stage.blend"):
                    (tmp/name).parent.mkdir(parents=True,exist_ok=True)
                    shutil.copyfile(prior/name,tmp/name)
            report["media"]["stage.blend"] = checksum(tmp/"stage.blend")
        else:
            encode(tmp/"clay",tmp/"draft.mp4",plan)
            encode(tmp/"depth",tmp/"depth.mp4",plan)
            report = audit(tmp,plan)
            guides = export(tmp,plan,report)
            report["media"]["timeline.json"] = checksum(tmp/"timeline.json")
            report["media"]["guides.json"] = checksum(tmp/"guides.json")
            for guide in guides["shots"].values():
                report["media"][guide["depth"]] = guide["depth_sha256"]
                if "picture" in guide:
                    report["media"][guide["picture"]] = guide["picture_sha256"]
                report["media"].update({k["image"]:k["sha256"] for k in guide["keyframes"]})
        if soundtrack:
            ffmpeg("-i",tmp/"draft.mp4","-i",tmp/"mix.wav","-map","0:v","-map","1:a","-c:v","copy",
                   "-c:a","aac","-b:a","160k","-movie_timescale","24000","-movflags","+faststart",tmp/"preview.mp4")
            from takefive.production import verify_film
            verify_film(tmp/"preview.mp4",report["settings"]["frames"],plan["width"],plan["height"])
            report["media"]["preview.mp4"] = checksum(tmp/"preview.mp4")
        dump(tmp/"verification.json",report)
        if dest.exists():
            # Preserve a previously edited take, even when its original receipt no longer matches.
            from uuid import uuid4
            dest = takes/(key+"-"+uuid4().hex[:8])
        try:
            tmp.rename(dest)
        except FileExistsError:
            if competing := verified_take(dest,voiced=bool(soundtrack)):
                return dest,competing
            raise
    return dest,report


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("source",type=Path,help="UTF-8 script (.txt) or editable plan (.json)")
    p.add_argument("--out",type=Path,help="Output project directory")
    p.add_argument("--shots",type=int,help="Shot count for prose without written cuts")
    p.add_argument("--seed",type=int,default=71937)
    p.add_argument("--runtime",type=Path,default=Path(os.environ.get("TAKEFIVE_RUNTIME",ROOT/"runtime")))
    p.add_argument("--plan-only",action="store_true")
    p.add_argument("--planner-model",help="Use this OpenRouter text model for casting and blocking")
    p.add_argument("--env-file",type=Path,help="Read OPENROUTER_API_KEY from this file")
    p.add_argument("--blend",type=Path,help="Render edited rigs or cameras from this existing stage.blend")
    args = p.parse_args()
    os.environ.update(CUDA_VISIBLE_DEVICES="-1",HIP_VISIBLE_DEVICES="-1",ROCR_VISIBLE_DEVICES="-1")
    rt = args.runtime.resolve()
    os.environ.setdefault("TAKEFIVE_MODEL",str(rt/"planner.gguf"))
    os.environ.setdefault("TAKEFIVE_LLAMA_COMPLETION",str(rt/"llama"/"llama-completion.exe"))
    out = (args.out or ROOT/"output"/"steering"/args.source.stem).resolve()
    out.mkdir(parents=True,exist_ok=True)
    raw = args.source.read_text(encoding="utf-8-sig")
    if args.source.suffix.lower()==".json":
        plan = json.loads(raw)
    else:
        if not raw.strip():
            p.error("The script is empty")
        if args.planner_model:
            from openrouter_client import CloudPlanner, OpenRouter, save
            planner = CloudPlanner(OpenRouter(args.env_file), args.planner_model)
            plan = direct(raw,args.shots,args.seed,out/"planner-cache",planner.ask)
            save(out/("planner-"+digest(plan)[:12]+".json"), {"model":planner.model,"requests":planner.receipts})
        else:
            print("Directing the script with the local CPU planner.",flush=True)
            plan = direct(raw,args.shots,args.seed,ROOT/"work"/"steering-language")
    validate(plan)
    plan_path = out/("plan-"+digest(plan)[:12]+".json")
    dump(plan_path,plan)
    print(f"Editable plan: {plan_path}",flush=True)
    if args.plan_only:
        return
    print("Building the animation with CPU Cycles and CPU compositing.",flush=True)
    dest,report = build(plan,out,args.blend.resolve() if args.blend else None)
    with staging(out) as publish:
        for filename in ("draft.mp4","depth.mp4","storyboard.jpg"):
            shutil.copyfile(dest/filename,publish/filename)
            os.replace(publish/filename,out/filename)
        dump(publish/"latest.json",{"take":str(dest.relative_to(out)),"plan":str(plan_path.relative_to(out)),
                                    "frames":report["settings"]["frames"],"warnings":report["warnings"]})
        os.replace(publish/"latest.json",out/"latest.json")
    print(f"Draft: {dest/'draft.mp4'}\nStage: {dest/'stage.blend'}",flush=True)
    for warning in report["warnings"]:
        print(warning)


if __name__=="__main__":
    main()
