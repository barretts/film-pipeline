"""Render a prepared film with local MiniMax H3 and recorded dialogue."""
import argparse
from contextlib import ExitStack
import json
import math
from pathlib import Path
import shutil
import sys
import time
from PIL import Image

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(ROOT))
from local_engine import private_engine
from voice_stem import voice_stem
from media_cache import accept, saved, content_graph, cached_asset
from setup_h3 import EXTENSIONS, FL2VA, FL2VA_SHA256, NODES, WEIGHTS, fl2va_receipt
from setup_h3 import REFMOD, REFMOD_FILES
from takefive.finishing import checksum, finish
from takefive.production import staging
from takefive.script import SHOTS, digest, dump, shot_ids
from shot_graph import Graph, slot, steering_frames


def read(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def model_frames(frames):
    return 5 + 17 * max(0, math.ceil((frames - 5) / 17))


def crop_photo(source, target, crop):
    with Image.open(source) as im:
        x, y, w, h = crop
        if not (0 <= x < x+w <= 1 and 0 <= y < y+h <= 1):
            raise ValueError(f"Crop outside {source.name}")
        box = tuple(round(n) for n in (x*im.width, y*im.height, (x+w)*im.width, (y+h)*im.height))
        im.convert("RGB").crop(box).save(target)


def installed_fl2va(models):
    receipt = models/"fl2va.json"
    if not receipt.is_file():
        return False
    if not (models/FL2VA).is_file() or read(receipt) != fl2va_receipt(models):
        raise ValueError("FL2VA checkpoint changed. Verify it with generation/setup_h3.py --fl2va CHECKPOINT")
    return True


def reference_inputs(g, direction, name, shot, length, text, clip, vae, audio_vae):
    refs = {f"ref_images.ref_image_{i}": g.add("LoadImage", image=f"cast-{role}.png")
            for i, role in enumerate(shot["cast"])}
    if not refs:
        refs["ref_images.ref_image_0"] = g.add("LoadImage", image=f"layout-{name}.png")
    if shot.get("guide"):
        refs["ref_videos.ref_video_0"] = steering_frames(g,f"steering-{name}.mp4")
    reference = g.add("MiniMaxH3ReferenceToVideo", clip=clip, vae=vae, audio_vae=audio_vae,
                      width=direction["camera_width"], height=direction["camera_height"],
                      length=length, ref_image_size="match", prompt=text, **refs)
    conditioning = g.add("SenseNovaH3DistilledBridge", conditioning=reference,
                         distilled_adapter="MiniMaxH3_SemanticBridge_v1.safetensors",
                         alpha=direction["bridge_alpha"], magnitude_match="per_token")
    photo_frames = shot.get("photo_frames", [0])
    if photo_frames:
        image = g.add("LoadImage", image=f"layout-{name}.png")
        for index in photo_frames:
            if not isinstance(index, int) or not 0 <= index < length:
                raise ValueError(f"Photographic anchor outside the {name} shot: {index}")
            conditioning = g.add("MiniMaxH3AddGuide", positive=conditioning, latent=slot(reference, 1),
                                 vae=vae, image=image, frame_idx=index)
    return reference, conditioning


def check_refmod(nodes):
    for file,expected in REFMOD_FILES.items():
        path = nodes/REFMOD/file
        if not path.is_file() or checksum(path)!=expected:
            raise ValueError(f"Missing or changed {file} in {REFMOD}. Check generation/setup_h3.py --refmod.")


def identity_reference(g,conditioning,vae,portrait):
    image = g.add("LoadImage",image=f"cast-{portrait}.png")
    # Extract in memory from this episode's own actor. No training or silent file writes.
    identity = g.add("MiniMaxH3RefModExtract",name="takefive",mode="Compressed Reference",
                     concept_type="identity",vae=vae,ref_resolution=320,pool_h=16,pool_w=16,latent_frames=1,
                     identity=0,merge=False,motion_only=False,multiplier=1,max_tokens=512,
                     background_retention=0.0,description="",save=False,**{"refs_image.ref_image_0":image})
    return g.add("MiniMaxH3RefModApply",conditioning=conditioning,mods=identity,override=False,
                 retention=1.0,curve_direction="constant",scramble_seed=-1,curve_shape="linear",
                 curve_value=1.0,graph_preset="(none)")


def stage_adapter(models,name,path):
    """Use only local tensor data, with the file digest in the graph/cache identity."""
    from safetensors import safe_open
    if path.suffix.lower()!=".safetensors":
        raise ValueError("An H3 sample adapter must be a .safetensors file")
    with safe_open(str(path),framework="np") as data:
        if not data.keys() or any("lora_" not in k.lower() for k in data.keys()):
            raise ValueError("Expected LoRA tensor pairs")
    sha = checksum(path)
    filename = "takefive-"+sha+".safetensors"
    target = models/"loras"/filename
    if not target.exists():
        with staging(target.parent) as tmp:
            shutil.copyfile(path,tmp/filename)
            (tmp/filename).rename(target)
    if checksum(target)!=sha:
        raise ValueError("Unexpected sample adapter digest")
    return dict(name=filename,sha256=sha,strength=.6,shot=name)


def graph_for(direction, name, shot, length, cast):
    g = Graph()
    first_frame = shot.get("model") == "fl2va"
    checkpoint = Path(FL2VA).name if first_frame else "minimax_h3_ref2va_pruned_int8_convrot.safetensors"
    model = g.add("UNETLoader", unet_name=checkpoint, weight_dtype="default")
    if adapter := shot.get("adapter"):
        if name!=adapter["shot"]:
            raise ValueError("The sample adapter is bound to a different shot")
        model = g.add("LoraLoaderModelOnly",model=model,lora_name=adapter["name"],strength_model=adapter["strength"])
    clip = g.add("CLIPLoader", clip_name="qwen3vl_32b_minimax_h3_nvfp4_awq.safetensors", type="minimax", device="default")
    vae = g.add("VAELoader", vae_name="minimax_h3_video_vae_fp16.safetensors")
    audio_vae = g.add("VAELoader", vae_name="minimax_h3_audio_vae_fp32.safetensors")
    text = shot["prompt"].replace("{line}", shot.get("line", cast.get(name, {}).get("line", "")))
    if first_frame:
        if shot.get("guide") or shot.get("photo_frames",[0]) != [0]:
            raise ValueError(f"Use REF2VA for steering or extra photo anchors in {name}")
        image = g.add("LoadImage", image=f"layout-{name}.png")
        last = {}
        if shot.get("end_frame")==length-1:
            last["last_frame"] = g.add("LoadImage",image=f"end-{name}.png")
        reference = conditioning = g.add("MiniMaxH3ImageToVideo", clip=clip, vae=vae, first_frame=image, **last,
                                         width=direction["camera_width"], height=direction["camera_height"],
                                         length=length, prompt=text)
    else:
        reference, conditioning = reference_inputs(g, direction, name, shot, length, text, clip, vae, audio_vae)
    if "end_frame" in shot and not (first_frame and shot["end_frame"]==length-1):
        # Padded model clips must hit the end pose before the editor trims them.
        end = g.add("LoadImage",image=f"end-{name}.png")
        conditioning = g.add("MiniMaxH3AddGuide",positive=conditioning,latent=slot(reference,1),
                             vae=vae,image=end,frame_idx=shot["end_frame"])
    if portrait := shot.get("refmod"):
        if first_frame or portrait not in direction["cast_crops"] or not portrait.startswith("face_"):
            raise ValueError("RefMod needs an actor portrait and REF2VA. Use --guide BEAT=blender.")
        conditioning = identity_reference(g,conditioning,vae,portrait)
    latent = slot(reference, 1)
    if not direction.get("generate_audio"):
        voice = g.add("LoadAudio", audio=f"voice-{name}.wav")
        latent = g.add("LCH3AudioSync", latent=latent, positive=conditioning,
                       audio_vae=audio_vae, audio=voice, start_seconds=0.0, when_short="silence")
        conditioning = slot(latent, 3)
    if first_frame:
        shifted = g.add("MiniMaxH3SigmaShift", model=model, shift_video=12.0, shift_audio=3.0)
        schedule = g.add("BetaSamplingScheduler", model=shifted, steps=8, alpha=.5, beta=.7)
    else:
        turbo = g.add("LoraLoaderModelOnly", model=model, lora_name="minimax_h3_ref2v_turbo_4step_v0.1_comfyui_bf16.safetensors", strength_model=1.0)
        detailed = direction.get("guided_quality")=="detail" and shot.get("model")=="ref2va" and shot.get("guide")
        sparse = g.add("Ref2VAVSAGatePatch", model=turbo, gate_file="fasth3_vsa_gate.safetensors", sparsity=.45 if detailed else direction["sparsity"])
        shifted = g.add("MiniMaxH3SigmaShift", model=sparse, shift_video=direction["shift_video"], shift_audio=direction["shift_audio"])
        schedule = g.add("BasicScheduler", model=shifted, scheduler="sgm_uniform", steps=6 if detailed else direction["steps"], denoise=1.0)
    guider = g.add("BasicGuider", model=shifted, conditioning=conditioning)
    noise = g.add("RandomNoise", noise_seed=shot["seed"])
    sampler = g.add("KSamplerSelect", sampler_name="er_sde")
    samples = g.add("SamplerCustomAdvanced", noise=noise, guider=guider, sampler=sampler,
                    sigmas=schedule, latent_image=latent)
    picture = g.add("VAEDecode", samples=slot(samples, 1) if first_frame else samples, vae=vae)
    if "edit_frames" in shot:
        picture = g.add("ImageFromBatch",image=picture,batch_index=shot["head"],length=shot["edit_frames"])
    audio = {}
    if direction.get("generate_audio"):
        audio["audio"] = g.add("VAEDecodeAudio", samples=samples, vae=audio_vae)
    video = g.add("CreateVideo", images=picture, fps=24, **audio)
    dest = g.add("SaveVideo", video=video, filename_prefix="h3-"+name, format="mp4", **{"format.codec": "auto"})
    return g.nodes, dest[0]


def prepare(bundle, looks, direction, jobs, machine):
    scene, timing = read(bundle/"scene.json"), read(bundle/"render.json")["timing"]
    names = shot_ids(scene)
    if timing["fps"] != 24 or timing["rate"] != 48000 or len(timing["lengths"]) != len(names):
        raise ValueError("H3 requires a frame count per shot at 24 fps with 48 kHz audio.")
    if set(direction["shots"]) != set(names):
        raise ValueError("The H3 direction file must name every shot in the edit.")
    jobs.mkdir(parents=True, exist_ok=True)
    with staging(jobs) as scratch:
        stage = scratch/"job"
        inputs = stage/"input"
        inputs.mkdir(parents=True)
        for role, crop in direction["cast_crops"].items():
            crop_photo(looks/(role+".png"), inputs/f"cast-{role}.png", crop)
        plan = {"direction": direction, "shots": {}, "runtime": machine, "weights": WEIGHTS.copy()}
        for name, scripted, frames in zip(names, scene["shots"], timing["lengths"], strict=True):
            shot = direction["shots"][name].copy()
            if "dialogue" in scripted:
                shot["line"] = " ".join(d["text"] for d in scripted["dialogue"] if d["source"]=="on_screen")
            target = inputs/f"layout-{name}.png"
            source = looks/(name+".png")
            if "opening_crop" in shot:
                crop_photo(source, target, shot["opening_crop"])
            else:
                shutil.copyfile(source, target)
            if "end_frame" in shot:
                if shot["end_frame"]!=frames-1:
                    raise ValueError(f"End pose must match the last edit frame of {name}")
                shutil.copyfile(looks/f"end_{name}.png",inputs/f"end-{name}.png")
            head = shot.get("head",0)
            if "end_frame" in shot:
                shot["end_frame"] += head
            length = model_frames(frames+head+shot.get("tail",0))
            guide = shot.get("guide")
            if guide:
                target = inputs/f"steering-{name}.mp4"
                shutil.copyfile(bundle/"guides"/(name+".mp4"),target)
                if guide["frames"]!=length or checksum(target)!=guide["sha256"]:
                    raise ValueError(f"Steering video or duration changed for {name}")
            voice = bundle/(name+"-camera.wav")
            cast = scene.get("cast", {})
            speaking = name in cast or bool(shot.get("line"))
            voice_stem(voice if speaking or voice.is_file() else None, inputs/f"voice-{name}.wav", length * 2000, head * 2000)
            graph, output = graph_for(direction, name, shot, length, cast)
            assets = {n["inputs"][field] for n in graph.values() for kind,field in
                      (("LoadAudio","audio"),("LoadImage","image"),("LoadVideo","file")) if n["class_type"] == kind}
            media = {filename: checksum(inputs/filename) for filename in sorted(assets)}
            weights = WEIGHTS
            if shot.get("model") == "fl2va":
                plan["weights"][FL2VA] = FL2VA_SHA256
                weights = {key:value for key,value in plan["weights"].items()
                           if key == FL2VA or key.startswith(("text_encoders/", "vae/"))}
            providers = [NODES,REFMOD_FILES] if shot.get("refmod") else NODES
            legacy = digest("h3-reference-v1", graph, media, weights, providers, machine["tested_comfy_commit"])
            key = digest("h3-content-v2",content_graph(graph,media),weights,providers,machine["tested_comfy_commit"])
            plan["shots"][name] = {"frames": frames, "guide_frames": length, "graph": graph,
                                   "output": output, "media": media, "key": key, "legacy_key":legacy}
            # Saving the same batch before the trim doesn't change the content key or invalidate old takes.
            if "edit_frames" in shot:
                from takefive.handles import capture
                extra=capture(graph,name)
                if extra:
                    plan["shots"][name]["capture"]=extra
        job = jobs/digest(plan)[:16]
        if not job.is_dir():
            (stage/"runs").mkdir()
            dump(stage/"plan.json", plan)
            try:
                stage.rename(job)
            except FileExistsError:
                if not (job/"plan.json").is_file():
                    raise
        for shot in plan["shots"].values():
            for filename, expected in shot["media"].items():
                if checksum(job/"input"/filename) != expected:
                    raise ValueError(f"Prepared H3 input changed: {filename}")
    return job, plan


class RenderSession(ExitStack):
    """Reuse only this episode's engine with byte-identical inputs for prompt/seed retries."""
    engine = None

    def acquire(self,machine,models,nodes,job,plan,*,refmod=False):
        extensions = (*EXTENSIONS,REFMOD) if refmod else EXTENSIONS
        if refmod:
            check_refmod(nodes)
        identity = (machine,models,nodes,extensions,{name:shot["media"] for name,shot in plan["shots"].items()})
        if self.engine is not None and identity!=self.identity:
            self.close()
            self.engine = None
        if self.engine is None:
            self.identity = identity
            self.engine = self.enter_context(private_engine(machine,models,job,job/"runs",
                                                           node_directory=nodes,extensions=extensions))
        return self.engine


def batch_order(direction,names):
    def group(name):
        shot = direction["shots"][name]
        return (shot.get("model")!="fl2va",shot.get("adapter",{}).get("name",""))
    return sorted(names,key=group)


def render_takes(job, plan, models, nodes, selected, *, activity=None,session=None,correcting=False):
    if read(models/"installed.json") != WEIGHTS:
        raise ValueError("Install the pinned H3 weights using generation/setup_h3.py first.")
    for rel, (_, expected) in NODES.items():
        if checksum(nodes/rel) != expected:
            raise ValueError(f"H3 node implementation changed: {rel}")
    if any(name not in plan["shots"] for name in selected):
        raise ValueError(f"Unknown shot. Choose from {', '.join(plan['shots'])}.")
    if any(plan["direction"]["shots"][name].get("model") == "fl2va" for name in selected) and not installed_fl2va(models):
        raise ValueError("Install the dialogue checkpoint with generation/setup_h3.py --fl2va CHECKPOINT")
    for name in selected:
        if adapter := plan["direction"]["shots"][name].get("adapter"):
            if checksum(models/"loras"/adapter["name"])!=adapter["sha256"]:
                raise ValueError("Changed sample adapter")
    cache = job.parent/"shot-cache"
    missing = []
    for name in selected:
        if activity is not None:
            activity[name] = {"source":"job","seconds":0}
        if saved(job, "picture", name):
            continue
        spec = plan["shots"][name]
        previous = cached_asset(cache/spec["key"],"picture",name)
        if not previous and "legacy_key" in spec:
            legacy = saved(cache/spec["legacy_key"],"picture",name)
            if legacy:
                previous = accept(legacy,cache/spec["key"],"picture",name,plan)
                original = cache/spec["legacy_key"]/"cost.json"
                if original.is_file():
                    shutil.copyfile(original,cache/spec["key"]/"cost.json")
        if previous:
            accept(previous, job, "picture", name, plan)
            if activity is not None:
                activity[name]["source"] = "cache"
        else:
            missing.append(name)
    if missing:
        machine = dict(plan["runtime"])
        for field in ("python", "comfy_directory"):
            machine[field] = str((ROOT/machine[field]).resolve())
        if plan["direction"].get("engine")=="batch":
            missing = batch_order(plan["direction"],missing)
            machine["retain_models"] = True
        with ExitStack() as stack:
            pool = session if session is not None else stack.enter_context(RenderSession())
            enable = any(plan["direction"]["shots"][n].get("refmod") for n in missing)
            engine = None
            for name in missing:
                shot = plan["shots"][name]
                started = time.monotonic()
                from takefive.allowance import job as budgeted
                width=plan["direction"].get("camera_width",360)
                estimate=round((18+.95*shot["guide_frames"])*(width/360)**1.7)
                targets={shot["output"]: ("picture", name)}
                capture=shot.get("capture")
                if capture:
                    targets[capture["output"]]=("full",name)
                correction = ("motion",name) if correcting else None
                with budgeted("motion",name,estimate,correction=correction):
                    if engine is None:
                        engine = pool.acquire(machine,models,nodes,job,plan,refmod=enable)
                        print("Inference log", engine.log, flush=True)
                    print(f"Generating {name} with MiniMax H3, {shot['guide_frames']} frames", flush=True)
                    pictures=engine.run(shot["graph"],targets)
                    result=pictures[("picture",name)]
                seconds = round(time.monotonic()-started,2)
                if activity is not None:
                    activity[name] = {"source":"generated","seconds":seconds}
                take = accept(result, cache/shot["key"], "picture", name, plan)
                if capture:
                    from takefive.handles import remember
                    remember(take,pictures[("full",name)],capture)
                dump(cache/shot["key"]/"cost.json", {"seconds":seconds, "frames":shot["guide_frames"]})
                print("Saved", accept(take, job, "picture", name, plan), flush=True)
    takes = {name: saved(job, "picture", name) for name in selected}
    if not all(takes.values()):
        raise RuntimeError("A MiniMax H3 take is missing from the edit.")
    return takes


def render(job, plan, models, nodes, bundle, selection, out, framing=None):
    selected = list(plan["shots"]) if selection == "all" else [selection]
    takes = render_takes(job,plan,models,nodes,selected)
    if selection != "all":
        return takes[selection]
    cut = finish(bundle, out, takes, "Local MiniMax H3 Ref2VA INT8 / four-step Turbo / original dialogue", framing)
    # Keep the exact graphs and source fingerprints beside the portable edit.
    provenance = cut/"h3-generation.json"
    if not provenance.exists():
        with staging(cut) as temporary:
            staged = temporary/provenance.name
            dump(staged, plan)
            staged.replace(provenance)
    return cut/"film.mp4"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("prepare", "render"))
    parser.add_argument("--shot", default="all", help="A shot ID from the screenplay, or all.")
    parser.add_argument("--bundle", type=Path, default=ROOT/"films"/"office")
    parser.add_argument("--looks", type=Path, default=ROOT/"films"/"dispatch-looks")
    parser.add_argument("--direction", type=Path, default=HERE/"h3-office.json")
    parser.add_argument("--jobs", type=Path, default=HERE/"h3-ready")
    parser.add_argument("--out", type=Path, default=ROOT/"output"/"minimax-h3")
    args = parser.parse_args()
    bundle = args.bundle.resolve()
    job, plan = prepare(bundle, args.looks.resolve(), read(args.direction), args.jobs.resolve(), read(HERE/"machine.json"))
    print("H3 shot package", job, flush=True)
    if args.action == "render":
        edit = args.direction.with_suffix(".framing.json")
        print(render(job, plan, ROOT/"runtime"/"h3-models", ROOT/"runtime"/"h3-nodes",
                     bundle, args.shot, args.out.resolve(), read(edit) if edit.is_file() else None), flush=True)


if __name__ == "__main__":
    main()
