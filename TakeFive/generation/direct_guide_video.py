"""Render an exported Blender timeline with local FLUX and MiniMax H3."""
from itertools import accumulate
from pathlib import Path
import shutil
import wave

import h3
import opening_frames
from episode_guides import episode_guides
from make_film import exclusive
from takefive.finishing import checksum, normalize, write_shot_list
from takefive.production import assemble, ffmpeg
from takefive.script import ROOT, WORK, digest, dump, shot_ids


def prepare(folder, manifest, story):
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
    photos = {"width": width, "height": height, "shots": {}}
    direction = {
        "camera_width": width, "camera_height": height, "steps": 4, "sparsity": .75,
        "bridge_alpha": .15, "shift_video": 6.0, "shift_audio": 3.0, "cast_crops": {},
        "engine": "batch", "shots": {}, "generate_audio": True,
    }
    looks = folder / "looks"
    looks.mkdir(exist_ok=True)
    guides = {}
    brief = story.strip()
    for name, shot in zip(names, shots, strict=True):
        guides[name] = folder / shot["guide"]
        opening, ending = f"blocking_{name}", f"blocking_end_{name}"
        for endpoint, ref in (("opening", opening), ("ending", ending)):
            shutil.copyfile(folder / shot[endpoint], looks / (ref + ".png"))
        style = (
            "Realize this exact Blender camera frame as a polished film still. Preserve the camera "
            "angle, composition, subject identities, positions, poses and screen direction. "
            "Use the brief for appearance, lighting and mood. Depict only the action visible in this frame."
        )
        if brief:
            style += "\nFilm brief:\n" + brief
        photos["shots"][name] = {
            "references": [opening], "prompt": style, "start_from_layout": True,
            "seed": int(digest("blender-guide-photo", shot, brief)[:8], 16),
        }
        if shot["frames"] > 1:
            photos["shots"]["end_" + name] = {
                "references": [ending, name], "start_from_layout": True,
                "prompt": style + "\nUse the first reference for the exact end framing and pose. "
                          "Keep the people, wardrobe, environment and style of the opening reference.",
                "seed": int(digest("blender-guide-end", shot, brief)[:8], 16),
            }
        direction["shots"][name] = {
            "cast": [], "model": "ref2va", "photo_frames": [0],
            "prompt": (
                "A continuous cinematic shot. Follow <Video 1> for the exact camera movement, "
                "world layout, blocking, action timing and poses. Use <Picture 1> for the finished "
                "appearance. Keep the same characters and scene throughout. No added cuts. "
                "Generate natural location sound and synchronized sound effects for the visible action."
                + ("\nFilm brief:\n" + brief if brief else "")
            ),
            "seed": int(digest("blender-guide-motion", shot, brief)[:8], 16),
        }
        if shot["frames"] > 1:
            direction["shots"][name]["end_frame"] = shot["frames"] - 1

    (folder / "input.txt").write_text(story, encoding="utf-8")
    dump(folder / "scene.json", {"title": "Blender-guided film", "shots": [{"id": name} for name in names]})
    dump(folder / "render.json", {"format": 1, "width": width, "height": height, "timing": timing, "shot_keys": {}})
    dump(folder / "opening-frames.json", photos)
    write_shot_list(folder, names, lengths)
    episode_guides(folder, direction, timing, guides, {name: checksum(path) for name, path in guides.items()})
    dump(folder / "motion.json", direction)
    return names, timing, direction


def render(folder, manifest, story):
    """Generate one set of takes and assemble them at the Blender shot lengths."""
    folder = Path(folder).resolve()
    runtime = ROOT / "runtime"
    names, timing, direction = prepare(folder, manifest, story)
    queue = WORK / "story-gpu"
    queue.mkdir(parents=True, exist_ok=True)
    activity = {}
    with exclusive(queue):
        opening_frames.render(folder, runtime)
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
        filters.append(f"[{i}:a]aresample=48000,atrim=end_sample={frames*2000},asetpts=N/SR/TB[a{i}]")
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
