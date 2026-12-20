"""One location layout shared by the text director, support solver and Blender."""

import re

from steering.rooms import kit_for
from takefive.prop_library import catalog

# Local metres from the work mark's X. Front is -Y. Angle is degrees about +Z.
# Keep the entry at X=-1.65, its approach and the work/staff axis clear.
ROOMS = {
    "reception": [("reception", 0, .29, 0), ("bench", 2.82, -2.05, -90),
                  ("console", -4.96, -2.25, 90)],
    "office": [("desk", 0, .31, 0), ("chair", 1.26, .98, -22),
               ("chair_2", 1.31, -.91, -125), ("bookcase", 2.35, 1.34, 0)],
    "kitchen": [("island", 0, .25, 0), ("dining_table", 2.75, -2.30, 90),
                ("chair", 2., -2.30, 90), ("chair_2", 3.50, -2.30, -90),
                ("stool", 1.22, .02, -90)],
    "bedroom": [("nightstand", 0, .57, 0), ("bed", 1.22, .29, 0)],
    "living": [("coffee_table", 0, .10, 0), ("sofa", 1.17, .10, -90),
               ("armchair", -1.17, .10, 90)],
    "cafe": [("cafe_table", 0, .29, 0), ("chair", .68, .29, -90), ("chair_2", -.68, .29, 90)],
    "counter": [("island", 0, .25, 0), ("stool", 1.26, .05, -90)],
    "corridor": [("console", 0, .78, 0)],
    "street": [("bench", 0, .40, 0)],
    "neutral": [("desk", 0, .31, 0)],
}


def layout(kit):
    db = catalog()
    return {host: dict(asset=(key := host.removesuffix("_2")), revision=db.get(key)["revision"],
                       xyz=[round(1.32 + dx, 4), y, 0.], angle=angle)
            for host, dx, y, angle in ROOMS[kit]}


# Order around the set is stable even when the second actor gets a solo reverse.
SEATS = {
    "kitchen": [("chair","sit"),("chair_2","sit")],
    "cafe": [("chair","sit"),("chair_2","sit")],
    "office": [("chair","sit"),("chair_2","sit")],
    "living": [("sofa","sit_2"),("armchair","sit"),("sofa","sit_1"),("sofa","sit_3")],
    "street": [("bench","left"),("bench","right")],
}


def occupied_seats(shot, room, props):
    """Reserve each seat touched by a staged object. A bench has one shared surface."""
    from takefive.placement import footprint, model
    blocked = {}
    for name,track in shot.get("objects",{}).items():
        for pose in (track["start"],track["end"]):
            if not pose.get("surface","").startswith("seat"):
                continue
            host = pose["support"]
            if host=="bench":
                x,_,width,_ = footprint(pose,model(props[name],pose["asset"]))
                for anchor,point in catalog().model("bench")["anchors"].items():
                    if abs(x-point[0]) < width/2+.20:
                        blocked[host,anchor] = name
            elif host in room["furniture"]:
                blocked[host,pose["surface"].replace("seat","sit")] = name
    return blocked


def assign_seats(shots, room, cast, props):
    """A seated actor reuses the same anchor on the reverse until getting up."""
    kit = room.get("kit")
    if kit not in SEATS:
        return
    seats = dict(room.get("seats",{}))
    for shot in shots:
        words = shot.get("stage_direction") or shot["action"]
        blocked = occupied_seats(shot,room,props)
        for name in cast:
            subject = r"(?<!\w)"+re.escape(name)+r"\s+(?:is\s+)?"
            if re.search(subject+r"(?:stands?(?: up)?|gets? up|rises?|walks?|leaves?|exits?|enters?)\b",words,re.I):
                if name in seats:
                    shot.setdefault("up",[]).append(name)
                    seats.pop(name)
                continue
            if name in seats:
                spot = seats[name]
                conflict = blocked.get((spot["support"],spot["anchor"]))
                if conflict:
                    raise ValueError(f"{shot['id']}: {name} is sitting there. Change Place {conflict} or have {name} stand up first.")
                continue
            if not re.search(subject+r"(?:sits?|seated|sitting)\b",words,re.I):
                continue
            for host,anchor in SEATS[kit]:
                spot = dict(support=host,anchor=anchor)
                if host in room["furniture"] and spot not in seats.values() and (host,anchor) not in blocked:
                    seats[name] = spot
                    break
            else:
                raise ValueError(f"No free seat for {name} in {shot['place']}. Free a chair before this beat.")
        if seats:
            shot["seats"] = seats.copy()
    if seats or "seats" in room:
        room["seats"] = seats


def seat_cast(plan):
    """Use the actual object tracks, including props inherited from the preceding episode."""
    state = plan["state"]
    for name in dict.fromkeys(shot["place"] for shot in plan["shots"]):
        shots = [s for s in plan["shots"] if s["place"]==name]
        assign_seats(shots,state["places"][name],state["people"],state["props"])


def seat_mark(room, spot):
    from takefive.placement import rotate
    host = room["furniture"][spot["support"]]
    point = catalog().model(host["asset"])["anchors"][spot["anchor"]]
    dx,dy = rotate(point[:2],host["angle"])
    x,y,z = host["xyz"]
    return dict(**spot,xyz=[x+dx,y+dy,z+point[2]],facing=host["angle"]-90)


def furnish(plan):
    """Choose a kit once. Never redress a location just because coverage changes."""
    rooms = plan["state"]["places"]
    for name in dict.fromkeys(shot["place"] for shot in plan["shots"]):
        place = rooms[name]
        shots = [s for s in plan["shots"] if s["place"] == name]
        kit = kit_for(name, place, shots[0].get("exterior"))
        if "furniture" in place:
            for instance in place["furniture"].values():
                instance["revision"] = catalog().get(instance["asset"])["revision"]
            continue
        actions = " ".join(s.get("stage_direction") or s["action"] for s in shots)
        if kit == "neutral" and not place.get("kit"):
            kit = kit_for(actions, place)
        sitting = kit in SEATS and re.search(r"\b(?:sits?|seated|sitting)\b",actions,re.I)
        if not sitting and kit in ("neutral", "corridor", "street") and not any(
                s["props"] or s.get("prop_notes") for s in shots):
            continue
        place.update(kit=kit, furniture=layout(kit))
        if sitting and kit=="office":
            place["furniture"]["chair"].update(xyz=[1.11,-.39,0.],angle=180)
            place["furniture"]["chair_2"].update(xyz=[1.11,1.01,0.],angle=0)


def preferred_surface(kit, asset, words):
    if kit == "reception" and asset in ("laptop", "laptop_closed", "monitor", "keyboard", "mouse"):
        return "reception.staff"
    if kit == "kitchen" and re.search(r"\btable\b", words, re.I):
        return "dining_table.top"
    if kit == "bedroom" and re.search(r"\b(?:on|onto|across) (?:the )?(?:bed|duvet)\b", words, re.I):
        return "bed.duvet"
    host = ROOMS[kit][0][0]
    return host + "." + next(iter(catalog().get(host)["surfaces_cm"]))
