"""Rehearse a filmmaker's physical changes without running script interpretation again."""
from copy import deepcopy
from math import cos, sin, radians, isfinite

from . import choreography as movement, workshop
from .script import digest

PROPS = ("grip","target_point","prop_scale","prop_asset","prop_description","prop_photo")
FIXTURES = ("set_shift",)
SHOTS = ("camera_view","camera_move","waypoint","contact","gesture")
MOVES = ("still","track","push","left","right")
GESTURES = ("nod","smile","glance down","shake head","still")
VIEWS = ("high-angle","detail","medium","close","shoulder","pair","wide","follow")


def setting(key,value):
    variants = {"camera_view":VIEWS,"camera_move":MOVES,"gesture":GESTURES}
    if key in variants:
        if value not in variants[key]:
            raise ValueError(f"Choose {key} from "+", ".join(variants[key]))
    if key in ("grip","target_point","set_shift","waypoint"):
        size = 2 if key=="waypoint" else 3
        row = [float(q) for q in value.split(",")]
        if len(row)!=size or not all(isfinite(q) and abs(q)<=360 for q in row):
            raise ValueError(f"Give {size} finite numbers for {key}")
        return row
    if key in ("contact","prop_scale"):
        low,high = (.12,.76) if key=="contact" else (.2,4.)
        if not low<=float(value)<=high:
            raise ValueError(f"Choose {key} from {low} to {high}")
        return float(value)
    if key=="prop_asset" and value!="build":
        from .prop_library import catalog
        catalog().model(value)
    return value


def shift(room,key,change):
    f = room["fixtures"][key]
    dx,dy,turn = change
    if f["form"] in ("window","portal"):
        raise ValueError("Use the floor plan to move windows or entrances with their wall")
    f["xy"] = [round(f["xy"][0]+dx,5),round(f["xy"][1]+dy,5)]
    angle = f["yaw"] = f["yaw"]+radians(turn)
    a,b = abs(cos(angle)),abs(sin(angle))
    w,h = f["local_width"],f["local_depth"]
    f["size"][:2] = movement.rounded((w*a+h*b,w*b+h*a))
    if any(abs(v)+span/2>room[dim]/2+.01 for v,span,dim in zip(f["xy"],f["size"],("width","depth"))):
        raise ValueError(f"{key} would cross a room wall")
    if "sketch" in room:
        ident = room["bindings"].get(key) or key.removeprefix("feature ")
        item = room["sketch"]["features"][int(ident)-1]
        if item["type"] in ("seat","island"):
            if turn:
                raise ValueError("Resize the island outline in the floor plan before turning it")
            ends = [movement.local(f,sign*w/2,sign*h/2) for sign in (-1,1)]
        else:
            ends = [movement.local(f,sign*w/2,-h/2) for sign in (-1,1)]
        item["line"] = [min(1000,max(0,round(1000*v))) for x,y,_ in ends
                        for v in (x/room["width"]+.5,.5-y/room["depth"])]
        item["side"] = ("down","right","up","left")[round(angle*2/3.141592653589793)%4]


def prop(model,props,name,edits):
    if name in edits.get("prop_asset",{}):
        props["asset"] = edits["prop_asset"][name]
        hinged="lid_angle" in model
        if hinged and props["asset"]!="build":
            raise ValueError(f"{name} has an animated hinge. Keep its moving model or change the action.")
        model = workshop.blueprint(props,operations=("open",) if hinged else ())
    if name in edits.get("prop_description",{}):
        props["appearance"] = edits["prop_description"][name]
    factor = edits.get("prop_scale",{}).get(name,1)
    if factor!=1:
        def scaled(data):
            return [round(v*factor,7) for v in data]
        model["size"] = scaled(model["size"])
        if "scale" in model:
            model["scale"] = scaled(model["scale"]) if isinstance(model["scale"],list) else model["scale"]*factor
        for part in model.get("parts",[]):
            for field in ("pos","size"):
                part[field] = scaled(part[field])
        model["anchors"] = {k:scaled(v) for k,v in model["anchors"].items()}
    for key,kind in (("grip","grip"),("target_point","target")):
        if name in edits.get(key,{}):
            model["anchors"][kind] = list(edits[key][name])
    if factor!=1 or any(name in edits.get(key,{}) for key in ("grip","target_point")):
        model["revision"] = digest(model)[:16]
    props["model"] = workshop.check_model(model)


def reframe(shot,c,view,cast):
    if view=="overhead":  # Existing saved edits use the old name.
        view="high-angle"
    actor = c["actor"]
    others = [name for name in cast if name!=actor]
    if view in ("detail","high-angle") and (not shot["props"] or c["metres"]>.3):
        raise ValueError("Choose a stationary contact beat with an item for a close insert")
    if shot["lines"] and view not in ("close","medium","shoulder"):
        raise ValueError("Keep a single visible speaker for a dialogue camera")
    if view in ("pair","shoulder") and len(others)!=1:
        raise ValueError("A reverse or pair needs two people in the room")
    for key in ("coverage","partner","over","foreground"):
        shot.pop(key,None)
    shot["direction"]["framing"]=view
    shot["camera"] = ("wide" if view in ("wide","follow","pair") else "close" if view=="close" else
                      "insert" if view in ("detail","high-angle") else "medium")
    shot["visible"] = [] if shot["camera"]=="insert" else list(cast) if view=="pair" else [actor]
    shot["wardrobe"] = {k:shot["costumes"][k] for k in shot["visible"]}
    if view=="shoulder":
        partner = others[0]
        shot.update(coverage="shoulder",partner=partner,over=partner,foreground=shot["costumes"][partner])
    elif shot["lines"]:
        shot["coverage"]="angled"


def apply(plan,edits):
    if not set(edits)&set((*PROPS,*FIXTURES,*SHOTS)):
        return
    production = plan.get("production")
    if not production:
        raise ValueError("These controls need a staged production. You can still edit the supplied .blend camera.")
    room,spec = production["room"],production["set"]
    for key,change in edits.get("set_shift",{}).items():
        shift(room,key,change)
    if "layout" in production and room.get("sketch"):
        production["layout"]["features"] = deepcopy(room["sketch"]["features"])
    for name,value in spec["objects"].items():
        if any(name in edits.get(key,{}) for key in PROPS):
            prop(value["model"],value,name,edits)
            plan["state"]["props"][name].update(construction=deepcopy(value),appearance=value["appearance"])
    if edits.get("set_shift"):
        _,clips=movement.block(spec,production["actions"],room)
        if [q["id"] for q in clips]!=[q["id"] for q in production["intervals"]]:
            raise ValueError("Change the physical route without adding or deleting events")
        production["intervals"]=clips
    place=plan["state"]["places"][production["cast"]["place"]]
    place["floor"]=deepcopy(room)
    place["marks"]=deepcopy(production["intervals"][-1]["after"]["people"])
    by_id={c["id"]:c for c in production["intervals"]}
    for shot in plan["shots"]:
        name=shot["id"]
        c=by_id[shot["interval"]]
        if name in edits.get("camera_view",{}):
            reframe(shot,c,edits["camera_view"][name],spec["initial"])
        if name in edits.get("camera_move",{}):
            move=edits["camera_move"][name]
            if move=="track" and (c["metres"]<=.1 or shot["direction"]["framing"] not in ("follow","wide")):
                raise ValueError("Tracking needs a walking beat and a wide or following view")
            shot["direction"]["move"]=move
        if name in edits.get("waypoint",{}):
            if c["op"] not in ("walk","carry") or c["metres"]<.1:
                raise ValueError("Choose a walk or carry shot to place a waypoint")
            xy=edits["waypoint"][name]
            if not all(abs(v)<room[dim]/2-.255 for v,dim in zip(xy,("width","depth"))):
                raise ValueError("The waypoint must fit inside the room")
            path=movement.route(room,c["path"][0],xy)+movement.route(room,xy,c["path"][-1])[1:]
            length=movement.length(path)
            c["minimum"]+= (length-c["metres"])/1.22
            c.update(path=path,metres=round(length,3))
        if name in edits.get("contact",{}):
            at=edits["contact"][name]
            if c["op"] not in movement.HAND_WORK or not .24<=at<=(.64 if c["op"]=="take" else .73):
                raise ValueError("Set hand contact from 24% to 64% of a pickup or 73% for other hand actions")
            c["contact"]=at
        if name in edits.get("gesture",{}):
            c["gesture"]=edits["gesture"][name]
        if c["metres"]>.1:
            shot["seconds"]=max(shot["seconds"],c["minimum"])
        for effect in shot.get("effects",[]):
            effect["at"]=c["contact"]
