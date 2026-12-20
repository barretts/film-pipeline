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
                ("stool", 1.22, .02, -90)],
    "bedroom": [("nightstand", 0, .57, 0), ("bed", 1.22, .29, 0)],
    "living": [("coffee_table", 0, .30, 0), ("sofa", 2.27, -.43, -90),
               ("armchair", -1.82, -2.07, 135)],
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


def furnish(plan):
    """Choose a kit once. Never redress a location just because coverage changes."""
    rooms = plan["state"]["places"]
    for shot in plan["shots"]:
        name = shot["place"]
        place = rooms[name]
        kit = kit_for(name, place, shot.get("exterior"))
        if "furniture" in place:
            for instance in place["furniture"].values():
                instance["revision"] = catalog().get(instance["asset"])["revision"]
            continue
        shots = [s for s in plan["shots"] if s["place"] == name]
        if kit == "neutral" and not place.get("kit"):
            actions = " ".join(s.get("stage_direction") or s["action"] for s in shots)
            kit = kit_for(actions, place)
        if kit in ("neutral", "corridor", "street") and not any(
                s["props"] or s.get("prop_notes") for s in shots):
            continue
        place.update(kit=kit, furniture=layout(kit))


def preferred_surface(kit, asset, words):
    if kit == "reception" and asset in ("laptop", "laptop_closed", "monitor", "keyboard", "mouse"):
        return "reception.staff"
    if kit == "kitchen" and re.search(r"\bdining table\b", words, re.I):
        return "dining_table.top"
    if kit == "bedroom" and re.search(r"\b(?:on|onto|across) (?:the )?(?:bed|duvet)\b", words, re.I):
        return "bed.duvet"
    host = ROOMS[kit][0][0]
    return host + "." + next(iter(catalog().get(host)["surfaces_cm"]))
