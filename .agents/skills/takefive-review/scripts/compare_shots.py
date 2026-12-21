"""Make a visual inspection sheet from a finished TakeFive edit and its own rehearsal."""
import argparse
import io
from pathlib import Path
import subprocess
import sys

from PIL import Image, ImageDraw, ImageOps

sys.path.insert(0, str(Path(__file__).resolve().parents[4] / "TakeFive"))
from takefive import extension
from takefive.casting import read_json, verified
from takefive.review import check_timestamps, episode_folder, watch_source
from takefive.script import FPS, binary

W, H = 180, 320


def frames(path, indices):
    # Decode in presentation order. A seek to an approximate timestamp can cross a cut.
    expr = "+".join(f"eq(n\\,{i})" for i in sorted(indices))
    vf = (f"select='{expr}',scale={W}:{H}:force_original_aspect_ratio=decrease,"
          f"pad={W}:{H}:(ow-iw)/2:(oh-ih)/2")
    raw = subprocess.check_output([
        binary("ffmpeg"), "-v", "error", "-i", path, "-vf", vf, "-vsync", "0",
        "-an", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"
    ])
    size = W * H * 3
    if len(raw) != size * len(indices):
        raise ValueError(f"Could not recover all selected frames from {path}")
    return {n: Image.frombytes("RGB", (W, H), raw[i*size:(i+1)*size])
            for i, n in enumerate(sorted(indices))}


def resolve(args):
    if args.stills:
        project = args.movie.resolve()
        if not (project / "opening-takes.json").is_file():
            raise ValueError("Use the revision directory after --through frames")
        return project, None, read_json(project / "scene.json"), read_json(project / "render.json")
    movie = watch_source(args.movie.resolve())
    project = episode_folder(movie)
    if movie.is_dir():
        movie = project / "film.mp4"
    run = read_json(project / "run.json")
    _, _, scene, spec = extension.prefix(project, run["media"]["width"], run["media"]["height"])
    if movie.name == "episode.mp4":
        delivery = read_json(movie.parent / "delivery.json")
        if delivery["film"] != run["sha256"]:
            raise ValueError("Delivery and master differ")
        verified(movie, delivery["files"]["episode.mp4"])
    else:
        verified(movie, run["sha256"])
    return project, movie, scene, spec


def compare(args):
    project, movie, scene, spec = resolve(args)
    guide = project / "blocking" / "preview.mp4"
    selection = project / "take-selection.json"
    takes = read_json(selection) if movie and selection.is_file() else {}
    timeline = read_json(project / "blocking" / "timeline.json")
    motion = read_json(project / "motion.json")["shots"]
    openings = extension.opening_records(project)
    timing = spec["timing"]
    if timing["fps"] != FPS or set(timeline) != {s["id"] for s in scene["shots"]}:
        raise ValueError("Need the full matching Blender timeline. Check extensions separately.")
    cuts = {}
    for shot, start, length in zip(scene["shots"], timing["starts"], timing["lengths"], strict=True):
        key = shot["id"]
        end = start + length - 1
        if (timeline[key]["start"], timeline[key]["end"]) != (start, end):
            raise ValueError(f"{key} guide and movie have different cuts")
        row = (key, shot.get("beat_id", key), [start, (start + end) // 2, end])
        for selector in set(row[:2]):
            if selector in cuts:
                raise ValueError(f"Ambiguous shot selector {selector}")
            cuts[selector] = row
    rows = [cuts[beat] for beat in args.beat]
    selected = {i for _, _, indices in rows for i in indices}
    check_timestamps(guide, timing["frames"])
    before = frames(guide, selected)
    if movie:
        check_timestamps(movie, timing["frames"])
        after = frames(movie, selected)
    sheet = Image.new("RGB", ((8 if movie else 5) * W + 16, 24 + (H + 30) * len(rows)), "#111820")
    draw = ImageDraw.Draw(sheet)
    for x, label in [(6, "BLENDER   /   start, middle, end"),
                     (W*3+12, "OPENING PHOTO"), (W*4+12, "END PHOTO"),
                     (W*5+22, "FINISHED CUT   /   start, middle, end")]:
        draw.text((x, 5), label, fill="#9bf2d4")
    for i, (key, beat, marks) in enumerate(rows):
        y = 54 + (H + 30) * i
        route = "motion guide requested" if motion[key].get("guide") else "no motion guide requested"
        if key in takes.get("selected", {}):
            chosen = takes["attempts"][key][takes["selected"][key]]
            route += " / " + chosen.get("model", "unknown model")
        label = f"{key}  /  {beat}     frames {marks}     {route}     revision {project.name}"
        print(label)
        draw.text((6, y-20), label, fill="white")
        for j, frame in enumerate(marks):
            sheet.paste(before[frame], (j*W, y))
            if movie:
                sheet.paste(after[frame], ((5+j)*W+16, y))
        last_anchor = (motion[key].get("photo_frames") or [0])[-1]
        anchored = last_anchor >= marks[-1] - marks[0] + motion[key].get("head", 0)
        for j, name in enumerate((key, key if anchored else "end_" + key)):
            x = (3+j)*W+8
            sha = openings.get(name, {}).get("sha256")
            if sha:
                photo = verified(project / "looks" / f"{name}.png", sha)
                with Image.open(photo) as image:
                    sheet.paste(ImageOps.pad(image.convert("RGB"), (W, H)), (x, y))
                if j and anchored:
                    draw.text((x+8, y+H-20), "Opening reused", fill="white", stroke_width=2, stroke_fill="black")
            else:
                draw.text((x+8, y+H//2), "No separate end photo" if j else "No verified photo", fill="white")
    args.out.parent.mkdir(parents=True, exist_ok=True)
    output = io.BytesIO()
    sheet.save(output, format="PNG")
    with args.out.open("xb") as f:
        f.write(output.getvalue())
    print(args.out.resolve())


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("movie", type=Path, help="Watch movie, project directory, film.mp4 or episode.mp4")
    cli.add_argument("beat", nargs="+", help="Beat names or shot IDs, in desired sheet order")
    cli.add_argument("--stills", action="store_true", help="Compare a revision's photos before rendering video")
    cli.add_argument("--out", required=True, type=Path, help="New PNG path")
    options = cli.parse_args()
    if options.out.suffix.lower() != ".png":
        cli.error("Use a new .png output path")
    try:
        compare(options)
    except (ValueError, OSError, KeyError, subprocess.CalledProcessError) as exc:
        cli.error(f"Cannot compare {options.movie} at {options.beat}: {exc}")
