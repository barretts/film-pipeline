"""Check a TakeFive rehearsal's camera requests and actor continuity at the cuts."""
import argparse
from math import dist
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[4] / "TakeFive"))
from takefive.casting import read_json, verified
from steering.rooms import framing_error


def check(project):
    blocking = project / "blocking"
    stage = read_json(project / "blocking.json")
    timeline = read_json(blocking / "timeline.json")
    guides = read_json(blocking / "guides.json")["shots"]
    motion = read_json(project / "motion.json")["shots"]
    receipt = project / "take-selection.json"
    takes = read_json(receipt) if receipt.is_file() else {}
    cues = {s["id"]: s for s in read_json(project / "director.json")["shots"]}
    timing = read_json(project / "render.json")["timing"]
    print(project.resolve())
    previous_scene, last = None, {}
    issues, matched = [], 0
    for shot, start, length in zip(stage["shots"], timing["starts"], timing["lengths"], strict=True):
        key = shot["id"]
        beat, cam = shot.get("beat_id", key), shot["camera"]
        line, source = timeline[key], guides[key]
        scene = (cues[key].get("scene"), shot["set"])
        if previous_scene != scene:
            last.clear()
            previous_scene = scene
        if (line["start"], line["end"], line["set"]) != (start, start + length - 1, shot["set"]):
            raise ValueError(f"{key} timeline differs from the edit or set")
        if (source["first_edit_frame"], source["edit_frames"]) != (start, length):
            raise ValueError(f"{key} motion guide differs from the edit")
        path = (blocking / source["picture"]).resolve()
        if not path.is_relative_to(blocking.resolve()):
            raise ValueError(f"Invalid picture path on {key}")
        verified(path, source["picture_sha256"])
        guide = motion[key].get("guide") or {}
        if guide.get("source") == source["picture_sha256"]:
            route = "Blender"
            matched += 1
        else:
            route = "different source" if guide else "no motion guide"
            issues.append(f"{beat} / {route}. Check overrides, saved equivalents and take selection.")
        print(f"{key} {beat} / {shot['set']} / {cam.get('coverage', cam['view'])} "
              f"{cam['move']} on {cam['focus']} / {route}")
        if cam.get("fallback"):
            issues.append(f"{beat} / camera fallback / {cam['fallback']}")
        if key in takes.get("selected", {}):
            chosen = takes["attempts"][key][takes["selected"][key]]
            measured = chosen.get("inspection", {}).get("camera", {})
            print(f"  selected {chosen.get('model')} / measured scale "
                  f"{measured.get('min', '?')}..{measured.get('max', '?')}")
            if chosen.get("locked_camera") and measured.get("inspect"):
                issues.append(f"{beat} / selected take / {measured['inspect']}. Inspect actual footage.")
            if guide and chosen.get("model") == "fl2va":
                issues.append(f"{beat} / photo-led take selected despite the guide request")
        samples = line.get("projection", [])
        if len(samples) != 3:
            issues.append(f"{beat} / missing start, middle or end projection")
            continue
        if error := framing_error(shot, samples):
            issues.append(f"{beat} / {error}")
        for index in (0,-1):
            walls = samples[index].get("walls", {})
            if walls and (index == 0 or walls != samples[0].get("walls")):
                label = "start" if index == 0 else "end"
                print(f"  {label} camera bounds", ", ".join(
                    f"{wall} x={b[0]:.2f}..{b[1]:.2f}" for wall,b in walls.items()))
        if cam.get("coverage") == "shoulder":
            # A deliberate look away during a line is fine. Report a sustained mismatch for review.
            toward = []
            for sample in samples:
                body = sample["people"][cam["focus"]]
                near = sample["people"][cam["partner"]]
                dx = body["look"][0] - body["face"][0]
                toward.append(dx * (near["face"][0] - body["face"][0]) > 0)
            if not any(toward):
                issues.append(f"{beat} / projected look never points toward {cam['partner']}. Check intent.")
        for role in shot["actors"]:
            poses = [s["people"][role] for s in samples]
            a, b = poses[0]["mark"], poses[-1]["mark"]
            # Compare the cut, never the distance moved within a shot.
            if role in last:
                prev, point = last[role]
                jump = dist(a, point)
                if jump > 0.02:
                    issues.append(f"{prev} -> {beat} / {role} changed mark by {jump:.2f} m. "
                                  "Check the cut and any offscreen action.")
            last[role] = (beat, b)
            dx = poses[1]["look"][0] - poses[1]["face"][0]
            print(f"  {role} {a} -> {b} / projected look dx {dx:+.3f}")
    print(f"{matched}/{len(stage['shots'])} requests match the saved Blender guide sources.")
    for issue in issues:
        print("REVIEW", issue)
    print("Inspect the images for eyelines, visible shoulders, background landmarks and actual movement.")
    return 1 if issues else 0


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("revision", type=Path, help="Editable files directory from a completed guides run")
    args = cli.parse_args()
    try:
        sys.exit(check(args.revision))
    except (KeyError, OSError, ValueError, TypeError) as exc:
        cli.error(f"Cannot check this rehearsal: {exc}")
