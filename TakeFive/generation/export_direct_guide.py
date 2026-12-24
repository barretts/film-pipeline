"""Export camera cuts, motion clips and reference frames from an existing .blend."""
import json
import os
from pathlib import Path
import shutil

from build_direct_guide import run_blender
from takefive.finishing import checksum
from takefive.production import ffmpeg, probe, staging
from takefive.script import ROOT, binary, dump

DRIVER = ROOT / "steering" / "export_direct_guide_scene.py"


def frames_on_clock(images, count):
    if count == 1:
        return images[:1]
    return [images[round(index * (len(images) - 1) / (count - 1))] for index in range(count)]


def export(blend, folder, *, blender=None, preview=True, shot=None):
    """Prepare H3 inputs while leaving the source scene untouched."""
    blend = Path(blend).resolve(strict=True)
    if blend.suffix.lower() != ".blend" or not blend.is_file():
        raise ValueError("Supply an existing .blend with a camera and animated timeline.")
    folder = Path(folder).resolve()
    folder.mkdir(parents=True, exist_ok=True)
    fingerprint = {
        "guide_shader": "eevee-1280-v1",
        "source_blend_sha256": checksum(blend),
        "preview": preview,
        "selected_shot": shot,
    }
    destination = folder / "guide-export.json"
    if destination.is_file():
        saved = json.loads(destination.read_text(encoding="utf-8"))
        intact = all(checksum(folder / name) == digest for name, digest in saved.get("assets", {}).items()
                     if (folder / name).is_file())
        expected = {item[key] for item in saved["shots"] for key in ("guide", "opening", "ending")}
        if (all(saved.get(key) == value for key, value in fingerprint.items()) and intact
                and set(saved.get("assets", {})) == expected and all((folder / name).is_file() for name in expected)):
            return saved
        raise ValueError(f"Use a new export folder for a changed Blender guide. Existing export: {destination}")

    executable = str(blender) if blender else binary("blender")
    with staging(folder) as scratch:
        run_blender(executable, [str(blend), "--python", str(DRIVER), "--", str(scratch),
                                "preview" if preview else "production", shot or ""], folder / "guide-render.log")
        manifest = json.loads((scratch / "timeline.json").read_text(encoding="utf-8"))
        manifest.update(fingerprint, source_blend=str(blend), assets={})
        width, height = manifest["width"], manifest["height"]
        fps = manifest["fps"]
        canvas = f"pad={width}:{height}:(ow-iw)/2:(oh-ih)/2,setsar=1"
        for item in manifest["shots"]:
            name = item["id"]
            images = [scratch / image for image in item.pop("source_images")]
            sequence = scratch / name
            sequence.mkdir()
            for index, path in enumerate(frames_on_clock(images, item["frames"])):
                frame = sequence / f"{index:06d}.png"
                try:
                    os.link(path, frame)
                except OSError:
                    shutil.copyfile(path, frame)
            item.update(guide=f"{name}-guide.mp4", opening=f"{name}-start.png", ending=f"{name}-end.png")
            guide = scratch / item["guide"]
            ffmpeg("-framerate", fps, "-start_number", 0, "-i", sequence / "%06d.png",
                   "-frames:v", item["frames"], "-an", "-vf", canvas,
                   "-c:v", "libx264", "-threads", 4, "-crf", 14, "-pix_fmt", "yuv420p",
                   "-video_track_timescale", 24000, guide)
            stream = probe(guide)["streams"][0]
            if (int(stream.get("nb_frames", 0)), stream["width"], stream["height"], stream["avg_frame_rate"]) != (
                    item["frames"], width, height, f"{fps}/1"):
                raise ValueError(f"{name} guide does not match the Blender cut.")
            for key, index in (("opening", 0), ("ending", item["frames"] - 1)):
                ffmpeg("-i", sequence / f"{index:06d}.png", "-vf", canvas, "-frames:v", 1,
                       "-threads", 1, scratch / item[key])
            for key in ("guide", "opening", "ending"):
                media = item[key]
                manifest["assets"][media] = checksum(scratch / media)
        if checksum(blend) != fingerprint["source_blend_sha256"]:
            raise ValueError("The Blender scene changed during export. Save it before starting a new export.")
        for media in manifest["assets"]:
            os.replace(scratch / media, folder / media)
        dump(scratch / destination.name, manifest)
        os.replace(scratch / destination.name, destination)
    return manifest
