"""Location presets shared by the screenplay, blocking and still cameras."""
import re


SURFACES = {
    "reception":"walnut wood", "kitchen":"pale stone", "bedroom":"oak",
    "corridor":"dark wood", "office":"wood", "counter":"wood",
    "street":"stone", "neutral":"plain wood",
    "living":"walnut wood", "cafe":"wood",
}
PATTERNS = (
    ("reception",r"reception desk|front desk|hotel lobby|hotel reception"),
    ("living",r"living room|sitting room|lounge|sofa|coffee table"),
    ("cafe",r"cafe|café|coffee shop|bistro"),
    ("kitchen",r"kitchen|kitchenette|pantry|bakery"),
    ("corridor",r"corridor|hallway|passageway"),
    ("bedroom",r"bedroom|suite|bedside|nightstand|headboard"),
    ("office",r"office|study|workstation|radio room"),
    ("counter",r"counter|bar|diner|checkout"),
    ("street",r"street|outdoors|outside|sidewalk|exterior|platform"),
)


def kit_for(name, place, exterior=False):
    if place.get("kit"):
        return place["kit"]
    if exterior:
        return "street"
    for text in (name,place["appearance"]):
        for kit,pattern in PATTERNS:
            if re.search(r"\b(?:"+pattern+r")\b",text,re.I):
                return kit
    return "neutral"


def scene_order(plan, roles, shot=None):
    """Only the two present actors determine left/right, even in a larger cast."""
    if shot and shot.get("over"):
        roles = [*shot["visible"],shot["over"]]
    return [n for n in plan["state"]["people"] if n in roles]


def blocks_insert(front, people):
    """Recognize a fixture by its scene hierarchy, even after renaming its parts."""
    if front is None or front.hide_render:
        return False
    node=front
    while node is not None:
        if node.get("story_prop"):
            return False  # An intentional overlap, for example card on reader.
        if node.get("fixture"):
            return True
        node=node.parent
    # Earlier scenes may have unparented shelf parts. Leave fingers and sleeves free
    # to pass in front of the object they are manipulating.
    return (front.name.startswith(("Shelf","Rack back","Rack end","Top panel","Fascia","Divider")) or
            (front.name.startswith(tuple(k+" / " for k in people)) and
             any(word in front.name for word in ("Hair","Bob","Head","Parka","Lock","Collar"))))


def framing_error(shot, samples):
    camera = shot["camera"]
    for sample in samples:
        hidden=sample.get("contact_obstructions") or sample.get("obstructions")
        if hidden and camera.get("view")=="insert":
            return "contact hidden by "+next(iter(hidden.values()))
        if set(shot.get("props",{}))-sample["objects"].keys():
            return "missing prop in the camera projection"
        for name,point in sample["objects"].items():
            if name not in shot.get("props",{}):
                continue
            if not (.02<point[0]<.98 and .02<point[1]<.98 and point[2]>0):
                return "prop outside the frame"
        if not camera.get("coverage"):
            continue
        people = sample["people"]
        for name,body in people.items():
            if shot.get("physical") and name!=camera["focus"]:
                continue
            if camera["coverage"]=="shoulder" and name==camera["partner"]:
                continue
            x,y,z = body["face"]
            if not (.08<x<.92 and .12<y<.94 and z>0 and body["top"][1]<1):
                return f"{name} outside portrait safe area"
            if camera["coverage"]=="shoulder":
                near = people[camera["partner"]]
                if (abs(near["face"][0]-x)<.20 or
                    any(abs(a-x)<.10 and b>y-.09 for a,b,_ in near["shoulders"])):
                    return "listener obscures speaker"
    return None
