"""Produce a guided H3 clip from a rendered take, its script and frozen assets."""
import hashlib
import json
from html import escape
from pathlib import Path
import re
import secrets
import shutil
import subprocess
import tempfile

from h3 import ROOT, model_frames, read
from local_engine import private_engine
from make_film import exclusive
from workflows import Graph, slot, steering_frames
from takefive.finishing import checksum
from takefive.production import ffmpeg, probe, staging


def episode_guides(project, direction, timing, guides, fingerprints):
    """Conform Blender steering to the same cut and model grid as the dry performance."""
    if not guides:
        return
    shots = direction["shots"]
    unknown = guides.keys()-shots.keys()
    if unknown:
        raise ValueError("Unknown guide shots: "+", ".join(sorted(unknown)))
    folder = project/"guides"
    folder.mkdir(exist_ok=True)
    for name,frames in zip(shots,timing["lengths"],strict=True):
        if name not in guides:
            continue
        source = guides[name]
        info = probe(source)
        stream = next((s for s in info["streams"] if s["codec_type"]=="video"),None)
        if stream is None:
            raise ValueError(f"{name} has no steering video")
        seconds = float(stream.get("duration",info["format"].get("duration","0")))
        if abs(seconds*24-frames)>.5:
            raise ValueError(f"{name} needs {frames} frames at 24 fps, steering lasts {seconds:.3f} seconds")
        head = shots[name].get("head",0)
        length = model_frames(frames+head+shots[name].get("tail",0))
        width,height = direction["camera_width"],direction["camera_height"]
        if abs(stream["width"]*height/(stream["height"]*width)-1)>.05:
            raise ValueError(f"Use the episode's portrait aspect ratio for {name} steering")
        # REF2VA encodes steering at the reference's own size. Feeding it a
        # second 576x1024 sequence can swamp 16 GB cards. Keep all the motion
        # frames on the preview grid and leave the camera and photos untouched.
        if (width,height)==(576,1024):
            width,height = 352,640
        # H3 rounds reference lengths down to its 5+17n grid. Pad the tail
        # explicitly so the last part of a directed action cannot disappear.
        path = folder/(name+".mp4")
        with staging(folder) as temp:
            out = temp/path.name
            vf = (f"fps=24,scale={width}:{height},setsar=1,trim=end_frame={frames},"
                  f"tpad=start_mode=clone:start={head}:stop_mode=clone:stop={length-frames-head}")
            ffmpeg("-xerror","-i",source,"-map","0:v:0","-an","-vf",vf,"-c:v","libx264","-crf","14",
                   "-pix_fmt","yuv420p","-video_track_timescale","24000",out)
            if (int(probe(out)["streams"][0].get("nb_frames",0))!=length
                    or checksum(source)!=fingerprints[name]):
                raise ValueError(f"Unexpected length or changed source for {name} steering")
            out.replace(path)
        # The supplied moving reference controls blocking after the opening frame.
        shots[name]["photo_frames"] = [0]
        shots[name]["guide"] = {"sha256":checksum(path),"source":fingerprints[name],"frames":length}
        shots[name]["prompt"] += " Follow <Video 1> for blocking and timing. Use the photographed cast and set."


def find_take(source, film, name):
    for request in sorted((source.parent/"takes").glob("*/request.txt"),
                          key=lambda p:p.stat().st_mtime_ns, reverse=True):
        target = request.parent/name
        if not (target/"steering.mp4").is_file():
            continue
        try:
            payload = json.loads(request.read_text(encoding="utf-8").splitlines()[-1])
        except (ValueError, IndexError):
            continue
        if payload.get("film") == film:
            return target
    return None


def pin_take(source, film, shot, take_id):
    """Copy the guide into its own video job and record the exact inputs."""
    if not re.fullmatch(r"[0-9a-f]{32}", take_id):
        raise ValueError("Guide take must be a Blender take ID")
    name = shot["id"]
    if not re.fullmatch(r"[a-zA-Z0-9_-]+", name):
        raise ValueError("Invalid shot ID")
    takes = source.parent/"takes"
    approved = takes/take_id
    original = json.loads((approved/"request.txt").read_text(encoding="utf-8").splitlines()[-1])["film"]
    previous = next((item for item in original["shots"] if item["id"] == name), None)
    appearance = {"asset_variants", "room_reference"}

    def staging_fields(item):
        return {key:value for key,value in item.items() if key not in appearance}

    if (previous is None or staging_fields(previous) != staging_fields(shot)
            or any(original[key] != film[key] for key in ("fps", "size"))
            or original["locations"][previous["set"]] != film["locations"][shot["set"]]):
        raise ValueError("Pinned guide requires the original shot direction, location, size and fps")
    guide_files = {
        "scene.json": approved/"scene.json",
        **{f"{name}/{file}": approved/name/file for file in ("steering.mp4","first.png","last.png")},
    }
    data = {key:path.read_bytes() for key,path in guide_files.items()}
    hashes = {key:hashlib.sha256(content).hexdigest() for key,content in data.items()}
    film_hash = hashlib.sha256(json.dumps(film,sort_keys=True).encode()).hexdigest()
    receipt = {"take":take_id,"shot":name,"film_sha256":film_hash,"files":hashes}
    signature = hashlib.sha256(json.dumps(receipt,sort_keys=True).encode()).hexdigest()
    job = takes/("pinned-"+signature[:32])
    target = job/name
    target.mkdir(parents=True,exist_ok=True)
    with exclusive(job):
        for key,content in data.items():
            path = job/key
            if path.exists():
                if hashlib.sha256(path.read_bytes()).hexdigest() != hashes[key]:
                    raise ValueError(f"Pinned input changed: {path}")
                continue
            pending = path.with_suffix(".tmp")
            pending.write_bytes(content)
            pending.replace(path)
        pin_record = job/"guide-pin.json"
        if not pin_record.exists():
            pending = pin_record.with_suffix(".tmp")
            pending.write_text(json.dumps(receipt,indent=2),encoding="utf-8")
            pending.replace(pin_record)
    return target


def direction(film, shot, target, board, model):
    variants = shot.get("asset_variants", {})
    assets = film["assets"]
    if (not isinstance(variants,dict)
            or any(key not in shot.get("assets",[]) or not isinstance(variant,str)
                   or variant not in assets or variant in variants
                   for key,variant in variants.items())
            or len(set(variants.values())) != len(variants)):
        raise ValueError("Shot asset variants must map listed assets to distinct catalog IDs")
    if variants:
        assets = {key:asset for key,asset in assets.items() if key not in variants}
        shot = shot | {"assets":[variants.get(key,key) for key in shot["assets"]]}
    prompt = """Direct this shot for MiniMax H3 reference-to-video. Select the visible
cast and one finished location image from the available asset IDs. Use other assets
only when essential. Return JSON with references (ordered list of asset IDs, maximum
9) and prompt (string). Assign each <Picture N> its role and <Video 1> camera,
screen positions, timing, blocking and marker replacement. Describe a continuous
finished shot including the specified sound cues. Verbatim spoken lines may appear
only if the shot explicitly supplies them. For a shot without lines keep the people
silent, without speech or lip movement. The attached images show
the guide endpoints and the available asset board. Use the film as creative source.
"""
    if variants:
        prompt += ("Use each assigned variant as the on-screen appearance for its character or "
                   "object. Include these exact reference IDs: "+", ".join(variants.values())+"\n")
    prompt += json.dumps(dict(shot=shot, style=film["style"], location=film["locations"][shot["set"]],
                              assets=assets),ensure_ascii=False)
    cli = shutil.which("codex.cmd") or shutil.which("codex")
    if not cli:
        raise RuntimeError("Codex CLI is required for H3 direction")
    with tempfile.TemporaryDirectory() as scratch:
        output = Path(scratch)/"direction.json"
        args = [cli,"exec","--ephemeral","--skip-git-repo-check","--sandbox","read-only","-m",model]
        for image in [target/"first.png",target/"last.png",board]:
            args.extend(["-i",str(image)])
        subprocess.run([*args,"-o",str(output),"-"],input=prompt.encode(),cwd=scratch,check=True)
        result = read(output)
    refs = result["references"]
    if (not isinstance(refs,list) or len(refs)>9 or len(set(refs))!=len(refs)
            or any(r not in assets for r in refs) or not result["prompt"].strip()):
        raise ValueError("Invalid H3 reference selection or prompt")
    if not set(variants.values()).issubset(refs):
        raise ValueError("H3 direction must bind every assigned asset variant")
    room = shot.get("room_reference")
    if room and room not in refs:
        raise ValueError(f"H3 direction must bind the shot's room_reference {room}")
    return result


def build_graph(plan, size, frames):
    g = Graph()
    model = g.add("UNETLoader", unet_name="minimax_h3_ref2va_pruned_int8_convrot.safetensors",weight_dtype="default")
    clip = g.add("CLIPLoader",clip_name="qwen3vl_32b_minimax_h3_nvfp4_awq.safetensors",type="minimax",device="default")
    vae = g.add("VAELoader",vae_name="minimax_h3_video_vae_fp16.safetensors")
    audio_vae = g.add("VAELoader",vae_name="minimax_h3_audio_vae_fp32.safetensors")
    refs = {f"ref_images.ref_image_{i}":g.add("LoadImage",image=key+".png")
            for i,key in enumerate(plan["references"])}
    guide = steering_frames(g,"steering.mp4")
    ref = g.add("MiniMaxH3ReferenceToVideo",clip=clip,vae=vae,audio_vae=audio_vae,
                width=size[0],height=size[1],length=frames,ref_image_size="match",
                prompt=plan["prompt"],**refs,**{"ref_videos.ref_video_0":guide})
    samples = g.add("SamplerCustomAdvanced",noise=g.add("RandomNoise",noise_seed=plan["seed"]),
                    guider=g.add("BasicGuider",model=model,conditioning=ref),
                    sampler=g.add("KSamplerSelect",sampler_name="res_multistep"),
                    sigmas=g.add("BasicScheduler",model=model,scheduler="simple",steps=20,denoise=1.0),
                    latent_image=slot(ref,1))
    video = g.add("CreateVideo",images=g.add("VAEDecode",samples=samples,vae=vae),
                  audio=g.add("VAEDecodeAudio",samples=samples,vae=audio_vae),fps=24.0)
    output = g.add("SaveVideo",video=video,filename_prefix="shot",format="mp4",**{"format.codec":"h264"})
    return g.nodes, output[0]


def video(source, film, shot, target, model, prepare_only, seed=None):
    library = source.parent/"asset-library"
    job = target/"guided-h3"
    job.mkdir(exist_ok=True)
    with exclusive(job):
        final = job/"video.mp4"
        config = job/"direction.json"
        if seed is not None and config.exists() and read(config)["seed"] != seed:
            raise ValueError("An H3 direction already exists for a different seed")
        if final.exists():
            return final
        inputs = job/"input"
        inputs.mkdir(exist_ok=True)
        if not config.exists():
            plan = direction(film,shot,target,library/"review.jpg",model)
            plan["seed"] = secrets.randbits(48) if seed is None else seed
            temp = config.with_suffix(".tmp")
            temp.write_text(json.dumps(plan,indent=2),encoding="utf-8")
            temp.replace(config)
        plan = read(config)
        for key in plan["references"]:
            shutil.copyfile(library/"looks"/(key+".png"),inputs/(key+".png"))
        shutil.copyfile(target/"steering.mp4",inputs/"steering.mp4")
        scene = read(target.parent/"scene.json")
        frames = next(s["frames"] for s in scene["shots"] if s["id"]==shot["id"])
        width,height = film["size"]
        ratio = min(1,1024/max(width,height))
        size = [max(32,round(n*ratio/32)*32) for n in (width,height)]
        graph, output = build_graph(plan,size,round(frames*24/film["fps"]))
        graph_file = job/"graph.json"
        graph_file.write_text(json.dumps(graph,indent=2))
        pictures = [("First Blender frame","../first.png"),("Last Blender frame","../last.png")]
        pictures.extend((f"Picture {i}: {key}",f"input/{key}.png")
                        for i,key in enumerate(plan["references"],1))
        figures = "".join(f'<figure><img src="{escape(path,quote=True)}" width="320">'
                          f'<figcaption>{escape(label)}</figcaption></figure>' for label,path in pictures)
        (job/"review.html").write_text('<!doctype html><meta charset="utf-8"><title>Shot inputs</title>'
            '<style>main{display:flex;flex-wrap:wrap}figure{margin:8px}body{max-width:1100px;font:16px system-ui}'
            'p{white-space:pre-wrap}</style><main>'+figures+'</main><p>'+escape(plan["prompt"])+'</p>',encoding="utf-8")
        if prepare_only:
            return graph_file
        rt = ROOT/"runtime"
        machine = {"python":str(rt/"inference-env/Scripts/python.exe"),"comfy_directory":str(rt/"comfyui")}
        with private_engine(machine,rt/"h3-models",job,job) as engine:
            path = engine.run(graph,{output:"video"})["video"]
            tmp = job/"encoded.mp4"
            subprocess.run(["ffmpeg","-v","error","-y","-i",str(path),"-vf",
                            f"fps={film['fps']},scale={width}:{height},setsar=1",
                            "-t",str(frames/film["fps"]),"-c:v","libx264","-pix_fmt","yuv420p",
                            "-c:a","aac",str(tmp)],check=True)
            tmp.replace(final)
        return final
