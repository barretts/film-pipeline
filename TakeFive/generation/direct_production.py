"""Continue from an authored Blender guide to a finished local film."""
from pathlib import Path
import re

from takefive.casting import read_json
from takefive.finishing import checksum
from takefive.production import verify_film
from takefive.script import WORK, digest, dump


def completed(receipt, published, key):
    """Confirm that the saved film still matches its receipt, checksum and media."""
    if not (receipt.is_file() and published.is_file()):
        return False
    saved = read_json(receipt)
    if saved["key"] != key or saved["sha256"] != checksum(published):
        return False
    info = saved["media"]
    verify_film(published, info["frames"], info["width"], info["height"])
    return True


def finish_guide(blend, story, args):
    from export_direct_guide import export
    from make_film import exclusive

    source_hash = checksum(blend)
    plan, sources = None, {}
    if (args.through == "film" and re.search(r"(?im)^\s*(INT|EXT)\.\s+", story)
            and re.search(r"(?im)^\s*(Cast|Actor|Location|Prop)\s+[^:\n]+:", story)):
        from episodes import compile_script
        plan, sources = compile_script(story, args, None, authored=True)
    key = digest("direct-blender-film-v6-preview-grid", source_hash, story, args.preview, args.sample,
                 plan, args.seed, args.style)
    if getattr(args, "guided_quality", "standard") != "standard":
        key = digest(key, args.guided_quality)
    if args.flux3:
        from flux3 import SKILL, MOTION, REVIEW
        if not plan or not args.photo_library:
            raise ValueError("Last Gear needs the cast screenplay and --photo-library production.")
        from export_direct_guide import DRIVER
        key = digest(key, checksum(DRIVER), checksum(SKILL), checksum(args.flux3),
                     checksum(args.photo_library/"continuity.json"))
        if args.direct_sequence:
            key = digest(key, checksum(MOTION), checksum(REVIEW))
        if args.reviewed_prompts:
            key = digest(key, checksum(args.reviewed_prompts/"prompts.json"),
                         checksum(args.reviewed_prompts/"motion-prompts.json"))
    root = args.out.resolve() if args.out else WORK / "direct-guide"
    folder = root / ("film-" + key[:16])
    folder.mkdir(parents=True, exist_ok=True)
    print(f"Film folder {folder}", flush=True)
    published = folder / "film.mp4"
    receipt = folder / "direct-film.json"
    with exclusive(folder):
        (folder / "script.txt").write_bytes(story.encode("utf-8"))
        if args.through == "film" and not args.flux3 and completed(receipt, published, key):
            print(f"Last completed movie {published}", flush=True)
            return published

        if args.direction_only:
            from build_direct_guide import run_blender
            from takefive.script import binary
            run_blender(str(args.blender or binary("blender")),
                        [str(blend), "--python", str(DRIVER), "--", str(folder), "metadata", "all"],
                        folder/"measurements.log")
            manifest = read_json(folder/"camera-measurements.json")
            if args.sample:
                manifest["shots"] = [s for s in manifest["shots"] if s["id"]==args.sample]
        else:
            manifest = export(blend, folder, blender=args.blender, preview=args.preview, shot=args.sample)
        if checksum(blend) != source_hash:
            raise ValueError("The Blender guide changed during export. Reopen the saved version.")
        if args.through == "frames":
            artifact = folder / "guide-export.json"
            print(f"Blender shot inputs {artifact}", flush=True)
            return artifact

        from direct_guide_video import render
        if args.flux3:
            from flux3 import direct
            args.endpoints, args.motion_text = direct(folder, manifest, story, args, plan)
            if args.direction_only:
                print("Direction saved in", folder, flush=True)
                return folder
            key = digest(key, args.endpoints, args.motion_text)
            if completed(receipt, published, key):
                if not (folder/"film-and-guide.mp4").is_file():
                    from flux3 import compare
                    compare(folder, manifest)
                print(f"Last completed movie {published}", flush=True)
                return published
        # Keep the full EEVEE stills for FLUX. Conform only the H3 preview to its smaller grid.
        if args.preview and max(manifest["width"], manifest["height"]) == 1280:
            manifest = dict(manifest, **{dim: max(32, round(manifest[dim] / 64) * 32)
                                         for dim in ("width", "height")})
        movie = Path(render(folder, manifest, story, plan, sources, args))
        frames = sum(shot["frames"] for shot in manifest["shots"])
        media = verify_film(movie, frames, manifest["width"], manifest["height"])
        if args.flux3:
            from flux3 import compare
            compare(folder, manifest)
        dump(receipt, {"key": key, "source": str(blend), "source_sha256": source_hash,
                       "sha256": checksum(movie), "media": media, "guide_manifest": "guide-export.json"})
        print(f"Last completed movie {movie}", flush=True)
        return movie
