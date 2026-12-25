"""Render an exported Blender timeline with local FLUX and MiniMax H3."""
from itertools import accumulate
from pathlib import Path
import shutil
import wave

import h3
import opening_frames
from episode_guides import episode_guides
from make_film import exclusive
from story_pictures import episode_recipes, SERIAL_STYLE, STYLE
from takefive.casting import freeze, materialize
from takefive.finishing import checksum, normalize, write_shot_list
from takefive.production import assemble, ffmpeg
from takefive.script import ROOT, WORK, digest, dump, shot_ids


def configure_motion(direction, width, height, guided_quality):
    direction.update(camera_width=width, camera_height=height, engine="batch",
                     generate_audio=True, guided_quality=guided_quality)


def cut_beats(plan, names, sample=None):
    """Give every authored camera cut its screenplay beat. One beat may cover several cuts."""
    if sample:
        plan = dict(plan, shots=[s for s in plan["shots"] if s["id"] in names])
    if len(plan["shots"]) == 1 and len(names) > 1:
        plan = dict(plan, shots=[dict(plan["shots"][0], id=n) for n in names])
    if shot_ids(plan) != names:
        raise ValueError("The screenplay beats and authored camera cuts differ. Check the shot assignments.")
    return plan


def prepare(folder, manifest, story, plan, sources, args):
    shots = manifest["shots"]
    names = shot_ids(manifest)
    width, height = manifest["width"], manifest["height"]
    lengths = [shot["frames"] for shot in shots]
    if manifest["fps"] != 24 or any(type(n) is not int or n < 1 for n in lengths):
        raise ValueError("The Blender export must give each H3 shot a positive frame count at 24 fps.")
    if any(type(n) is not int or n < 32 or n % 32 for n in (width, height)):
        raise ValueError("The Blender export must use positive image dimensions divisible by 32.")
    timing = {
        "fps": 24, "rate": 48000, "lengths": lengths,
        "starts": list(accumulate(lengths, initial=0))[:-1], "frames": sum(lengths),
    }
    if plan is None:
        plan = dict(title="Blender-guided film", state=dict(people={}, places={}, props={}, references={}),
                    shots=[dict(id=n, place="", visible=[], lines=[], action=story.strip()) for n in names])
    plan = cut_beats(plan, names, args.sample)
    materialize(folder, sources)
    look = SERIAL_STYLE if args.style == STYLE else args.style
    photos, direction, assets = episode_recipes(
        plan, timing, [], args.seed if args.seed is not None else 4101, look, args.preview, authored=True)
    photos.update(width=width, height=height)
    configure_motion(direction, width, height, getattr(args, "guided_quality", "standard"))
    looks = folder / "looks"
    looks.mkdir(exist_ok=True)
    guides = {}
    for name, shot, beat in zip(names, shots, plan["shots"], strict=True):
        binding = direction["shots"][name]
        refs, labels = binding["references"], binding["labels"]
        brief = " ".join([beat["action"], *(line["text"] for line in beat["lines"])])
        guides[name] = folder / shot["guide"]
        opening, ending = f"blocking_{name}", f"blocking_end_{name}"
        for endpoint, ref in (("opening", opening), ("ending", ending)):
            shutil.copyfile(folder / shot[endpoint], looks / (ref + ".png"))
        style = (f"{look} Photograph the action on location. Use image 1 only as a spatial diagram "
                 "for camera angle, scale, positions, poses and occlusion. Replace all proxy shapes "
                 "with real subjects and detailed natural materials. Match the photographs exactly. "
                 + " ".join(f"Image {i}: {label}." for i,label in enumerate(labels, 2))
                 + f" {brief} Single full-frame photograph, no lettering or borders.")
        photos["shots"][name] = {
            "references": [opening, *refs], "prompt": style, "start_from_layout": True,
            "seed": int(digest("blender-guide-photo", shot, brief)[:8], 16),
        }
        if shot["frames"] > 1:
            photos["shots"]["end_" + name] = {
                "references": [ending, *refs, name], "start_from_layout": True,
                "prompt": style + " The final image supplies continuity with the opening photograph. "
                          "Follow image 1 for the new framing at the end of the action.",
                "seed": int(digest("blender-guide-end", shot, brief)[:8], 16),
            }
        direction["shots"][name] = {
            "cast": binding["cast"], "model": "ref2va", "photo_frames": [0],
            "prompt": (
                "A continuous cinematic shot. Follow <Video 1> for the exact camera movement, "
                "world layout, blocking, action timing and poses only. Preserve photographic realism. "
                + (" ".join(f"<Picture {i}> {label}." for i,label in enumerate(labels[1:], 1))
                   if binding["cast"] else "Match the opening photograph <Picture 1>.")
                + " Keep the same characters and scene throughout. No added cuts. "
                "Generate natural location sound and synchronized sound effects for the visible action."
                + ("\nFilm brief:\n" + brief if brief else "")
            ),
            "seed": int(digest("blender-guide-motion", shot, brief)[:8], 16),
        }
        if getattr(args, "motion_text", None):
            direction["shots"][name]["prompt"] = args.motion_text[name]
        if shot["frames"] > 1:
            direction["shots"][name]["end_frame"] = shot["frames"] - 1

    (folder / "input.txt").write_text(story, encoding="utf-8")
    dump(folder / "scene.json", {"title": plan["title"], "shots": plan["shots"]})
    dump(folder / "render.json", {"format": 1, "width": width, "height": height, "timing": timing, "shot_keys": {}})
    dump(folder / "opening-frames.json", photos)
    write_shot_list(folder, names, lengths)
    episode_guides(folder, direction, timing, guides, {name: checksum(path) for name, path in guides.items()})
    dump(folder / "motion.json", direction)
    return names, timing, direction, plan, assets


def render(folder, manifest, story, plan, sources, args, *, supplied_photos=None):
    """Generate one set of takes and assemble them at the Blender shot lengths."""
    folder = Path(folder).resolve()
    runtime = ROOT / "runtime"
    names, timing, direction, plan, assets = prepare(folder, manifest, story, plan, sources, args)
    queue = WORK / "story-gpu"
    queue.mkdir(parents=True, exist_ok=True)
    activity = {}
    with exclusive(queue):
        if supplied_photos is not None:
            # Use the same photo anchors and cast bindings for provider comparisons.
            for key in [*assets, *names, *("end_" + name for name in names if "end_frame" in direction["shots"][name])]:
                source = supplied_photos[key]
                dest = folder / "looks" / (key + ".png")
                if source.suffix.lower() == ".png":
                    shutil.copyfile(source, dest)
                else:
                    ffmpeg("-i", source, "-frames:v", 1, dest)
        elif args.flux3:
            from flux3 import photographs
            photographs(folder, manifest, args, assets)
        else:
            opening_frames.render(folder, runtime)
        freeze(folder, plan, assets)
        job, plan = h3.prepare(folder, folder / "looks", direction, WORK / "story-motion",
                               h3.read(Path(__file__).with_name("machine.json")))
        dump(folder / "h3-generation.json", plan)
        takes = h3.render_takes(job, plan, runtime / "h3-models", runtime / "h3-nodes", names,
                                activity=activity)
    shots = folder / "shots"
    shots.mkdir(exist_ok=True)
    for name, frames in zip(names, timing["lengths"], strict=True):
        normalize(takes[name], shots / (name + ".mp4"), manifest["width"], frames, height=manifest["height"])
    # Take audio from the original H3 clips before picture normalization drops it.
    # Discard the padded tail at exactly the same frame as the picture cut.
    inputs, filters = [], []
    for i, (name, frames) in enumerate(zip(names, timing["lengths"], strict=True)):
        inputs.extend(["-i", takes[name]])
        # A take can end a few samples before its last frame. Fill up to one frame with
        # silence. A larger shortfall still fails the length check below.
        filters.append(f"[{i}:a]aresample=48000,apad=pad_len=2000,atrim=end_sample={frames*2000},"
                       f"asetpts=N/SR/TB[a{i}]")
    filters.append("".join(f"[a{i}]" for i in range(len(names))) +
                   f"concat=n={len(names)}:v=0:a=1[mix]")
    mix = folder / "mix.wav"
    ffmpeg(*inputs, "-filter_complex", ";".join(filters), "-map", "[mix]", "-c:a", "pcm_s16le", mix)
    with wave.open(str(mix), "rb") as audio:
        if audio.getnframes() != timing["frames"] * 2000:
            raise ValueError("H3 audio duration does not match the Blender edit.")
    movie = folder / "film.mp4"
    measured = assemble(folder, movie)
    dump(folder / "run.json", {
        "media": measured, "shots": len(names), "sha256": checksum(movie),
        "motion": activity, "guide_export_sha256": checksum(folder / "guide-export.json"),
    })
    return movie
