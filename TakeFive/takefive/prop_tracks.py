"""Compile authored and directed object business into a physical continuity track."""

import re

from steering.furniture import furnish, preferred_surface, seat_cast
from .placement import held, rest, rotate
from .prop_direction import direct_props, intent, MOVES
from .prop_library import catalog, family, placement
from .screenplay import active_cast


def ordered(pending):
    """Mount hosts before their children, then reserve pinned slots before automatic ones."""
    todo = sorted(pending, key=lambda n: "place" not in pending[n])
    while todo:
        for name in todo:
            if pending[name].get("place",{}).get("support") not in todo:
                todo.remove(name)
                yield name
                break
        else:
            raise ValueError("Circular prop supports: " + ", ".join(todo))


def setup(plan, decisions, physical):
    """A prop already on the counter belongs there in the establishing view too."""
    prepared = {}
    first = {}
    seen = set(physical)
    for shot in plan["shots"]:
        anchor = first.setdefault((shot["place"],shot.get("scene")), shot)
        for name in [*shot.get("prop_notes",{}), *shot["props"]]:
            if name in seen:
                continue
            seen.add(name)
            info = decisions.get(shot["beat_id"]+"/"+name)
            if not info or anchor is shot or name in shot.get("prop_notes",{}):
                continue
            if info["result"]["interaction"] in ("place","hold","carry","handoff") or shot["props"].get(name):
                continue
            prepared.setdefault(anchor["id"],{})[name] = info
    return prepared


def location(result, room, key, words):
    surface = result.get("surface") or preferred_surface(room["kit"], key, words)
    return placement(surface + " " + result.get("side","center"))


def automatic(name, key, source, place, state, physical, dest, warnings):
    try:
        return rest(name,key,source,place,state,physical,dest)
    except ValueError as original:
        # One bounded pass over the other surfaces only for an automatic placement.
        for host, prop in state["places"][place]["furniture"].items():
            for top in catalog().get(prop["asset"])["surfaces_cm"]:
                if top.startswith("seat") or (host,top)==(dest["support"],dest["surface"]):
                    continue
                try:
                    result = rest(name,key,source,place,state,physical,placement(host+"."+top))
                except ValueError:
                    continue
                warnings.append(f"Moved {name} to {host}.{top} for clearance in {place}")
                return result
        raise original


def endpoints(plan, notes, locked):
    """Photograph both sides of a physical move, including during a rules-only edit."""
    for shot in plan["shots"]:
        name = shot["id"]
        if name in locked or shot["camera"]!="insert" or shot["visible"]:
            continue
        moving = [(k,o) for k,o in shot.get("objects",{}).items()
                  if k in shot["props"] and o["start"]!=o["end"]]
        if not moving:
            continue
        # The prose planner's shortest slot is five seconds. A single
        # silent hand action rarely needs that much screen time.
        words = shot.get("stage_direction") or shot["action"]
        if (shot.get("planned_duration") and shot.get("seconds")==5 and not shot.get("classic")
                and not shot.get("lens") and not shot["lines"] and shot["cue"]=="none"
                and len(moving)==1 and moving[0][1]["interaction"] in ("lift","place","handoff","slide","change")
                and not re.search(r"\b(?:slow\w*|paus\w*|lingers?|seconds?|then|until|holds?|deliberately|"
                                  r"pans?|dolly|push(?:es)? in|pulls? back|tilts?|tracks?|zooms?|handheld)\b",words,re.I)):
            shot["seconds"] = 3
        lines = []
        for key, obj in moving:
            pose = obj["end"]
            label = catalog().get(pose["asset"])["name"]
            if pose["holder"]:
                lines.append(f"{pose['holder']}'s hand holds the {label} just above the surface by its grip.")
            elif obj["interaction"]=="slide":
                lines.append(f"The {label} rests at the near edge. The pushing fingers have withdrawn.")
            else:
                lines.append(f"The {label} rests on the {pose['support'].replace('_',' ')}.")
        if not notes:
            notes.update({s["id"]:dict(ending=s["action"],override="free") for s in plan["shots"]})
        shot.pop("end_frame_note",None)
        notes[name].pop("override",None)
        notes[name]["ending"] = " ".join(lines)+" Only the detail is in view. No faces."
        if "direction" in shot:
            shot["direction"] = notes[name]


def room_notes(plan):
    """A header may assign props to several locations before the first INT."""
    for i,shot in enumerate(plan["shots"]):
        pending = shot.get("prop_notes",{})
        for name,cue in list(pending.items()):
            host = cue.get("holder")
            if host not in plan["state"]["places"] or host==shot["place"] or name in shot["props"]:
                continue
            # A subsequent writer instruction supersedes a preset for an unseen room.
            for later in plan["shots"][i+1:]:
                existing = later.get("prop_notes",{}).get(name,{})
                if later["place"]==host or existing or name in later["props"]:
                    if later["place"]==host:
                        later.setdefault("prop_notes",{})[name] = {**cue,**existing}
                    break
            del pending[name]
        if not pending:
            shot.pop("prop_notes",None)


def follow_supports(poses, rooms):
    """Move nested contents with their support. Only the outermost prop occupies a hand."""
    roots = {}
    pending = set()

    def resolve(name):
        if name in roots:
            return roots[name]
        if name in pending:
            raise ValueError(f"Circular prop supports involving {name}")
        pending.add(name)
        p = poses[name]
        parent = p.get("support")
        root = name
        if parent in poses and parent not in rooms[p["place"]].get("furniture",{}):
            root = resolve(parent)
            host = poses[parent]
            p = dict(p, place=host["place"], angle=host.get("angle",0)+p["turn"])
            if "xyz" in host:
                x,y,z = host["xyz"]
                dx,dy = rotate(p["local"][:2],host["angle"])
                p["xyz"] = [round(x+dx,7),round(y+dy,7),round(z+p["local"][2],7)]
            else:
                # The wrist defines the world transform only when Blender evaluates the rig.
                p.pop("xyz",None)
            poses[name] = p
        roots[name] = root
        pending.remove(name)
        return root

    for name in poses:
        resolve(name)
    return roots


def stage_objects(plan,args=None):
    room_notes(plan)
    furnish(plan)
    state = plan["state"]
    props,people = state["props"],state["people"]
    if not props:
        seat_cast(plan)
        return
    decisions = direct_props(plan,args)
    warnings = plan.setdefault("prop_direction",dict(decisions={},receipts=[],warnings=[]))["warnings"]
    physical = {n:dict(p["physical"]) for n,p in props.items() if p.get("physical")}
    for pose in physical.values():
        pose["revision"] = catalog().prop(pose["asset"])["revision"]
    prepared = setup(plan,decisions,physical)
    actors = active_cast(plan["shots"])
    last_actor = ""
    for shot, group in zip(plan["shots"],actors,strict=True):
        place = shot["place"]
        room = state["places"][place]
        words = shot.get("stage_direction") or shot["action"]
        active = set(shot["visible"])
        if shot.get("coverage") == "shoulder":
            active.add(shot["partner"])
        for name,pose in list(physical.items()):
            if pose["holder"] in group:
                physical[name] = dict(pose,place=place)
        follow_supports(physical,state["places"])
        before = physical.copy()
        objects = {}
        notes = shot.get("prop_notes",{})
        preset = prepared.get(shot["id"],{})
        requests = {n:notes.get(n,{}) for n in [*notes,*shot["props"],*preset]}
        for name in ordered(requests):
            cue = requests[name]
            prev = physical.get(name)
            rule = preset.get(name) or decisions.get(shot["beat_id"]+"/"+name,{})
            result = rule.get("result",{})
            source = "writer" if "asset" in cue else prev["source"] if prev else rule.get("original",rule.get("source","rules"))
            key = cue.get("asset") or (prev and prev["asset"]) or result.get("asset")
            if not key or key=="same":
                if "place" in cue or "state" in cue:
                    raise ValueError(f"Choose Asset {name} before using Place or State with this unmatched prop")
                warning = f"{name} has no library match. Using the procedural stand-in."
                if warning not in warnings:
                    warnings.append(warning)
                continue
            catalog().prop(key)
            if props[name].get("size_cm"):
                props[name].setdefault("size_asset",key)
            action = result.get("interaction","keep") if name in shot["props"] else "keep"
            _, actor, recipient = intent(shot,name,people)
            actor = actor or (prev and prev["holder"]) or last_actor or next((n for n in group if n!=recipient),"")
            owner = cue.get("holder")
            if not prev and owner is None and name in shot["props"] and action != "lift":
                owner = shot["props"][name] or None
            if owner in state["places"] and owner != place:
                raise ValueError(f"Holder {name} belongs in {place} or with a cast member")
            if owner in people:
                start = held(name,key,source,place,owner,physical,people)
            elif "place" in cue and action=="place" and actor:
                start = held(name,key,source,place,actor,physical,people,prev.get("hand") if prev else None)
            elif "place" in cue:
                start = rest(name,key,source,place,state,physical,cue["place"],exact=True)
            elif prev and not owner and (prev["place"]==place or prev["holder"]):
                if prev["holder"]:
                    start = held(name,key,source,place,prev["holder"],physical,people,prev["hand"])
                else:
                    start = rest(name,key,source,place,state,physical,prev,exact=prev["pinned"],previous=prev)
            elif action in ("hold","carry","place","handoff") and actor and not owner:
                start = held(name,key,source,place,actor,physical,people)
            else:
                dest = location(result,room,key,words)
                start = automatic(name,key,source,place,state,physical,dest,warnings)
            end = start
            target = result.get("holder")
            if action in MOVES and target in people:
                hand = start.get("hand") if start["holder"]==target else None
                if match := re.search(r"\b(left|right) hand\b", words, re.I):
                    hand = match[1][0].upper()
                end = held(name,key,source,place,target,physical,people,hand)
            elif action=="place" and start["holder"]:
                if "place" in cue:
                    end = rest(name,key,source,place,state,physical,cue["place"],exact=True)
                else:
                    end = automatic(name,key,source,place,state,physical,location(result,room,key,words),warnings)
            elif action=="slide":
                if start["holder"]:
                    start = automatic(name,key,source,place,state,physical,location(result,room,key,words),warnings)
                end = rest(name,key,source,place,state,physical,start,exact=start["pinned"],previous=start,motion="slide")
            variant = cue.get("state") or result.get("state","same")
            if variant not in ("same",key):
                if variant not in family(key):
                    raise ValueError(f"State {name} cannot change {key} into {variant}. Use {' or '.join(family(key))}.")
                source = "writer" if "state" in cue else source
                if end["holder"]:
                    end = held(name,variant,source,place,end["holder"],physical,people,end["hand"])
                else:
                    end = rest(name,variant,source,place,state,physical,end,exact=end["pinned"],previous=end)
                if action != "change":
                    start = end
            if name in shot["props"]:
                shot["props"][name] = end["holder"] or place
            physical[name] = end
            objects[name] = dict(start=start,end=end,interaction=action,actor=actor,recipient=recipient)
        roots = follow_supports(physical,state["places"])
        required = {roots[n] for n in objects}
        starts = {**before,**{n:o["start"] for n,o in objects.items()}}
        follow_supports(starts,state["places"])
        for name, pose in physical.items():
            if pose["place"] != place:
                continue
            carrier = physical[roots[name]]["holder"]
            if carrier and carrier not in active and roots[name] not in required:
                continue
            obj = objects.setdefault(name,dict(interaction="keep",actor="",recipient=""))
            obj.update(start=starts.get(name,pose),end=pose)
        if objects:
            shot["objects"] = objects
        if shot["visible"]:
            last_actor = shot["visible"][0]
        for name,actor in shot.get("after_holders",{}).items():
            if name in physical and actor in people:
                pose = physical[name]
                physical[name] = held(name,pose["asset"],pose["source"],place,actor,physical,people)
    follow_supports(physical,state["places"])
    for name,pose in physical.items():
        props[name].update(physical=pose,owner=pose["holder"] or pose["place"])
    seat_cast(plan)
    for message in warnings:
        print("Prop warning:",message,flush=True)
