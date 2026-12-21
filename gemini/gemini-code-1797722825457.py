from pathlib import Path

BUILD = Path("/tmp/wave1_build")

# 12. TakeFive/steering/episode.py (propagate beat_id onto stage['shots'] & allow beat_id in apply_cuts)
(BUILD / "TakeFive/steering/episode.py").write_text('''"""Block an episode from its directed shots and measured performances, without a second edit clock."""
import re
from pathlib import Path
import shutil
import time

from steering.blocking import PALETTE, directed_poses, validate
from takefive.screenplay import names_in
from takefive.casting import read_json
from takefive.finishing import checksum
from takefive.script import ROOT, WORK, digest, dump


COLORS = {**PALETTE, "copper": "A74E2B", "emerald": "107555", "green": "187453", "ivory": "F3EAD9",
          "mustard": "D19D2D", "yellow": "E7BC47", "cobalt": "235DB5", "silver": "B6B7B4", "scarlet": "B92432"}


def color(words, fallback):
    match = re.search(r"\\b(" + "|".join(COLORS) + r")\\b", words, re.I)
    return COLORS[match[0].lower()] if match else fallback


def camera_move(words, walking):
    if re.search(r"\\b(?:static|fixed|locked|tripod|no camera movement|camera (?:stays )?still)\\b", words, re.I):
        return "still"
    if walking:
        return "track"
    if re.search(r"\\b(?:push[ -]in|zoom in|dolly in|slow moving shot|camera pushes in)\\b", words, re.I):
        return "push"
    if re.search(r"\\b(?:pull[ -]out|pull back|dolly back)\\b", words, re.I):
        return "pull"
    side = re.search(r"\\b(?:dolly|truck|pan|movement) (?:to (?:the )?)?(left|right)\\b", words, re.I)
    return side[1].lower() if side else "still"


def stage_plan(plan, timing, events, *, clay_mouth_flap=False):
    state = plan["state"]
    cast, sets, shots = {}, {}, []
    staged = set()
    for shot, start, length in zip(plan["shots"], timing["starts"], timing["lengths"], strict=True):
        key, place, visible = shot["id"], shot["place"], shot["visible"]
        coverage = shot.get("coverage")
        partner = shot.get("partner")
        if coverage == "shoulder" and partner and partner not in visible:
            visible = [*visible, partner]
        setting = state["places"][place]["appearance"]
        outside = re.search(r"\\b(street|outdoors|outside|sidewalk|exterior)\\b", place, re.I)
        sets[place] = dict(kind="street" if outside else "interior", description=setting,
                           door_side="left", door_color="brown", door_hex="70492E", door_id=place)
        lines = [{"id": line["id"], "speaker": line["speaker"], "mode": line["mode"], "text": line["text"],
                  "frame": line["at_sample"] // 2000 - start, "samples": line["samples"],
                  "start_sample": line["at_sample"] - start * 2000} for line in events if line["shot"] == key]
        words = shot.get("stage_direction") or shot["action"]
        placement = ("lock" if re.search(r"\\b(?:lock|keyhole)\\b", words, re.I) else
                     "palm" if re.search(r"\\bpalm\\b(?![ -]down)", words, re.I) else
                     "hanging" if re.search(r"\\b(?:hangs?|swings?|sways?)\\b", words, re.I) else "table")
        reception = bool(re.search(r"\\b(?:front|reception) desk\\b", setting, re.I))
        slide = bool(reception and shot["props"] and placement == "table" and shot["camera"] == "insert"
                     and re.search(r"\\bslides?\\b.*\\bacross\\b", words, re.I))
        actors = {}
        moving = None
        for i, name in enumerate(visible):
            person = state["people"][name]
            appearance = person["appearance"]
            clothing = shot["wardrobe"].get(name) or person.get("wardrobe") or appearance
            dark = re.search(r"\\b(?:deep brown|dark brown|dark|brown) skin\\b", appearance, re.I)
            hair = re.search(r"(\\w+)(?:[- ]\\w+)? (hair|bob|curls|braids)\\b", appearance, re.I)
            cast.setdefault(name, dict(description=appearance, coat=color(clothing, "485776"),
                skin="855444" if dark else "DCA589", hair=color(hair[0] if hair else "", "432A21"), cap=None,
                shaved=bool(re.search(r"\\b(?:shaved head|bald)\\b", appearance, re.I)), bob="bob" in appearance.lower(),
                bare_hands="gloves" not in clothing.lower(),
                pants="354052", boots="27222A", glasses="glasses" in appearance.lower(), bun="bun" in appearance.lower()))
            clause = words
            if len(visible) > 1:
                tokens = re.split(r"(?<!\\w)(" + "|".join(map(re.escape, visible)) + r")(?!\\w)", words, flags=re.I)
                clause = " ".join(v for n, v in zip(tokens[1::2], tokens[2::2]) if n.casefold() == name.casefold())
            speech = [line for line in lines if line["mode"] == "onscreen" and line["speaker"] == name]
            action = "talk" if speech else "listen"
            source = ("center" if len(visible) == 1 else "visitor" if i == 0 else "staff")
            if (place, name) in staged:
                source = "carry"
            dest = source
            behind = reception and "behind the desk" in clause.lower() and "step" in clause.lower()
            if behind:
                action, source, dest = "walk", "staff_back", "staff"
                moving = moving or name
            elif re.search(r"\\b(?:exits|walks out|leaves the room)\\b", clause, re.I):
                action, source, dest, moving = "exit", "center", "outside", name
            elif re.search(r"\\b(?:walks?|walking|crosses|crossing|strides?|approaches|moves across)\\b", clause, re.I):
                reverse = re.search(r"(?:toward|to|screen|moves?) (?:the )?left\\b", clause, re.I)
                source, dest = ("right", "center") if reverse else ("door", "work")
                action, moving = "walk", name
            elif re.search(r"\\b(?:enters|comes in|steps inside)\\b", clause, re.I):
                action, source, dest, moving = "enter", "outside", "center", name
            elif re.search(r"\\b(?:sits|seated|sitting)\\b", clause, re.I):
                action, source, dest = action + "_seated", "staff", "staff"
            approaching = reception and not behind and action == "walk" and "front desk" in clause.lower()
            typing = reception and shot.get("cue") == "typing"
            if approaching:
                source, dest = "far", "work"
            elif typing:
                source = dest = "staff"
            if action == "exit":
                staged.discard((place, name))
            else:
                staged.add((place, name))
            poses = directed_poses(clause, length)
            for pose in poses:
                if pose["pose"] == "lean" and shot["camera"] == "close":
                    pose["weight"] = .35
            if re.search(r"\\b(?:turns|glances|looks) (?:toward|to|at|away|left|right)", clause, re.I):
                poses.append({"frame": length // 2, "pose": "look", "weight": .6, "hold_frames": length // 4})
            if name in shot["props"].values() and not any(p["pose"] == "raise_hand" for p in poses):
                at = min(12, length // 4) if re.search(r"\\b(?:lifts?|raises?)\\b", clause, re.I) else 0
                poses.append({"frame": at, "pose": "raise_hand", "weight": .78, "hold_frames": length - 1 - at})
            for line in speech:
                at = min(length - 1, line["frame"] + min(8, line["samples"] // 4000))
                poses.append({"frame": at, "pose": "talk", "weight": .48})
            actors[name] = {"action": action, "from": source, "to": dest, "face": "front",
                            "start_frame": 0, "end_frame": max(1, round((length - 1) * .78)) if name == moving else length - 1,
                            "moving_at_start": False, "moving_at_end": False, "turn_at_end": name == moving,
                            "poses": poses}
            if approaching:
                actors[name]["face"] = "work"
            elif behind:
                end = min(length - 1, round(.72 * length) if len(visible) > 1 else 12)
                actors[name].update(start_frame=max(0, end - 12), end_frame=end)
            elif typing:
                actors[name]["typing"] = True
            elif reception and source == "carry":
                actors[name]["face"] = "carry"
            if re.search(r"\\b(?:smiles|smiling)\\b", clause, re.I):
                actors[name]["smile"] = 0 if "still smiling" in clause.lower() else length // 2
            if coverage and partner:
                other = partner if name != partner else visible[0]
                if source != "carry" and not reception:
                    mark = "staff" if list(state["people"]).index(name) % 2 == 0 else "work"
                    actors[name].update({"from": mark, "to": mark})
                actors[name]["face"] = other
            if visible and name == visible[0] and shot.get("performance"):
                perf = shot["performance"]
                onset = speech[0]["frame"] if speech else length // 2
                after = onset + speech[0]["samples"] // 2000 if speech else length - 1
                at = min(length - 1, {"before": max(0, onset - 5), "speech": onset, "after": after}[perf["cue"]])
                response = perf["response"]
                pose = {"release": "collar", "down": "nod", "listen": "look", "lean": "lean"}[response]
                if pose == "collar":
                    poses[:] = [p for p in poses if p["pose"] not in ("raise_hand", "talk")]
                    poses.append({"pose": pose, "frame": 0, "weight": 1., "hold_frames": at})
                else:
                    poses.append({"pose": pose, "frame": at, "weight": .8 if pose == "nod" else .31})
            if name in shot["props"].values():
                actors[name]["prop_hand"] = "L" if list(state["people"]).index(name) % 2 else "R"
        view = shot["camera"]
        move = camera_move(shot.get("lens") or words, moving)
        focus = moving or (visible[0] if visible else "work" if view == "insert" else "room")
        if not visible and shot["props"] and placement == "lock":
            focus = "door"
        camera = {"view": view, "focus": focus, "move": move}
        if shot.get("direction"):
            camera["lens"] = int(shot["direction"]["lens"])
        if len(visible) == 1:
            angle = .18 if "prop_hand" in actors[focus] else .35
            camera["side"] = -angle if list(state["people"]).index(focus) % 2 == 0 else angle
            if reception and actors[focus]["face"] == "carry":
                camera["side"] = -angle
        if coverage:
            camera["coverage"] = coverage
            camera["partner"] = partner
            camera["axis"] = 1
        row = {
            "id": key,
            "script": words,
            "set": place,
            "frames": length,
            "camera": camera,
            "source_frames": length,
            "source_actors": digest(actors),
            "actors": actors,
            "dialogue": lines,
            "props": shot["props"],
            "placement": placement,
            "slide": slide,
            "hands": names_in(words, state["people"])[:2] if slide else [],
            "use_guide": bool(shot.get("performance") or moving or move != "still" or slide or any(a.get("typing") for a in actors.values())),
        }
        if shot.get("beat_id"):
            row["beat_id"] = shot["beat_id"]
        shots.append(row)
    result = {"version": 1, "title": plan["title"], "fps": 24, "width": 216, "height": 384,
              "cast": cast, "sets": sets, "shots": shots,
              "props": {n: {**spec, "shade": color(spec["appearance"], "D3AC58")} for n, spec in state["props"].items()}}
    if clay_mouth_flap:
        result["clay_mouth_flap"] = True
    validate(result)
    return result


def version():
    sources = [Path(__file__).with_name(n) for n in ("episode.py", "blocking.py", "film.py", "blender_film.py",
                                                     "blender_stage.py", "sets.py", "guide_bundle.py")]
    return digest([checksum(p) for p in [*sources, ROOT / "takefive" / "stage.py"]])


def apply_cuts(plan, edited):
    """Recompute the audio edit from the changed cut lengths before baking animation."""
    plan_ids = [s["id"] for s in plan["shots"]]
    edit_ids = [s["id"] for s in edited["shots"]]
    plan_beats = [s.get("beat_id") for s in plan["shots"]]
    edit_beats = [s.get("beat_id") for s in edited["shots"]]
    if edit_ids != plan_ids and (not all(plan_beats) or edit_beats != plan_beats):
        raise ValueError("Blocking must match the script's shot IDs or beat IDs in order")
    for source, shot in zip(plan["shots"], edited["shots"], strict=True):
        shot["id"] = source["id"]
        if source.get("beat_id"):
            shot["beat_id"] = source["beat_id"]
        expected = set(source["visible"])
        if source.get("coverage") == "shoulder" and not shot["camera"].get("fallback"):
            expected.add(source["partner"])
        if source["place"] != shot["set"] or expected != set(shot["actors"]):
            raise ValueError(f"{source['id']}: change cast and location in the script")
        if type(shot["frames"]) is not int or not 18 <= shot["frames"] <= 360:
            raise ValueError(f"{source['id']}: use 18 to 360 frames for the cut")
        if shot["frames"] != shot.get("source_frames"):
            source["seconds"] = shot["frames"] / 24


def revise(auto, edited):
    if edited is None:
        return auto
    for original, shot in zip(auto["shots"], edited["shots"], strict=True):
        if shot["frames"] != original["frames"]:
            raise ValueError(f"{shot['id']} needs at least {original['frames']} frames for its recording")
        shot["dialogue"] = original["dialogue"]
        shot["props"] = original["props"]
        if original.get("beat_id"):
            shot["beat_id"] = original["beat_id"]
        if digest(shot["actors"]) == shot.get("source_actors"):
            shot["actors"] = original["actors"]
            shot["source_actors"] = original["source_actors"]
        else:
            for actor in shot["actors"].values():
                actor["end_frame"] = min(actor["end_frame"], shot["frames"] - 1)
        if any(shot.get(field) != original.get(field) for field in ("camera", "actors", "placement")):
            shot["use_guide"] = True
        if shot["placement"] not in ("table", "palm", "lock", "hanging") or type(shot["use_guide"]) is not bool:
            raise ValueError(f"{shot['id']}: invalid prop placement or use_guide")
        if any(a.get("prop_hand", "R") not in ("L", "R") for a in shot["actors"].values()):
            raise ValueError(f"{shot['id']}: choose L or R for prop_hand")
    validate(edited)
    return edited


def framing_error(shot, samples):
    camera = shot["camera"]
    for sample in samples:
        for point in sample["objects"].values():
            if not (.02 < point[0] < .98 and .02 < point[1] < .98 and point[2] > 0):
                return "prop outside the frame"
        if not camera.get("coverage"):
            continue
        people = sample["people"]
        for name, body in people.items():
            if camera["coverage"] == "shoulder" and name == camera["partner"]:
                continue
            x, y, z = body["face"]
            if not (.08 < x < .92 and .12 < y < .94 and z > 0 and body["top"][1] < 1):
                return f"{name} outside portrait safe area"
            if camera["coverage"] == "shoulder":
                near = people[camera["partner"]]
                if (abs(near["face"][0] - x) < .20 or
                        any(abs(a - x) < .10 and b > y - .09 for a, b, _ in near["shoulders"])):
                    return "listener obscures speaker"
    return None


def verify_framing(stage, timeline, allow_fallback):
    changed = []
    for shot in stage["shots"]:
        cam = shot["camera"]
        if not cam.get("coverage") and not shot.get("slide"):
            continue
        samples = timeline[shot["id"]].get("projection", [])
        if len(samples) != 3:
            raise ValueError(f"{shot['id']} missing projection checks")
        error = framing_error(shot, samples)
        if not error:
            continue
        if not allow_fallback or cam.get("coverage") != "shoulder":
            raise ValueError(f"{shot['id']} {error}. Restage this shot before generation.")
        del shot["actors"][cam["partner"]]
        cam["coverage"] = "angled"
        cam["fallback"] = error
        shot["source_actors"] = digest(shot["actors"])
        changed.append(shot["id"])
    return changed


def render(project, stage, blend=None):
    from steering.film import build
    cache = WORK / "episode-blocking"
    started = time.monotonic()
    base, report = build(stage, cache, soundtrack=project / "mix.wav")
    take = base
    if blend:
        take, report = build(stage, cache, blend, soundtrack=project / "mix.wav")
    timeline = read_json(take / "timeline.json")
    changed_angles = verify_framing(stage, timeline, blend is None)
    if changed_angles:
        print("Trying angled singles for", ", ".join(changed_angles), flush=True)
        base, report = build(stage, cache, soundtrack=project / "mix.wav")
        take = base
        verify_framing(stage, read_json(take / "timeline.json"), False)
        dump(project / "blocking.json", stage)
    shots = read_json(take / "guides.json")["shots"]
    before = read_json(base / "guides.json")["shots"]
    output = project / "blocking"
    (output / "guides").mkdir(exist_ok=True, parents=True)
    for rel in report["media"]:
        if rel in ("draft.mp4", "depth.mp4"):
            continue
        destination = output / rel
        destination.parent.mkdir(exist_ok=True, parents=True)
        if not destination.exists():
            shutil.copyfile(take / rel, destination)
        elif checksum(destination) != checksum(take / rel):
            raise ValueError(f"Edited preview asset {destination}. Pass the edited stage with --blend or save your copy separately.")
    used = {}
    for shot in stage["shots"]:
        name = shot["id"]
        changed = before[name]["picture_sha256"] != shots[name]["picture_sha256"]
        if changed or shot["use_guide"]:
            used[name] = output / shots[name]["picture"]
    dump(output / "review.json", {"take": take.name, "seconds": round(time.monotonic() - started, 2),
         "frames": report["settings"]["frames"], "warnings": report["warnings"], "steering": list(used)})
    for warning in report["warnings"]:
        print(warning, flush=True)
    print("Blender preview", output / "preview.mp4", flush=True)
    print("Editable stage", output / "stage.blend", flush=True)
    return used
''', encoding="utf-8")

# 13. TakeFive/steering/blender_film.py (suppress RMS clay mouth flap on H3 guides unless clay_mouth_flap=True)
(BUILD / "TakeFive/steering/blender_film.py").write_text('''"""Build, keyframe, and CPU-render a whole continuity edit in one Blender scene."""
import json
import math
from pathlib import Path
import sys

import bpy
from mathutils import Vector
from bpy_extras.object_utils import world_to_camera_view

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent)]
from takefive import stage
from blender_stage import apply_pose, build_rig, outputs
from sets import build as build_set, build_prop, insert_mark, insert_support


def unit(v):
    return v.normalized() if v.length > 1.e-7 else Vector((0, -1, 0))


def setup_actors(shot, room, previous, distance):
    marks, result = room["marks"], {}
    for index, (name, b) in enumerate(shot["actors"].items()):
        last = previous.get((shot["set"], name))
        action = b["action"]
        seated = action in ("sit", "talk_seated", "listen_seated") or (
            last and last["seated"] and action in ("talk", "listen", "lean"))
        fallback = "staff" if seated else ("visitor" if index == 0 else "center")
        def locate(key, default):
            if key == "carry":
                return last["position"].copy() if last else marks[default].copy()
            return marks[key].copy()
        start = locate(b["from"], fallback)
        path = [start]
        if action == "enter":
            end = marks[b["to"]] if b["to"] not in ("carry", "door", "outside") else marks["visitor"]
            path = [marks["outside"], marks["door"], end]
        elif action == "exit":
            if not last and b["from"] in ("door", "outside", "carry"):
                start = marks["visitor"]
            elif last and b["from"] == "carry":
                start = last["position"]
            path = [start, marks["door"], marks["outside"]]
        elif action in ("walk", "walk_away"):
            if action == "walk_away" and b["from"] in ("carry", "outside", "far"):
                start = marks["door"]
            end = marks[b["to"]] if b["to"] != "carry" else marks["far" if action == "walk_away" else "door"]
            path = [start, end]
        elif seated and b["from"] == "carry" and not last:
            path = [marks["staff"]]
        elif action == "open":
            path = [last["position"], marks["door"]] if last else [marks["door"]]
        lens = [(b - a).length for a, b in zip(path, path[1:])]
        result[name] = {"b": b, "path": path, "lengths": lens, "total": sum(lens), "phase": distance.get(name, 0.),
                        "seated": bool(seated), "heading": last["heading"] if last else -math.pi / 2}
    claimed = []
    for a in result.values():
        if a["total"] == 0:
            while any((a["path"][0] - p).length < .44 for p in claimed):
                a["path"][0] = a["path"][0] + Vector((.50, 0, 0))
            claimed.append(a["path"][0])
    for name, a in result.items():
        face = a["b"]["face"]
        if face in result and face != name:
            target = result[face]["path"][-1]
        elif (shot["set"], face) in previous and face != name:
            target = previous[(shot["set"], face)]["position"]
        elif face == "work" and a["b"]["action"] == "lean" and "microphone" in room["props"]:
            target = room["props"]["microphone"]
        elif face in ("door", "work"):
            target = marks[face] + Vector((0, .7, 0))
        else:
            angle = {"left": math.pi, "right": 0., "front": -math.pi / 2}.get(face, a["heading"])
            target = a["path"][-1] + Vector((math.cos(angle), math.sin(angle), 0))
        v = target - a["path"][-1]
        if v.length > .01:
            a["heading"] = math.atan2(v.y, v.x)
    return result


def sample(a, frame):
    b, path = a["b"], a["path"]
    p = min(1., max(0., (frame - b["start_frame"]) / max(1, b["end_frame"] - b["start_frame"])))
    if not a["total"]:
        return path[0], a["heading"], a["phase"], 0., p
    dist, passed = a["total"] * p, 0.
    for i, n in enumerate(a["lengths"]):
        if n and (dist <= passed + n + 1.e-6 or i == len(a["lengths"]) - 1):
            tangent = path[i + 1] - path[i]
            gait = min(1., 1. if b["moving_at_start"] else p / .085, 1. if b["moving_at_end"] else (1. - p) / .085)
            heading = math.atan2(tangent.y, tangent.x)
            if b.get("turn_at_end") and frame > b["end_frame"]:
                delta = a["heading"] - heading
                heading += math.atan2(math.sin(delta), math.cos(delta)) * min(1., (frame - b["end_frame"]) / 9.)
            return (path[i].lerp(path[i + 1], min(1., max(0., (dist - passed) / n))),
                    heading, a["phase"] + dist, gait, p)
        passed += n
    return path[-1], a["heading"], a["phase"] + dist, 0., p


def make_camera(shot, room, actors):
    cam = shot["camera"]
    if "position" in cam and "target" in cam:
        origin = Vector((room["offset"], 0, 0))
        pos, target = origin + Vector(cam["position"]), origin + Vector(cam["target"])
        lens = cam.get("lens", 37.)
    elif cam.get("coverage"):
        actor = actors[cam["focus"]]
        loc = actor["path"][-1]
        forward = Vector((math.cos(actor["heading"]), math.sin(actor["heading"]), 0))
        side = Vector((forward.y, -forward.x, 0))
        if side.x < 0:
            side = -side
        side *= cam["axis"]
        view = cam["coverage"]
        target = loc + Vector((0, 0, 1.48 if view == "tight" else 1.42))
        if view == "pair":
            target = (loc + actors[cam["partner"]]["path"][-1]) * .5 + Vector((0, 0, 1.21))
            pos = target + side * 4.55 + Vector((0, 0, .3))
        elif view == "shoulder":
            near = actors[cam["partner"]]["path"][-1]
            pos = near + forward * .40 + side * .40 + Vector((0, 0, 1.57))
            target += side * .08
        else:
            pos = target + forward * (1.38 if view == "tight" else 1.65) + side * (.54 if view == "tight" else 1.03) + Vector((0, 0, .1))
        pos.y = min(pos.y, 1.40)
        lens = cam["lens"]
    elif (cam.get("move") == "still" and cam["view"] == "wide" and len(actors) > 1
          and cam["focus"] in actors and actors[cam["focus"]]["b"]["from"] == "far"
          and actors[cam["focus"]]["b"]["to"] == "work"):
        start = actors[cam["focus"]]["path"][0]
        pos = start + Vector((1.55, -3.05, 1.62))
        target = start + Vector((0, 1.20, 1.10))
        lens = 35.
    elif cam.get("move") == "track" and cam["focus"] in actors:
        subject = actors[cam["focus"]]
        loc = subject["path"][0]
        direction = 1 if subject["path"][-1].x >= loc.x else -1
        wide = cam["view"] == "wide"
        target = loc + Vector((.09 * direction, 0, 1.01 if wide else 1.31))
        pos = target + Vector((.81 * direction, -3.18 if wide else -2.18, .14))
        if wide and subject["b"]["from"] == "far" and subject["b"]["to"] == "work":
            pos = target + Vector((.82, -3.08, .54))
            if len(actors) > 1:
                pos = loc + Vector((1.72, -3.05, 1.62))
                target = loc + Vector((0, .72, 1.1))
        lens = 45. if wide else 55.
        if wide and len(actors) > 1 and subject["b"]["from"] == "far":
            lens = 31.
    elif cam.get("include_prop") in room["props"] and cam["focus"] in actors:
        subject = actors[cam["focus"]]
        loc = subject["path"][-1]
        prop = room["props"][cam["include_prop"]]
        eye = loc + Vector((0, 0, 1.59 - (.415 if subject["seated"] else 0.)))
        target = .50 * (eye + prop)
        sign_x = -1 if prop.x <= loc.x else 1
        pos = target + Vector((1.70 * sign_x, .46, .12))
        lens = 42.
    elif cam["view"] == "insert" and shot.get("props"):
        flat = shot["placement"] in ("table", "palm")
        target = insert_mark(shot, room) + Vector((0, -.064, 0) if flat else (0, 0, -.061))
        pos = target + Vector((.04, -.26, .46) if flat else (-.11, -.51, .02))
        lens = 41.
        if shot.get("slide"):
            pos = target + Vector((0, -.018, .67))
    elif cam["focus"] in ("door", "work") and cam["view"] == "insert":
        target = room["marks"][cam["focus"]] + Vector((0, .60, 1.36 if cam["focus"] == "door" else 1.02))
        pos = target + Vector((-.29 * room["sign"], -2.16, .035))
        lens = 57.
    elif cam["view"] == "wide" or cam["focus"] not in actors:
        pos, target = Vector((room["offset"], -6.02, 1.57)), Vector((room["offset"], .32, 1.06))
        lens = 36.
    else:
        a = actors[cam["focus"]]
        loc, heading, *_ = sample(a, shot["frames"] // 2)
        close = cam["view"] in ("close", "insert")
        target = loc + Vector((0, 0, (1.55 if close else 1.22) - (.415 if a["seated"] else 0)))
        look = Vector((math.cos(heading), math.sin(heading), 0))
        side = Vector((look.y, -look.x, 0))
        if side.y > .0001 or (abs(side.y) < .0001 and side.x < 0):
            side = -side
        dist = 1.60 if close else 2.85
        angle = cam.get("side")
        aim = unit(look + angle * side) if angle is not None else unit(.55 * look + .95 * side)
        pos = target + aim * dist + Vector((0, 0, .05 if close else .14))
        pos.y = min(pos.y, 1.39)
        lens = 56. if close else 44.
    lens = cam.get("lens", lens)
    camera = stage.camera(shot["id"] + " / " + cam["view"], pos, target, lens)
    d = (target - pos).length
    return camera, (max(.08, d - 1.4), d + 2.7)


def bake(plan, dest):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.render.resolution_x, scene.render.resolution_y = plan["width"], plan["height"]
    scene.render.resolution_percentage, scene.render.fps = 100, plan["fps"]
    rooms = {k: build_set(k, v, i * 25.) for i, (k, v) in enumerate(plan["sets"].items())}
    rigs = {k: build_rig(k, v) for k, v in plan["cast"].items()}
    props = {k: build_prop(k, v) for k, v in plan.get("props", {}).items()}
    supports = {s["id"]: insert_support(s, rooms[s["set"]], plan["cast"]) for s in plan["shots"]
                if s.get("props") and s["camera"]["view"] == "insert" and (s["placement"] in ("lock", "palm") or s.get("hands"))}
    # Keep clay lower-face calm for MiniMax H3 steering guides unless clay_mouth_flap is explicitly requested.
    animate_mouth = bool(plan.get("clay_mouth_flap", False))
    levels = json.loads((dest / "levels.json").read_text()) if (animate_mouth and (dest / "levels.json").is_file()) else {}
    mouths, smiles = {}, {}
    smiling = {name for shot in plan["shots"] for name, b in shot["actors"].items() if "smile" in b}
    if levels or smiling:
        for name, rig in rigs.items():
            mouth = next(o for o in rig.children if o.name.startswith(name + " / Mouth"))
            mouth.shape_key_add(name="Rest")
            if name in smiling:
                smile = mouth.shape_key_add(name="Smile")
                for point in smile.data:
                    corner = (point.co.y / .024) ** 2
                    point.co.y *= 1.55
                    point.co.z += .019 * corner - .003
                    point.co.x -= .004 * corner
                smiles[name] = smile
            if levels:
                opened = mouth.shape_key_add(name="Speech")
                for point in opened.data:
                    point.co.z = 1.593 + (point.co.z - 1.601) * 3.5
                mouths[name] = opened
    for index, rig in enumerate(rigs.values(), 1):
        for child in rig.children:
            child.pass_index = index
    remap = outputs(scene, dest, 1., 9., len(rigs))
    previous, distance, cameras, door_states = {}, {}, [], {}
    first = 0
    for shot in plan["shots"]:
        room = rooms[shot["set"]]
        door_id = plan["sets"][shot["set"]].get("door_id", shot["set"])
        initial_door = door_states.get(door_id, 0.)
        actors = setup_actors(shot, room, previous, distance)
        for name, (support, mark) in supports.items():
            support.location = mark if name == shot["id"] else (0, 0, -8)
            for frame in (first, first + shot["frames"] - 1):
                support.keyframe_insert(data_path="location", frame=frame)
        if levels:
            for name, shape in mouths.items():
                performs = any(line["mode"] == "onscreen" and line["speaker"] == name for line in shot["dialogue"])
                for frame, value in enumerate(levels[shot["id"]]):
                    shape.value = value if performs else 0.
                    shape.keyframe_insert(data_path="value", frame=first + frame)
        for name, shape in smiles.items():
            at = shot["actors"].get(name, {}).get("smile")
            last = shot["frames"] - 1
            for frame in sorted({0, last, at or 0, min(last, (at or 0) + 9)}):
                shape.value = float(at is not None and (at == 0 or frame > at))
                shape.keyframe_insert(data_path="value", frame=first + frame)
        camera, depths = make_camera(shot, room, actors)
        origin = camera.location.copy()
        cam = shot["camera"]
        move = cam.get("move", "still")
        cameras.append(camera)
        marker = scene.timeline_markers.new(shot["id"] + " / " + shot["set"], frame=first)
        marker.camera = camera
        for name, val in zip(("From Min", "From Max"), depths):
            remap.inputs[name].default_value = val
            remap.inputs[name].keyframe_insert(data_path="default_value", frame=first)
            remap.inputs[name].keyframe_insert(data_path="default_value", frame=first + shot["frames"] - 1)
        for t in range(shot["frames"]):
            f, door = first + t, initial_door * max(0., 1. - t / (scene.render.fps * .8))
            if move != "still":
                p = t / max(1, shot["frames"] - 1)
                if move == "track":
                    focus = actors[cam["focus"]]
                    delta = sample(focus, t)[0] - focus["path"][0]
                    delta.x *= .92
                else:
                    travel = {"push": .24, "pull": -.24, "left": -.14, "right": .14}[move]
                    axis = (0, 0, -1) if move in ("push", "pull") else (1, 0, 0)
                    delta = camera.rotation_euler.to_quaternion() @ Vector(axis) * (travel * p * p * (3 - 2 * p))
                camera.location = origin + delta
                camera.keyframe_insert(data_path="location", frame=f, group="Camera move")
            for name, rig in rigs.items():
                if name not in actors:
                    if t in (0, shot["frames"] - 1):
                        rig.location = (room["offset"] + 14, 8, -5)
                        rig.keyframe_insert(data_path="location", frame=f, group="Blocking")
                    continue
                a = actors[name]
                point, heading, phase, gait, p = sample(a, t)
                gestures = {}
                for key in a["b"]["poses"]:
                    away = max(0, key["frame"] - t, t - key["frame"] - key.get("hold_frames", 0))
                    rate = max(0., 1. - away / min(24., shot["frames"] * .25))
                    strength = rate * rate * (3. - 2. * rate) * key["weight"]
                    gestures[key["pose"]] = max(gestures.get(key["pose"], 0.), strength)
                if a["b"].get("typing"):
                    gestures["typing"] = t + 1
                apply_pose(rig, point.copy(), heading, phase, gait, seated=a["seated"], gesture=gestures,
                           hand=a["b"].get("prop_hand", "R"))
                for attr in ("location", "rotation_euler"):
                    rig.keyframe_insert(data_path=attr, frame=f, group="Blocking")
                for pb in rig.pose.bones:
                    pb.keyframe_insert(data_path="rotation_quaternion", frame=f, group=pb.name)
                action = a["b"]["action"]
                if action in ("enter", "exit", "open") and not room["exterior"]:
                    if action == "enter":
                        opening = min(1., max(0., (t + 1) / max(1., .18 * shot["frames"])), (1. - p) / .24)
                    else:
                        opening = min(1., max(0., (p - .27) / .35))
                    door = max(door, opening)
                if t == shot["frames"] - 1:
                    previous[(shot["set"], name)] = {"position": point.copy(), "heading": heading, "seated": a["seated"]}
                    distance[name] = phase
            for name, prop in props.items():
                prop["story_prop"] = name
                owner = shot.get("props", {}).get(name)
                prop.rotation_euler = (0, 0, 0)
                if owner is None:
                    if t not in (0, shot["frames"] - 1):
                        continue
                    prop.location = (0, 0, -8)
                elif owner in actors:
                    bpy.context.view_layer.update()
                    rig = rigs[owner]
                    hand = actors[owner]["b"].get("prop_hand", "R")
                    side = 1 if hand == "L" else -1
                    arm = rig.pose.bones["forearm." + hand]
                    palm = rig.matrix_world @ arm.matrix @ arm.bone.matrix_local.inverted()
                    prop.location = (palm @ Vector((.010, side * .235, .843))
                                     + rig.matrix_world.to_quaternion() @ Vector((.052, -side * .047, -.034)))
                else:
                    prop.location = insert_mark(shot, room)
                    if shot["placement"] in ("table", "palm"):
                        prop.rotation_euler.x = -math.pi / 2
                        if shot.get("slide"):
                            progress = min(1., max(0., (t / max(1, shot["frames"] - 1) - .12) / .67))
                            travel = .18 * progress * progress * (3 - 2 * progress)
                            prop.location.y += .11 - travel
                            if shot.get("hands"):
                                hand = next(h for h in supports[shot["id"]][0].children if h.get("slides_prop"))
                                hand.location.y = .11 - travel + .30 * max(0., progress - .67)
                                hand.keyframe_insert(data_path="location", frame=f)
                    else:
                        prop.rotation_euler.y = .12 * math.sin(t * .22) * math.exp(-t * .018)
                for attr in ("location", "rotation_euler"):
                    prop.keyframe_insert(data_path=attr, frame=f, group="Prop blocking")
            sign = room["sign"] if room["exterior"] else -room["sign"]
            room["hinge"].rotation_euler.z = sign * math.radians(88) * door
            room["hinge"].keyframe_insert(data_path="rotation_euler", frame=f)
        door_states[door_id] = door
        for name, b in shot["actors"].items():
            for k in b["poses"]:
                scene.timeline_markers.new(f"{name} / {k['pose']}", frame=first + k["frame"])
        for line in shot.get("dialogue", []):
            scene.timeline_markers.new(f"{line['id']} / {line['speaker']}", frame=first + line["frame"])
        first += shot["frames"]
    scene.frame_start, scene.frame_end = 0, first - 1
    scene.camera = cameras[0]
    for action in bpy.data.actions:
        for layer in action.layers:
            for strip in layer.strips:
                for bag in strip.channelbags:
                    for curve in bag.fcurves:
                        for key in curve.keyframe_points:
                            key.interpolation = "LINEAR"
    scene.frame_set(0)
    bpy.context.preferences.filepaths.save_version = 0
    scene.render.filepath = "//clay/frame-"
    for node in scene.compositing_node_group.nodes:
        if node.type == "OUTPUT_FILE":
            node.directory = "//" + node["steering_pass"] + "/"
    for screen in bpy.data.screens:
        for area in screen.areas:
            if area.type == "VIEW_3D":
                area.spaces.active.region_3d.view_perspective = "CAMERA"
                area.spaces.active.overlay.show_overlays = False
    return scene


def measure_composition(scene, camera, shot, first):
    samples = []
    for t in (0, shot["frames"] // 2, shot["frames"] - 1):
        scene.frame_set(first + t)
        def project(point):
            v = world_to_camera_view(scene, camera, point)
            return [round(float(c), 4) for c in v]
        people = {}
        for name in shot["actors"]:
            rig = bpy.data.objects[name]
            head = rig.pose.bones["head"]
            people[name] = {"face": project(rig.matrix_world @ ((head.head + head.tail) * .5)),
                            "top": project(rig.matrix_world @ head.tail),
                            "shoulders": [project(rig.matrix_world @ rig.pose.bones["upper_arm." + arm].head)
                                          for arm in ("L", "R")]}
        objects = {o["story_prop"]: project(o.matrix_world.translation) for o in scene.objects
                   if o.get("story_prop") in shot["props"]}
        samples.append(dict(frame=t, people=people, objects=objects))
    return samples


def main():
    planfile, destination, mode = sys.argv[sys.argv.index("--") + 1:]
    plan, dest = json.loads(Path(planfile).read_text(encoding="utf-8")), Path(destination).resolve()
    scene = bake(plan, dest) if mode == "build" else bpy.context.scene
    if scene.render.engine != "CYCLES" or scene.cycles.device != "CPU" or scene.render.compositor_device != "CPU":
        raise ValueError("The steering draft requires CPU Cycles and CPU compositing")
    cuts = sorted((m for m in scene.timeline_markers if m.camera), key=lambda m: m.frame)
    if len(cuts) != len(plan["shots"]) or scene.frame_start != 0:
        raise ValueError("The number of bound camera cuts must match the plan and start at frame 0")
    first, timeline = 0, {}
    for cut, s in zip(cuts, plan["shots"]):
        if cut.frame != first:
            raise ValueError(f"{s['id']}: the plan places the cut on frame {first}, the scene has it on {cut.frame}")
        timeline[s["id"]] = {"start": first, "end": first + s["frames"] - 1, "actors": list(s["actors"]),
                             "camera": cut.camera.name, "set": s["set"], "script": s["script"]}
        if s["camera"].get("coverage") or s.get("slide"):
            timeline[s["id"]]["projection"] = measure_composition(scene, cut.camera, s, first)
        first += s["frames"]
    scene.frame_set(0)
    if scene.frame_end != first - 1:
        raise ValueError("The scene and plan must cover the same number of frames")
    if (scene.render.fps != plan["fps"] or scene.render.fps_base != 1 or scene.render.resolution_percentage != 100
            or (scene.render.resolution_x, scene.render.resolution_y) != (plan["width"], plan["height"])):
        raise ValueError("Edited stage must keep the planned frame rate and picture size")
    if (dest / "mix.wav").is_file():
        editor = scene.sequence_editor or scene.sequence_editor_create()
        old = editor.strips.get("TakeFive dialogue")
        if old:
            editor.strips.remove(old)
        voice = editor.strips.new_sound("TakeFive dialogue", str(dest / "mix.wav"), 1, 0)
        voice.sound.pack()
        scene.render.use_sequencer = False
        scene.sync_mode = 'AUDIO_SYNC'
    bpy.context.preferences.filepaths.save_version = 0
    if mode == "build" or (dest / "mix.wav").is_file():
        bpy.ops.wm.save_as_mainfile(filepath=str(dest / "stage.blend"), relative_remap=False)
    (dest / "timeline.json").write_text(json.dumps(timeline, indent=2), encoding="utf-8")
    scene.render.filepath = str(dest / "clay" / "frame-")
    for node in scene.compositing_node_group.nodes:
        if node.type == "OUTPUT_FILE":
            node.directory = str(dest / node["steering_pass"])
    scenesettings = {"engine": scene.render.engine, "cycles_device": scene.cycles.device,
                     "compositor_device": scene.render.compositor_device, "rigs": [o.name for o in scene.objects if o.type == "ARMATURE"],
                     "frames": scene.frame_end - scene.frame_start + 1, "fps": scene.render.fps,
                     "clay_mouth_flap": bool(plan.get("clay_mouth_flap", False))}
    (dest / "blender-settings.json").write_text(json.dumps(scenesettings, indent=2), encoding="utf-8")
    bpy.ops.render.render(animation=True)


if __name__ == "__main__":
    main()
''', encoding="utf-8")

# 14. TakeFive/generation/local_engine.py (persistent weight cache + sync_inputs across retries)
(BUILD / "TakeFive/generation/local_engine.py").write_text('''"""Run a private, offline ComfyUI process only for an explicit render or CPU smoke test."""
from contextlib import contextmanager
import hashlib
import json
import os
from pathlib import Path
import shutil
import socket
import subprocess
import sys
import time
from urllib import error, request
import uuid


def _sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        while chunk := f.read(1024 * 1024):
            h.update(chunk)
    return h.hexdigest()


class LocalEngine:
    def __init__(self, child, port, inputs, outputs, log):
        self.child, self.inputs, self.outputs, self.log = child, inputs, outputs, log
        self.address = f"http://127.0.0.1:{port}"

        class LocalOnly(request.HTTPRedirectHandler):
            def redirect_request(self, req, fp, code, msg, headers, newurl):
                return None

        self.client = request.build_opener(request.ProxyHandler({}), LocalOnly())

    def sync_inputs(self, source_dir: Path) -> None:
        """Stage new or updated input files into this running engine without mutating hardlinks."""
        source_dir = Path(source_dir)
        if not source_dir.is_dir():
            return
        for src in source_dir.iterdir():
            if not src.is_file():
                continue
            dest = self.inputs / src.name
            if dest.exists():
                try:
                    if os.path.samefile(src, dest):
                        continue
                except OSError:
                    pass
                if dest.stat().st_size == src.stat().st_size and _sha256(dest) == _sha256(src):
                    continue
                dest.unlink()
            try:
                os.link(src, dest)
            except OSError:
                shutil.copyfile(src, dest)

    def api(self, path, payload=None):
        if self.child.poll() is not None:
            raise RuntimeError("The private inference process ended. See " + str(self.log))
        body = json.dumps(payload).encode() if payload is not None else None
        req = request.Request(self.address + path, data=body, headers={"Content-Type": "application/json"})
        try:
            with self.client.open(req, timeout=30) as response:
                return json.load(response)
        except error.HTTPError as exc:
            raise RuntimeError(f"Local ComfyUI HTTP {exc.code}: " + exc.read(5000).decode(errors="replace")) from exc

    def run(self, graph, outputs):
        ticket = self.api("/prompt", {"prompt": graph, "client_id": str(uuid.uuid4())})
        job = ticket["prompt_id"]
        print(f"Local ComfyUI job {job}", flush=True)
        while True:
            history = self.api("/history/" + job).get(job)
            if history:
                if history.get("status", {}).get("status_str") == "error":
                    errors = [m[1] for m in history["status"]["messages"] if m[0] in ("execution_error", "execution_interrupted")]
                    detail = errors[-1] if errors else {}
                    raise RuntimeError(f"{detail.get('node_type', 'ComfyUI')}: {detail.get('exception_message', 'Job interrupted')}. Log: {self.log}")
                found = {}
                for node, label in outputs.items():
                    data = history.get("outputs", {}).get(node, {})
                    entries = data.get("images") or data.get("videos") or []
                    if not entries:
                        raise RuntimeError(f"Missing output {label} from local job {job}")
                    entry = entries[0]
                    result = (self.outputs / entry.get("subfolder", "") / entry["filename"]).resolve()
                    if entry.get("type") != "output" or not result.is_relative_to(self.outputs.resolve()) or not result.is_file():
                        raise RuntimeError(f"Invalid output path for {label}")
                    found[label] = result
                return found
            time.sleep(1)


def build_comfy_args(
    python: Path,
    engine: Path,
    port: int,
    run: Path,
    inputs: Path,
    outputs: Path,
    model_paths: Path,
    *,
    cpu: bool = False,
    extensions=(),
    cache_none: bool = False,
    reserve_vram: float = 1.0,
) -> list[str]:
    """Build ComfyUI CLI arguments. Retains loaded weights across shots by default (no --cache-none)."""
    flags = ["--lowvram", "--reserve-vram", str(reserve_vram)]
    if cpu:
        flags = ["--cpu", "--disable-xformers", "--disable-dynamic-vram"]
    if cache_none:
        flags.append("--cache-none")
    if extensions:
        flags.extend(["--whitelist-custom-nodes", *extensions])
    return [
        str(python), "-B", str(engine / "main.py"),
        "--listen", "127.0.0.1", "--port", str(port), "--offline",
        "--disable-all-custom-nodes", "--disable-auto-launch", "--preview-method", "none",
        "--base-directory", str(run), "--input-directory", str(inputs), "--output-directory", str(outputs),
        "--extra-model-paths-config", str(model_paths), "--database-url", "sqlite:///:memory:",
        *flags,
    ]


@contextmanager
def private_engine(machine, models, job, scratch, cpu=False, *, node_directory=None, extensions=(), cache_none=False, reserve_vram=1.0):
    engine = Path(machine["comfy_directory"]).resolve()
    python = Path(machine["python"]).resolve()
    run = scratch / ("engine-" + uuid.uuid4().hex)
    inputs, outputs = run / "input", run / "output"
    inputs.mkdir(parents=True)
    outputs.mkdir()
    marker = "session-" + uuid.uuid4().hex + ".png"
    from PIL import Image
    Image.new("RGB", (1, 1)).save(inputs / marker)
    model_paths = run / "model-paths.yaml"
    config = {"base_path": str(models), **{p.name: p.name for p in models.iterdir() if p.is_dir()}}
    if node_directory is not None:
        (run / "custom_nodes").mkdir()
        config["custom_nodes"] = str(node_directory.resolve())
    model_paths.write_text(json.dumps({"takefive": config}), encoding="utf-8")
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        port = sock.getsockname()[1]
    env = dict(os.environ, HF_HUB_OFFLINE="1", TRANSFORMERS_OFFLINE="1", HF_HUB_DISABLE_TELEMETRY="1",
               PYTHONDONTWRITEBYTECODE="1", PYTHONUTF8="1", TORCH_HOME=str(run / "torch"))
    if cpu:
        env.update(CUDA_VISIBLE_DEVICES="-1", HIP_VISIBLE_DEVICES="-1", ROCR_VISIBLE_DEVICES="-1")
    args = build_comfy_args(
        python, engine, port, run, inputs, outputs, model_paths,
        cpu=cpu, extensions=extensions, cache_none=cache_none, reserve_vram=reserve_vram,
    )
    log = scratch / (run.name + ".log")
    with log.open("wb") as stream:
        child = subprocess.Popen(args, cwd=scratch, env=env, stdout=stream, stderr=subprocess.STDOUT,
                                 creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        try:
            local = LocalEngine(child, port, inputs, outputs, log)
            if (job / "input").is_dir():
                local.sync_inputs(job / "input")
            for _ in range(180):
                try:
                    meta = local.api("/object_info/LoadImage")
                    if marker in json.dumps(meta["LoadImage"]["input"]):
                        break
                except (OSError, KeyError):
                    pass
                time.sleep(1)
            else:
                raise TimeoutError("The private ComfyUI process did not become ready. See " + str(log))
            yield local
        finally:
            if child.poll() is None:
                child.terminate()
                try:
                    child.wait(timeout=15)
                except subprocess.TimeoutExpired:
                    child.kill()
                    child.wait()
            if run.is_dir() and run.resolve().parent == scratch.resolve():
                for delay in (0, .25, 1):
                    time.sleep(delay)
                    try:
                        shutil.rmtree(run)
                        break
                    except FileNotFoundError:
                        break
                    except OSError as exc:
                        if getattr(exc, "winerror", None) not in (32, 33):
                            raise
                else:
                    print(f"Windows is still releasing temporary render files in {run}", file=sys.stderr)
''', encoding="utf-8")

print("Wrote steering/episode.py, steering/blender_film.py, generation/local_engine.py")