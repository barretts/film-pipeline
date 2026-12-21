"""Block an episode from its directed shots and measured performances, without a second edit clock."""
import re
from pathlib import Path
import shutil
import time

from steering.blocking import PALETTE, directed_poses, validate
from steering.rooms import framing_error, kit_for, scene_order
from takefive.screenplay import active_cast, names_in
from takefive.casting import read_json
from takefive.finishing import checksum
from takefive.script import ROOT, WORK, digest, dump


COLORS = {**PALETTE,"copper":"A74E2B","emerald":"107555","green":"187453","ivory":"F3EAD9",
          "mustard":"D19D2D","yellow":"E7BC47","cobalt":"235DB5","silver":"B6B7B4","scarlet":"B92432"}


def color(words, fallback):
    match = re.search(r"\b("+"|".join(COLORS)+r")\b",words,re.I)
    return COLORS[match[0].lower()] if match else fallback


def skin_tone(appearance):
    dark = re.search(r"\b(?:(?:deep brown|dark brown|dark|brown) skin|black (?:man|woman|person))\b",appearance,re.I)
    return "855444" if dark else "DCA589"


def camera_move(words, walking):
    if re.search(r"\b(?:static|fixed|locked|tripod|no camera movement|camera (?:stays )?still)\b",words,re.I):
        return "still"
    if walking:
        return "track"
    if re.search(r"\b(?:push[ -]in|zoom in|dolly in|slow moving shot|camera pushes in)\b",words,re.I):
        return "push"
    if re.search(r"\b(?:pull[ -]out|pull back|dolly back)\b",words,re.I):
        return "pull"
    side = re.search(r"\b(?:dolly|truck|pan|movement) (?:to (?:the )?)?(left|right)\b",words,re.I)
    return side[1].lower() if side else "still"


def stage_plan(plan, timing, events):
    if plan.get("production"):
        from steering.production_stage import stage_plan as perform
        return perform(plan,timing,events)
    from steering.furniture import seat_mark
    state = plan["state"]
    cast,sets,shots = {},{},[]
    staged = set()
    groups = active_cast(plan["shots"])
    for shot,start,length,roles in zip(plan["shots"],timing["starts"],timing["lengths"],groups,strict=True):
        key,place,visible = shot["id"],shot["place"],shot["visible"]
        order = scene_order(plan,roles,shot)
        coverage = shot.get("coverage")
        partner = shot.get("partner")
        if coverage=="shoulder":
            visible = [*visible,partner]
        location = state["places"][place]
        kit = kit_for(place,location,shot.get("exterior"))
        if place in sets and sets[place]["kit"]!=kit:
            raise ValueError(f"Use different location names for interior and exterior views of {place}")
        sets.setdefault(place,dict(kind="street" if kit=="street" else "interior",kit=kit,description=location["appearance"],
                            door_side="left",door_color="brown",door_hex="70492E",door_id=place))
        if location.get("furniture"):
            sets[place]["furniture"] = location["furniture"]
        objects = shot.get("objects",{})
        carriers = {p["holder"]:p["hand"] for item in objects.values()
                    for p in (item["start"],item["end"]) if p["holder"] in visible}
        lines = [{"id":line["id"],"speaker":line["speaker"],"mode":line["mode"],"text":line["text"],
                  "frame":line["at_sample"]//2000-start,"samples":line["samples"],
                  "start_sample":line["at_sample"]-start*2000} for line in events if line["shot"]==key]
        words = shot.get("stage_direction") or shot["action"]
        # A writer can name the keyhole in the camera note. Never interpret
        # "camera lock" or "locked tripod" as a physical door.
        door_insert = shot["camera"]=="insert" and re.search(
            r"\b(?:keyhole|(?:the|brass|door|metal|silver|rusty) lock)\b",shot.get("lens") or "",re.I)
        placement = ("lock" if door_insert or re.search(r"\b(?:lock|keyhole)\b",words,re.I) else
                     "palm" if re.search(r"\bpalm\b(?![ -]down)",words,re.I) else
                     "hanging" if re.search(r"\b(?:hangs?|swings?|sways?)\b",words,re.I) else "table")
        reception = kit=="reception"
        slide = bool(shot["props"] and placement=="table" and shot["camera"]=="insert"
                     and re.search(r"\bslides?\b.*\bacross\b",words,re.I))
        changes = [item for item in objects.values() if item["start"]!=item["end"]]
        if objects and changes:
            slide = any(i["interaction"]=="slide" for i in changes)
        if shot["props"] and placement=="table" and not any(v in visible for v in shot["props"].values()):
            sets[place]["support"] = True
        actors = {}
        moving = None
        for i,name in enumerate(visible):
            person = state["people"][name]
            appearance = person["appearance"]
            clothing = shot["wardrobe"].get(name) or shot.get("costumes",{}).get(name) or person["wardrobe"] or appearance
            hair = re.search(r"(\w+)(?:[- ]\w+)? (hair|bob|curls|braids)\b",appearance,re.I)
            cast.setdefault(name,dict(description=appearance,coat=color(clothing,"485776"),
                skin=skin_tone(appearance),hair=color(hair[0] if hair else "","432A21"),cap=None,
                shaved=bool(re.search(r"\b(?:shaved head|bald)\b",appearance,re.I)),bob="bob" in appearance.lower(),
                bare_hands="gloves" not in clothing.lower(),
                pants="354052",boots="27222A",glasses="glasses" in appearance.lower(),bun="bun" in appearance.lower()))
            # Limit a walk or a gesture to its subject in a shared shot.
            clause = words
            if len(visible)>1:
                tokens = re.split(r"(?<!\w)("+"|".join(map(re.escape,visible))+r")(?!\w)",words,flags=re.I)
                clause = " ".join(v for n,v in zip(tokens[1::2],tokens[2::2]) if n.casefold()==name.casefold())
            speech = [line for line in lines if line["mode"]=="onscreen" and line["speaker"]==name]
            action = "talk" if speech else "listen"
            source = ("center" if len(visible)==1 else "visitor" if i==0 else "staff")
            if (place,name) in staged:
                source = "carry"
            dest = source
            behind = reception and "behind the desk" in clause.lower() and "step" in clause.lower()
            if behind:
                action,source,dest = "walk","staff_back","staff"
                moving = moving or name
            elif re.search(r"\b(?:exits|walks out|leaves the room)\b",clause,re.I):
                action,source,dest,moving = "exit","center","outside",name
            elif re.search(r"\b(?:walks?|walking|crosses|crossing|strides?|approaches|moves across)\b",clause,re.I):
                reverse = re.search(r"(?:toward|to|screen|moves?) (?:the )?left\b",clause,re.I)
                source,dest = ("right","center") if reverse else ("door","work")
                action,moving = "walk",name
            elif re.search(r"\b(?:enters|comes in|steps inside)\b",clause,re.I):
                action,source,dest,moving = "enter","outside","center",name
            elif re.search(r"\b(?:sits|seated|sitting)\b",clause,re.I):
                action,source,dest = action+"_seated","staff","staff"
            approaching = reception and not behind and action=="walk" and "front desk" in clause.lower()
            typing = reception and shot.get("cue")=="typing"
            if approaching:
                source,dest = "far","work"
            elif typing or (kit in {"reception","counter"} and action in ("talk","listen") and
                            re.search(r"\bbehind (?:the )?(?:(?:front|reception) )?(?:desk|counter)\b",clause,re.I)):
                source = dest = "staff"
            if action=="exit":
                staged.discard((place,name))
            else:
                staged.add((place,name))
            poses = directed_poses(clause,length)
            for pose in poses:
                if pose["pose"]=="lean" and shot["camera"]=="close":
                    pose["weight"] = .35
            if re.search(r"\b(?:turns|glances|looks) (?:toward|to|at|away|left|right)",clause,re.I):
                poses.append({"frame":length//2,"pose":"look","weight":.6,"hold_frames":length//4})
            if (name in carriers or name in shot["props"].values()) and not any(p["pose"]=="raise_hand" for p in poses):
                at = min(12,length//4) if re.search(r"\b(?:lifts?|raises?)\b",clause,re.I) else 0
                poses.append({"frame":at,"pose":"raise_hand","weight":.78,"hold_frames":length-1-at})
            for line in speech:
                at = min(length-1,line["frame"]+min(8,line["samples"]//4000))
                poses.append({"frame":at,"pose":"talk","weight":.48})
            actors[name] = {"action":action,"from":source,"to":dest,"face":"front",
                            "start_frame":0,"end_frame":max(1,round((length-1)*.78)) if name==moving else length-1,
                            "moving_at_start":False,"moving_at_end":False,"turn_at_end":name==moving,
                            "poses":poses}
            if approaching:
                actors[name]["face"] = "work"
            elif behind:
                end = min(length-1, round(.72*length) if len(visible)>1 else 12)
                actors[name].update(start_frame=max(0,end-12),end_frame=end)
            elif typing:
                actors[name]["typing"] = True
            elif reception and source=="carry":
                actors[name]["face"] = "carry"
            if re.search(r"\b(?:smiles|smiling)\b",clause,re.I):
                actors[name]["smile"] = 0 if "still smiling" in clause.lower() else length//2
            follow = (len(order)==2 and len(visible)==1 and shot.get("direction")
                      and action in ("talk","listen") and not shot.get("classic"))
            if (coverage and partner) or follow:
                other = next(n for n in order if n!=name)
                if source!="carry" and action in ("talk","listen") and not typing:
                    mark = "staff" if order.index(name)==0 else "work"
                    actors[name].update({"from":mark,"to":mark})
                actors[name]["face"] = other
                actors[name]["other_mark"] = "work" if order.index(other) else "staff"
            if name==visible[0] and shot.get("performance"):
                perf = shot["performance"]
                onset = speech[0]["frame"] if speech else length//2
                after = onset+speech[0]["samples"]//2000 if speech else length-1
                at = min(length-1,{"before":max(0,onset-5),"speech":onset,"after":after}[perf["cue"]])
                response = perf["response"]
                pose = {"release":"collar","down":"nod","listen":"look","lean":"lean"}[response]
                if pose=="collar":
                    poses[:] = [p for p in poses if p["pose"] not in ("raise_hand","talk")]
                    poses.append({"pose":pose,"frame":0,"weight":1.,"hold_frames":at})
                else:
                    poses.append({"pose":pose,"frame":at,"weight":.8 if pose=="nod" else .31})
            if name in carriers or name in shot["props"].values():
                # Hold a prop on the camera side of the body. The opposite
                # wrist can be completely outside a portrait reverse shot.
                actors[name]["prop_hand"] = carriers.get(name,"L" if order.index(name)%2 else "R")
        for name,actor in actors.items():
            if name in shot.get("seats",{}):
                actor["seat"] = seat_mark(location,shot["seats"][name])
                actor["action"] = "talk_seated" if actor["action"].startswith("talk") else "listen_seated"
            if name in shot.get("up",[]):
                actor["stand"] = True
        view = shot["camera"]
        move = camera_move(shot.get("lens") or words,moving)
        focus = moving or (visible[0] if visible else "work" if view=="insert" else "room")
        if not visible and shot["props"] and placement=="lock":
            focus = "door"
        camera = {"view":view,"focus":focus,"move":move}
        if shot.get("direction"):
            camera["lens"] = int(shot["direction"]["lens"])
        if len(visible)==1:
            angle = .18 if "prop_hand" in actors[focus] else .35
            camera["side"] = -angle if order.index(focus)%2==0 else angle
            if actors[focus].get("other_mark"):
                camera["side"] = angle
            if reception and actors[focus]["face"]=="carry":
                camera["side"] = -angle
            # A single actor facing front has no partner to supply the reverse.
            # Match the portrait's written eyeline without moving the actor.
            if (len(order)==1 and not coverage and view in ("close","medium")
                    and not moving and actors[focus]["face"]=="front"):
                gaze = re.search(r"\bgaze (left|right)\b",shot.get("lens") or "",re.I)
                if gaze:
                    camera["side"] = angle if gaze[1].lower()=="left" else -angle
        if coverage:
            camera["coverage"] = coverage
            camera["partner"] = partner
            camera["axis"] = 1
        hands = names_in(words,state["people"])[:2] if slide else []
        if changes and view=="insert":
            hands = list(dict.fromkeys(n for item in changes for n in
                         (item["actor"],item["recipient"],item["start"]["holder"],item["end"]["holder"])
                         if n in state["people"]))[:2]
        cuffs = {n:dict(skin=skin_tone(state["people"][n]["appearance"]),
                        coat=color(shot.get("costumes",{}).get(n) or state["people"][n]["wardrobe"],"485776")) for n in hands}
        shots.append({"id":key,"script":words,"set":place,"frames":length,"camera":camera,
                      "beat_id":shot.get("beat_id",key),"seed_id":shot.get("seed_id",shot.get("beat_id",key)),
                      "source_frames":length,"source_actors":digest(actors),
                      "actors":actors,"dialogue":lines,"props":shot["props"],"placement":placement,
                      "slide":slide,
                      "hands":hands,"cuffs":cuffs,
                      "use_guide":bool(shot.get("performance") or moving or move!="still" or slide or changes or any(a.get("typing") for a in actors.values()))})
        if objects:
            shots[-1]["objects"] = objects
            shots[-1]["overhead"] = "overhead" in shot.get("lens","").lower()
            if view=="insert" and hands and changes and changes[0]["interaction"] in ("lift","place"):
                # Approach the nearer edge. Reaching across the whole counter
                # can hide a second object for the entire transfer.
                contact = changes[0]["end"] if changes[0]["interaction"]=="place" else changes[0]["start"]
                if contact.get("side")=="left" and contact.get("angle",0)==0:
                    shots[-1]["hand_edge"] = "left"
    result = {"version":1,"title":plan["title"],"fps":24,"width":216,"height":384,
              "cast":cast,"sets":sets,"shots":shots,"props":{
                  n:{**{k:v for k,v in spec.items() if k not in ("physical","owner")},
                     "shade":color(spec["appearance"],"D3AC58")} for n,spec in state["props"].items()}}
    validate(result)
    return result


def version():
    sources = [Path(__file__).with_name(n) for n in ("episode.py","blocking.py","film.py","blender_film.py",
                                                      "blender_stage.py","sets.py","rooms.py","guide_bundle.py","prop_rig.py","furniture.py")]
    return digest([checksum(p) for p in [*sources,ROOT/"takefive"/"stage.py"]])


def apply_cuts(plan, edited):
    """Recompute the audio edit from the changed cut lengths before baking animation."""
    if [s["id"] for s in edited["shots"]] != [s["id"] for s in plan["shots"]]:
        raise ValueError("Blocking must match the script's shot IDs in order")
    for source,shot in zip(plan["shots"],edited["shots"],strict=True):
        if shot.get("beat_id",source.get("beat_id"))!=source.get("beat_id"):
            raise ValueError("Edited blocking belongs to different beats. Rebuild the rehearsal first.")
        expected = set(source["visible"])
        if source.get("coverage")=="shoulder" and not shot["camera"].get("fallback"):
            expected.add(source["partner"])
        if source["place"]!=shot["set"] or expected!=set(shot["actors"]):
            raise ValueError(f"{source['id']}: change cast and location in the script")
        if type(shot["frames"]) is not int or not 18<=shot["frames"]<=360:
            raise ValueError(f"{source['id']}: use 18 to 360 frames for the cut")
        if shot["frames"]!=shot.get("source_frames"):
            source["seconds"] = shot["frames"]/24
            source.pop("planned_duration",None)


def revise(auto, edited):
    if edited is None:
        return auto
    edited["props"] = auto["props"]
    for name,room in auto["sets"].items():
        if room.get("furniture"):
            edited["sets"][name]["furniture"] = room["furniture"]
    for original,shot in zip(auto["shots"],edited["shots"],strict=True):
        if shot["frames"]!=original["frames"]:
            raise ValueError(f"{shot['id']} needs at least {original['frames']} frames for its recording")
        shot["dialogue"] = original["dialogue"]
        shot["props"] = original["props"]
        shot.pop("hand_edge",None)
        if "objects" in original:
            for field in ("objects","overhead","cuffs","hands","slide"):
                shot[field] = original[field]
            if "hand_edge" in original:
                shot["hand_edge"] = original["hand_edge"]
        else:
            shot.pop("objects",None)
        if digest(shot["actors"])==shot.get("source_actors"):
            # Preserve an automatic cue's relation to the cut or the speech
            # when users edit length alone, even across a dialogue bridge.
            shot["actors"] = original["actors"]
            shot["source_actors"] = original["source_actors"]
        else:
            for actor in shot["actors"].values():
                actor["end_frame"] = min(actor["end_frame"],shot["frames"]-1)
        if any(shot.get(field)!=original.get(field) for field in ("camera","actors","placement")):
            shot["use_guide"] = True
        if shot["placement"] not in ("table","palm","lock","hanging") or type(shot["use_guide"]) is not bool:
            raise ValueError(f"{shot['id']}: invalid prop placement or use_guide")
        if any(a.get("prop_hand","R") not in ("L","R") for a in shot["actors"].values()):
            raise ValueError(f"{shot['id']}: choose L or R for prop_hand")
    validate(edited)
    return edited


def verify_framing(stage, timeline, allow_fallback):
    changed = []
    for shot in stage["shots"]:
        cam = shot["camera"]
        if not cam.get("coverage") and not (shot.get("props") and cam["view"]=="insert"):
            continue
        samples = timeline[shot["id"]].get("projection",[])
        if len(samples)!=3:
            raise ValueError(f"{shot['id']} missing projection checks")
        error = framing_error(shot,samples)
        if not error:
            continue
        if allow_fallback and shot.get("physical") and cam["view"]=="insert" and not cam.get("fallback"):
            cam["framing"] = "high-angle" if cam["framing"]=="detail" else "detail"
            cam["fallback"] = error
            changed.append(shot["id"])
            continue
        if not allow_fallback or cam.get("coverage")!="shoulder":
            raise ValueError(f"{shot['id']} {error}. Restage this shot before generation.")
        if shot.get("physical"):
            cam["framing"] = "medium"
            shot["expected"] = [cam["focus"]]
        else:
            del shot["actors"][cam["partner"]]
        cam["coverage"] = "angled"
        cam["fallback"] = error
        shot["source_actors"] = digest(shot["actors"])
        changed.append(shot["id"])
    return changed


def render(project, stage, blend=None, *, previous_mix=None):
    from steering.film import build
    cache = WORK/"episode-blocking"
    started = time.monotonic()
    sound = dict(soundtrack=project/"mix.wav",previous_mix=previous_mix)
    base,report = build(stage,cache,preflight=not blend,**sound)
    if base is None:
        changed = verify_framing(stage,report["projection"],True)
        if not changed:
            raise ValueError("Unexpected Blender preflight result")
        print("Correcting occluded angles before rendering",", ".join(changed),flush=True)
        from takefive.allowance import retry
        for name in changed:
            retry("camera",name)
        dump(project/"blocking.json",stage)
        base,report = build(stage,cache,preflight=True,**sound)
        if base is None:
            verify_framing(stage,report["projection"],False)
            raise ValueError("Blender preflight failed again")
    take = base
    if blend:
        take,report = build(stage,cache,blend,**sound)
    timeline = read_json(take/"timeline.json")
    changed_angles = verify_framing(stage,timeline,blend is None)
    if changed_angles:
        print("Trying angled singles for",", ".join(changed_angles),flush=True)
        base,report = build(stage,cache,**sound)
        take = base
        verify_framing(stage,read_json(take/"timeline.json"),False)
        dump(project/"blocking.json",stage)
    shots = read_json(take/"guides.json")["shots"]
    before = read_json(base/"guides.json")["shots"]
    output = project/"blocking"
    (output/"guides").mkdir(exist_ok=True,parents=True)
    for rel in report["media"]:
        if rel in ("draft.mp4","depth.mp4"):
            continue
        destination = output/rel
        destination.parent.mkdir(exist_ok=True,parents=True)
        if not destination.exists():
            shutil.copyfile(take/rel,destination)
        elif checksum(destination)!=checksum(take/rel):
            raise ValueError(f"Edited preview asset {destination}. Pass the edited stage with --blend or save your copy separately.")
    used = {}
    for shot in stage["shots"]:
        name = shot["id"]
        changed = before[name]["picture_sha256"]!=shots[name]["picture_sha256"]
        if changed or shot["use_guide"]:
            used[name] = output/shots[name]["picture"]
    dump(output/"review.json",{"take":take.name,"seconds":round(time.monotonic()-started,2),
         "frames":report["settings"]["frames"],"warnings":report["warnings"],"steering":list(used)})
    for warning in report["warnings"]:
        print(warning,flush=True)
    print("Blender preview",output/"preview.mp4",flush=True)
    print("Editable stage",output/"stage.blend",flush=True)
    return used
